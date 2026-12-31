"""Nghe truyện offline: đọc từng câu bằng giọng VITS (sherpa-onnx), tô chữ đang đọc."""
import array, ctypes, json, os, re, subprocess, sys, threading, time, wave
import sdl2, ios

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "tts", "py"))
CONF = os.path.join(HERE, "..", "..", "tts.conf")   # dùng chung với Cài đặt One All
# Một model giọng nữ; giọng nam = phát chậm mẫu để hạ cao độ (hệ số < 1), bù lại bằng tốc độ tạo.
# Supertonic 3: 0-4 giọng nữ, 5-9 giọng nam
VOICES = [("Nữ 1", 0), ("Nữ 2", 3), ("Nam 1", 7), ("Nam 2", 5)]
SPEEDS = [0.6, 0.75, 0.9, 1.0, 1.15, 1.3, 1.5, 1.75]
ROWS = [("voice", "Giọng đọc", [v[0] for v in VOICES]),
        ("speed", "Tốc độ", ["%gx" % s for s in SPEEDS]),
        ("pause", "Nghỉ giữa câu", ["Ngắn", "Vừa", "Dài"]),
        ("volume", "Âm lượng", ["25%", "50%", "75%", "100%"]),
        ("sleep", "Hẹn giờ tắt", ["Tắt", "15 phút", "30 phút", "60 phút"])]
DEFAULT = dict(voice=0, speed=3, pause=1, volume=3, sleep=0)


def load_conf():
    c = dict(DEFAULT)
    try:
        for line in open(CONF, encoding="utf-8"):
            k, _, v = line.strip().partition("=")
            if k in c:
                c[k] = max(0, min(int(v), len(dict((r[0], r[2]) for r in ROWS)[k]) - 1))
    except (OSError, ValueError):
        pass
    return c


def split_sentences(lines, start):
    """[(câu, dòng bắt đầu)] từ dòng start; câu dài được cắt ở dấu phẩy/khoảng trắng."""
    out, buf, first = [], "", start
    def flush():
        nonlocal buf
        if re.search(r"\w", buf):
            out.append((buf.strip(), first))
        buf = ""
    for i in range(start, len(lines)):
        s = lines[i]
        if not isinstance(s, str) or not s.strip():
            flush()
            continue
        if s.startswith("   "):
            flush()
        for word in s.split():
            if not buf:
                first = i
            buf += word + " "
            end = word.rstrip("\"”’)»")
            if end.endswith((".", "!", "?", "…")) or (len(buf) > 120 and end.endswith((",", ";", ":"))) or len(buf) > 200:
                flush()
    flush()
    return out


DATA = os.path.join(HERE, "data")
PID, STATE, CMD, JOB = (os.path.join(DATA, "listen." + x) for x in ("pid", "state", "cmd", "job"))


def alive():
    try:
        with open("/proc/%d/cmdline" % int(open(PID).read()), "rb") as f:
            return b"listen.py" in f.read()
    except (OSError, ValueError):
        return False


def write(path, text):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def read_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_tts():
    import sherpa_onnx as so
    m = lambda n: os.path.join(HERE, "tts", "model", n)
    cfg = so.OfflineTtsSupertonicModelConfig(
        duration_predictor=m("duration_predictor.int8.onnx"), text_encoder=m("text_encoder.int8.onnx"),
        vector_estimator=m("vector_estimator.int8.onnx"), vocoder=m("vocoder.int8.onnx"),
        tts_json=m("tts.json"), unicode_indexer=m("unicode_indexer.bin"), voice_style=m("voice.bin"))
    tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=cfg, num_threads=4)))

    def make(text, voice, speed):
        g = so.GenerationConfig()
        g.sid, g.speed, g.num_steps, g.extra = VOICES[voice][1], SPEEDS[speed], 4, {"lang": "vi"}
        a = tts.generate(text, g)
        return a.samples, a.sample_rate
    return make


def serve():
    """Dịch vụ nền: đọc truyện kể cả khi đã đóng trình đọc / khóa màn hình."""
    job = json.load(open(JOB, encoding="utf-8"))
    items, conf, began = job["items"], load_conf(), time.time()
    st = dict(book=job["book"], i=0, n=len(items), line=items[0][1], text=items[0][0],
              paused=False, status="Đang nạp giọng đọc...", frac=0)
    cache, make, box = {}, [None], {"i": 0, "conf": conf, "error": ""}

    def worker():
        try:
            make[0] = load_tts()
            while True:
                c = box["conf"]
                for i in range(box["i"], min(box["i"] + 3, len(items))):
                    k = i, c["voice"], c["speed"]
                    if k not in cache:
                        cache[k] = make[0](items[i][0], c["voice"], c["speed"])
                        break
                for k in list(cache):
                    if k[0] < box["i"] - 1:
                        cache.pop(k, None)
                time.sleep(0.05)
        except Exception as e:
            box["error"] = "Không đọc được: %s" % e

    threading.Thread(target=worker, daemon=True).start()
    sdl2.SDL_InitSubSystem(sdl2.SDL_INIT_AUDIO)
    dev = rate = total = 0
    playing, gap_until, i = None, 0, 0
    while True:
        try:
            cmd = open(CMD).read().strip()
            os.remove(CMD)
        except OSError:
            cmd = ""
        if cmd == "stop":
            break
        if cmd == "toggle":
            st["paused"] = not st["paused"]
        new = load_conf()
        replay = any(new[k] != conf[k] for k in ("voice", "speed", "volume"))
        conf = box["conf"] = new
        if cmd in ("prev", "next"):
            i = max(0, min(i + (1 if cmd == "next" else -1), len(items) - 1))
            replay = True
        if replay:
            playing, gap_until = None, 0
            if dev:
                sdl2.SDL_ClearQueuedAudio(dev)
        box["i"] = i
        mins = (0, 15, 30, 60)[conf["sleep"]]
        if mins and time.time() - began > mins * 60:
            break
        k = i, conf["voice"], conf["speed"]
        if not st["paused"]:
            queued = sdl2.SDL_GetQueuedAudioSize(dev) if dev else 0
            if playing == i and not queued:
                gap_until = gap_until or time.time() + (0.1, 0.4, 0.9)[conf["pause"]]
                if time.time() >= gap_until:
                    if i + 1 >= len(items):
                        break
                    i, gap_until = i + 1, 0
            elif playing != i and k in cache:
                samples, r = cache[k]
                if not dev:
                    rate = r
                    dev = sdl2.SDL_OpenAudioDevice(None, 0, sdl2.SDL_AudioSpec(r, sdl2.AUDIO_S16SYS, 1, 2048), None, 0)
                vol = (conf["volume"] + 1) / 4 * 32767
                pcm = array.array("h", [int(max(-1.0, min(1.0, x)) * vol) for x in samples]).tobytes()
                sdl2.SDL_QueueAudio(dev, pcm, len(pcm))
                try:                 # bản WAV của câu đang đọc, để phần chiếu tivi phát tiếng
                    with wave.open(os.path.join(DATA, "listen.wav.tmp"), "wb") as w:
                        w.setnchannels(1); w.setsampwidth(2); w.setframerate(r)
                        w.writeframes(array.array("h", [int(max(-1.0, min(1.0, x)) * 32767) for x in samples]).tobytes())
                    os.replace(os.path.join(DATA, "listen.wav.tmp"), os.path.join(DATA, "listen.wav"))
                    st["audio"] = "%d-%d" % (int(began), i)
                except OSError:
                    pass
                playing, total = i, len(pcm)
        if dev:
            sdl2.SDL_PauseAudioDevice(dev, int(st["paused"]))
        st.update(i=i, line=items[i][1], text=items[i][0],
                  frac=1 - sdl2.SDL_GetQueuedAudioSize(dev) / total if playing == i and total else 0,
                  status=box["error"] or ("Đang nạp giọng đọc..." if not make[0] else "Tạm dừng" if st["paused"]
                                          else "Đang đọc" if playing == i else "Đang tạo giọng..."))
        write(STATE, json.dumps(st, ensure_ascii=False))
        time.sleep(0.1)
    for f in (PID, STATE):
        try:
            os.remove(f)
        except OSError:
            pass


class Listener:
    """Phần điều khiển trong trình đọc; âm thanh do serve() phát."""
    def __init__(self):
        self.active, self.row, self.conf, self.st, self.since = False, 0, load_conf(), None, 0

    def attach(self, book):
        st = read_state()
        self.active = bool(alive() and st and st["book"] == book)
        self.st = st if self.active else None

    def start(self, lines, line, book):
        items = split_sentences(lines, line)
        if not items:
            return
        self.stop()
        os.makedirs(DATA, exist_ok=True)
        write(JOB, json.dumps({"book": book, "items": items}, ensure_ascii=False))
        for f in (CMD, STATE):
            if os.path.exists(f):
                os.remove(f)
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "serve"], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=open(os.path.join(DATA, "listen.log"), "w"))
        write(PID, str(p.pid))
        self.active, self.st, self.since, self.proc = True, None, time.time(), p
        self.conf = load_conf()

    def stop(self):
        if alive():
            write(CMD, "stop")
            for _ in range(20):
                if getattr(self, "proc", None) and self.proc.poll() is not None or not alive():
                    break
                time.sleep(0.05)
        self.active = False

    def tick(self):
        self.st = read_state() or self.st
        dead = getattr(self, "proc", None) and self.proc.poll() is not None
        if dead or (not alive() and time.time() - self.since > 2):
            self.active = False
            return None
        return self.st["line"] if self.st else None

    def button(self, b):
        s = sdl2
        if b == s.SDL_CONTROLLER_BUTTON_A:          # nút B trên máy
            self.stop()
        elif b == s.SDL_CONTROLLER_BUTTON_B:        # nút A trên máy
            write(CMD, "toggle")
        elif b == s.SDL_CONTROLLER_BUTTON_LEFTSHOULDER:
            write(CMD, "prev")
        elif b == s.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:
            write(CMD, "next")
        elif b in (s.SDL_CONTROLLER_BUTTON_DPAD_UP, s.SDL_CONTROLLER_BUTTON_DPAD_DOWN):
            self.row = (self.row + (1 if b == s.SDL_CONTROLLER_BUTTON_DPAD_DOWN else -1)) % len(ROWS)
        elif b in (s.SDL_CONTROLLER_BUTTON_DPAD_LEFT, s.SDL_CONTROLLER_BUTTON_DPAD_RIGHT):
            k, _, vals = ROWS[self.row]
            self.conf[k] = (self.conf[k] + (1 if b == s.SDL_CONTROLLER_BUTTON_DPAD_RIGHT else -1)) % len(vals)
            write(CONF, "".join("%s=%d\n" % kv for kv in self.conf.items()))

    def draw(self, renderer, render_text, font, theme):
        def put(text, x, y, color):
            tex, w, h = render_text(text, font, color)
            if tex:
                sdl2.SDL_RenderCopy(renderer.sdlrenderer, tex, None, sdl2.SDL_Rect(x, y, w, h))
                sdl2.SDL_DestroyTexture(tex)
            return w
        ios.panel(renderer, 12, 300, 1000, 456, 24, (18, 24, 38), 248, 60)
        st = self.st or dict(status="Đang nạp giọng đọc...", i=0, n=1, text="", frac=0)
        put("NGHE TRUYỆN  ·  %s  ·  câu %d/%d" % (st["status"], st["i"] + 1, st["n"]), 36, 312, (105, 220, 190))
        words, done = st["text"].split(), st["frac"]
        limit, chars, x, y = done * len(" ".join(words)), 0, 36, 354
        w, h = ctypes.c_int(), ctypes.c_int()
        for word in words:
            sdl2.sdlttf.TTF_SizeUTF8(font, word.encode(), ctypes.byref(w), ctypes.byref(h))
            if x + w.value > 980:
                x, y = 36, y + 32
            if y > 480:
                break
            x += put(word, x, y, (255, 214, 90) if chars < limit else (235, 240, 248)) + 8
            chars += len(word) + 1
        for n, (k, label, vals) in enumerate(ROWS):
            yy = 516 + n * 38
            if n == self.row:
                ios.panel(renderer, 28, yy - 4, 968, 36, 12, (70, 110, 190), 150)
            put(label, 48, yy, (235, 240, 248))
            put("‹  %s  ›" % vals[self.conf[k]], 700, yy, (255, 255, 255))
        put("A Dừng/Tiếp   B Thoát nghe   L1/R1 Câu trước/sau   ▲▼ Chọn   ◄► Đổi", 36, 716, (150, 165, 190))


if __name__ == "__main__" and sys.argv[1:] == ["serve"]:
    serve()
