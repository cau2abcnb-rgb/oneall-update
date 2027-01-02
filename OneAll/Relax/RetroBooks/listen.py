"""Nghe truyện offline: đọc từng câu bằng giọng VITS (sherpa-onnx), tô chữ đang đọc."""
import array, ctypes, glob, json, locale, os, re, subprocess, sys, threading, time, unicodedata, wave
import ssl, urllib.parse, urllib.request
import speak
import sdl2, ios

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "tts", "py"))
CONF = os.path.join(HERE, "..", "..", "tts.conf")   # dùng chung với Cài đặt One All
# 7 giọng Piper chạy offline: (tên hiện trên máy, file trong OneAll/voices)
VOICES = [("Ngọc Ngạn", "ngoc_ngan"), ("Phương Trang", "phuong_trang"), ("Thanh Phương", "thanh_phuong"),
          ("Thiện Tâm", "thien_tam"), ("Trấn Thành", "tran_thanh"), ("Tài An", "tai_an"), ("Việt Thảo", "viet_thao"),
          ("Google (Wi-Fi)", None)]          # cần mạng; mất mạng tự dùng giọng offline
SPEEDS = [0.6, 0.75, 0.9, 1.0, 1.15, 1.3, 1.5, 1.75]
ROWS = [("voice", "Giọng đọc", [v[0] for v in VOICES]),
        ("speed", "Tốc độ", ["%gx" % s for s in SPEEDS]),
        ("pause", "Nghỉ giữa câu", ["Ngắn", "Vừa", "Dài"]),
        ("volume", "Âm lượng", ["25%", "50%", "75%", "100%"]),
        ("sleep", "Hẹn giờ tắt", ["Tắt", "15 phút", "30 phút", "60 phút"])]
DEFAULT = dict(voice=0, speed=3, pause=0, volume=3, sleep=0)


def tv_has_sound():
    try:
        return time.time() - os.path.getmtime(os.path.join(HERE, "..", "..", "cast", "heard")) < 12
    except OSError:
        return False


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


def clean(text):
    """Bỏ địa chỉ web, ngoặc kép, ngoặc đơn để giọng đọc không bị vấp."""
    # Sách hay lưu dấu tách rời (NFD) hoặc chèn ký tự ẩn làm giọng đọc đánh vần: ghép lại thành chữ liền
    text = unicodedata.normalize("NFC", re.sub("[\u00ad\u200b-\u200d\u2060\ufeff]", "", text))
    text = re.sub(r"(https?://|www\.)\S+", " ", text, flags=re.I)
    return " ".join(re.sub(r'["“”‘’«»()\[\]*_]+', " ", text).split())


def split_sentences(lines, start):
    """[(đoạn đọc, dòng đầu, dòng đầu đoạn văn, dòng cuối đoạn văn)]; không ghép qua đoạn khác."""
    out, para = [], []
    def flush():
        buf, first = "", 0
        def emit():
            nonlocal buf
            t = clean(buf)
            if re.search(r"\w", speak.strip_ads(t)):       # bỏ hẳn dòng quảng cáo
                out.append((t, first, para[0][0], para[-1][0]))
            buf = ""
        for i, s in para:
            for word in s.split():
                if not buf:
                    first = i
                elif len(buf) + len(word) > 190:
                    emit()
                    first = i
                buf += word + " "
                end = word.rstrip("\"”’)»")
                if end.endswith((".", "!", "?", "…")) and (not out or len(buf) > 90) or (
                        (not out and len(buf) > 30 or len(buf) > 140) and end.endswith((",", ";", ":"))):
                    emit()
        emit()
        para.clear()
    for i in range(start, len(lines)):
        s = lines[i]
        text = s if isinstance(s, str) else ""
        if para and (not text.strip() or text.startswith("   ")):
            flush()
        if text.strip():
            para.append((i, text))
    if para:
        flush()
    return out


DATA = os.path.join(HERE, "data")
VOICE_DIR = os.path.join(HERE, "..", "..", "voices")   # ngoài Relax/ để OTA không xóa mất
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


def mp3_pcm(data):
    """Giải mã MP3 bằng libmpg123 có sẵn trong gói -> (mẫu 16 bit, tần số)."""
    libs = glob.glob(os.path.join(HERE, "..", "TikTokLite", "pylib", "pygame.libs", "libmpg123*.so*"))
    m = ctypes.CDLL(libs[0] if libs else "libmpg123.so.0")
    m.mpg123_init()
    m.mpg123_new.restype = ctypes.c_void_p
    h = ctypes.c_void_p(m.mpg123_new(None, None))
    m.mpg123_open_feed(h)
    out, done, pcm = ctypes.create_string_buffer(65536), ctypes.c_size_t(), array.array("h")
    rate, ch, enc = ctypes.c_long(24000), ctypes.c_int(1), ctypes.c_int()
    rc = m.mpg123_decode(h, data, ctypes.c_size_t(len(data)), out, ctypes.c_size_t(65536), ctypes.byref(done))
    while True:
        if rc == -11:
            m.mpg123_getformat(h, ctypes.byref(rate), ctypes.byref(ch), ctypes.byref(enc))
        pcm.frombytes(out.raw[:done.value])
        if rc not in (0, -11):
            break
        rc = m.mpg123_decode(h, None, ctypes.c_size_t(0), out, ctypes.c_size_t(65536), ctypes.byref(done))
    m.mpg123_delete(h)
    return (pcm[::ch.value] if ch.value > 1 else pcm), rate.value


def stretch(x, rate, k):
    """Đổi tốc độ, giữ cao độ (ghép chồng có dò khớp sóng)."""
    if k == 1.0:
        return x
    n, hop = rate // 25, rate // 50
    out, pos = list(x[:n]), 0.0
    while True:
        pos += hop * k
        a = int(pos)
        if a + n + 240 >= len(x):
            return out
        tail = out[-hop:]
        best = max(range(-200, 201, 8), key=lambda d: sum(tail[j] * x[max(0, a + d) + j] for j in range(0, hop, 6)))
        a = max(0, a + best)
        for j in range(hop):
            w = j / hop
            out[-hop + j] = tail[j] * (1 - w) + x[a + j] * w
        out.extend(x[a + hop:a + n])


def google(text, speed):
    """Giọng Google tiếng Việt (cần Wi-Fi)."""
    ctx = ssl.create_default_context()
    ca = os.path.join(HERE, "..", "..", "assets", "cacert.pem")
    if os.path.exists(ca):
        ctx.load_verify_locations(ca)
    parts = [""]                      # Google nhận tối đa 200 ký tự mỗi lần
    for word in text.split():
        if parts[-1] and len(parts[-1]) + len(word) >= 200:
            parts.append("")
        parts[-1] = (parts[-1] + " " + word).strip()
    pcm = array.array("h")
    for part in parts:
        url = "https://translate.google.com/translate_tts?" + urllib.parse.urlencode(
            dict(ie="UTF-8", client="tw-ob", tl="vi", q=part[:200]))
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
            data, rate = mp3_pcm(r.read())
        pcm.extend(data)
    loud = [k for k in range(0, len(pcm), 60) if abs(pcm[k]) > 300]
    if loud:
        pcm = pcm[max(0, loud[0] - rate // 40):loud[-1] + rate // 12]
    return [v / 32768 for v in stretch(pcm, rate, SPEEDS[speed])], rate


def has_voice(n):
    name = VOICES[n][1]
    return bool(name) and os.path.isfile(os.path.join(VOICE_DIR, name + ".onnx"))


def load_tts():
    """Mỗi lúc chỉ giữ một giọng trong RAM; đổi giọng thì nạp lại."""
    loaded = [None, None]               # [số giọng, model]

    retry = [0]

    def make(text, voice, speed):
        text = speak.speakable(text)
        if not re.search(r"\w", text):
            return [0.0] * 1600, 22050
        if VOICES[voice][1] is None:
            if time.time() > retry[0]:
                try:
                    return google(text, speed)
                except Exception as e:
                    sys.stderr.write("Google TTS lỗi, dùng giọng offline: %r\n" % e)
                    retry[0] = time.time() + 30
            voice = 0
        if not has_voice(voice):        # chưa chép file giọng đã chọn: dùng giọng offline đang có
            voice = next((n for n in range(len(VOICES)) if has_voice(n)), voice)
        if loaded[0] != voice:
            loaded[:] = None, None      # nhả giọng cũ trước khi nạp giọng mới
            loaded[:] = voice, load_voice(VOICES[voice][1])
        a = loaded[1].generate(text, sid=0, speed=SPEEDS[speed])
        if not a.sample_rate or not len(a.samples):     # bộ giọng không đổi được chữ: đừng làm sập dịch vụ
            raise RuntimeError("giọng trả về âm thanh rỗng")
        s = a.samples
        peak = max(map(abs, s), default=0)
        if peak > 0.05:                 # các giọng to nhỏ khác nhau: cân về cùng một mức
            s = [x * 0.9 / peak for x in s]
        return s, a.sample_rate
    return make


def utf8_locale():
    """espeak chỉ coi chữ có dấu là chữ cái khi có locale UTF-8; không có thì đánh vần từng chữ.

    TrimUI không cài sẵn locale nào, nên mang theo vi/locale/C.UTF-8.
    """
    libc = ctypes.CDLL(None)
    for own in (False, True):
        if own:
            os.environ["LOCPATH"] = os.path.join(HERE, "vi", "locale")
        try:
            locale.setlocale(locale.LC_CTYPE, "C.UTF-8")
        except locale.Error:
            pass
        if libc.iswalpha(0x1EEF):               # "ữ" đã được coi là chữ cái
            return True
    return False


def load_voice(name):
    import sherpa_onnx as so
    m = lambda *n: os.path.join(HERE, "tts", *n)
    if not os.path.isfile(os.path.join(VOICE_DIR, name + ".onnx")):
        raise FileNotFoundError("thiếu file giọng OneAll/voices/%s.onnx" % name)
    ok = utf8_locale()                          # phải bật trước khi espeak khởi động
    sys.stderr.write("UTF-8: %s\n" % ("đã bật" if ok else "KHÔNG bật được, giọng sẽ đánh vần"))
    vits = so.OfflineTtsVitsModelConfig(model=os.path.join(VOICE_DIR, name + ".onnx"),
                                        tokens=os.path.join(VOICE_DIR, "tokens.txt"),
                                        data_dir=m("piper", "espeak-ng-data"))
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=vits, num_threads=4)))


def serve():
    """Dịch vụ nền: nạp sẵn giọng khi mở truyện, đọc liền mạch, chạy cả khi khóa màn hình."""
    def read_job():
        job = json.load(open(JOB, encoding="utf-8"))
        items = job["items"]
        return job, items, min(job.get("start", 0), len(items) - 1)
    job, items, i = read_job()
    conf, began = load_conf(), time.time()
    standby = job.get("standby", False)
    st = dict(book=job["book"], i=i, n=len(items), paused=False, frac=0, standby=standby)
    make, box = [None], {"i": i, "conf": conf, "items": items, "cache": {}, "error": ""}

    rate_seen = [0]

    lock, busy = threading.Lock(), set()

    def worker(extra=False):
        try:
            if extra:          # luồng phụ chỉ tải giọng Google; giọng offline để một luồng lo
                while make[0] is None:
                    time.sleep(0.3)
            else:
                make[0] = load_tts()
            while True:
                c, its, cache, at = box["conf"], box["items"], box["cache"], box["i"]
                if extra and VOICES[c["voice"]][1] is not None:
                    time.sleep(0.3)
                    continue
                keep = {x[0] for x in its[max(0, at - 1):at + 12]}
                for k in list(cache):
                    if k[0] not in keep:
                        cache.pop(k, None)
                for n in range(at, min(at + (6 if box.get("standby") else 12), len(its))):
                    k = its[n][0], c["voice"], c["speed"]
                    with lock:             # mỗi câu chỉ một luồng nhận
                        free = k not in cache and k not in busy
                        if free:
                            busy.add(k)
                    if free:
                        try:
                            s, r = make[0](its[n][0], c["voice"], c["speed"])
                            cache[k] = array.array("f", s), r      # gọn RAM
                        except Exception as e:      # một câu lỗi không được làm dừng cả truyện
                            sys.stderr.write("bỏ qua câu %d: %r\n" % (n, e))
                            cache[k] = [0.0] * 1600, 16000 if not rate_seen[0] else rate_seen[0]
                        rate_seen[0] = cache[k][1]
                        busy.discard(k)
                        break
                time.sleep(0.02)
        except Exception as e:
            box["error"] = "Không đọc được: %s" % e

    threading.Thread(target=worker, daemon=True).start()
    for _ in range(2):
        threading.Thread(target=worker, args=(True,), daemon=True).start()
    sdl2.SDL_InitSubSystem(sdl2.SDL_INIT_AUDIO)
    dev, rate, segs, nxt, shown = None, 0, [], i, -1     # segs: [câu, số byte, mẫu] đang chờ phát
    while True:
        try:
            cmd = open(CMD).read().strip()
            os.remove(CMD)
        except OSError:
            cmd = ""
        if cmd == "stop":
            break
        new = load_conf()
        replay = any(new[k] != conf[k] for k in ("voice", "speed", "volume"))
        conf = box["conf"] = new
        box["standby"] = standby
        if cmd == "play":                      # bắt đầu từ trang đang xem, giữ nguyên giọng đã nạp
            job, items, i = read_job()
            box.update(items=items, i=i)
            st.update(book=job["book"], n=len(items), paused=False)
            standby, began, replay = job.get("standby", False), time.time(), True
        if cmd == "toggle":
            st["paused"] = not st["paused"]
        if cmd in ("prev", "next"):
            i, replay = max(0, min(i + (1 if cmd == "next" else -1), len(items) - 1)), True
        if cmd in ("pprev", "pnext"):          # đoạn văn trước / sau
            d, p = 1 if cmd == "pnext" else -1, items[i][2]
            while 0 <= i + d < len(items) and items[i][2] == p:
                i += d
            while d < 0 and i > 0 and items[i - 1][2] == items[i][2]:
                i -= 1
            replay = True
        if replay:
            segs, nxt, shown = [], i, -1
            if dev:
                sdl2.SDL_ClearQueuedAudio(dev)
        if standby and time.time() - began > 600:
            break
        mins = (0, 15, 30, 60)[conf["sleep"]]
        if not standby and mins and time.time() - began > mins * 60:
            break
        queued = sdl2.SDL_GetQueuedAudioSize(dev) if dev else 0
        while segs and queued <= sum(x[1] for x in segs[1:]):
            segs.pop(0)
        if not standby and not st["paused"]:
            k = items[min(nxt, len(items) - 1)][0], conf["voice"], conf["speed"]
            if len(segs) < 2 and nxt < len(items) and k in box["cache"]:
                samples, r = box["cache"][k]
                if not dev:
                    dev = sdl2.SDL_OpenAudioDevice(None, 0, sdl2.SDL_AudioSpec(r, sdl2.AUDIO_S16SYS, 1, 1024), None, 0)
                    rate = r
                vol = 0 if tv_has_sound() else (conf["volume"] + 1) / 4 * 32767
                pcm = array.array("h", [int(max(-1.0, min(1.0, x)) * vol) for x in samples]).tobytes()
                if segs:                       # nghỉ giữa câu, nối liền vào hàng chờ
                    pcm = bytes(2 * int(rate * (0.05, 0.25, 0.6)[conf["pause"]])) + pcm
                sdl2.SDL_QueueAudio(dev, pcm, len(pcm))
                segs.append([nxt, len(pcm), samples])
                nxt += 1
            if not segs and nxt >= len(items):
                break
        i = segs[0][0] if segs else min(nxt, len(items) - 1)
        box["i"] = i
        if segs and shown != i:
            shown = i
            try:                               # WAV câu đang đọc, để phần chiếu tivi phát tiếng
                with wave.open(os.path.join(DATA, "listen.wav.tmp"), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
                    w.writeframes(array.array("h", [int(max(-1.0, min(1.0, x)) * 32767) for x in segs[0][2]]).tobytes())
                os.replace(os.path.join(DATA, "listen.wav.tmp"), os.path.join(DATA, "listen.wav"))
                st["audio"] = "%d-%d" % (int(began), i)
            except OSError:
                pass
        if dev:
            sdl2.SDL_PauseAudioDevice(dev, int(st["paused"]))
        st.update(i=i, line=items[i][1], text=items[i][0], para=items[i][2:4], standby=standby,
                  status=box["error"] or ("Đang nạp giọng đọc..." if not make[0] else "Tạm dừng" if st["paused"]
                                          else "Đang đọc" if segs else "Đang tạo giọng..."))
        write(STATE, json.dumps(st, ensure_ascii=False))
        time.sleep(0.05)
    for f in (PID, STATE):
        try:
            os.remove(f)
        except OSError:
            pass
    # thoát thẳng: luồng tạo giọng có thể còn đang chạy, dọn dẹp kiểu thường làm onnxruntime sập
    sys.stderr.flush()
    os._exit(0)


class Listener:
    """Phần điều khiển trong trình đọc; âm thanh do serve() phát."""
    def __init__(self):
        self.active, self.row, self.conf, self.st, self.since = False, 0, load_conf(), None, 0
        self.menu = self.warm = False

    def attach(self, book):
        st = read_state()
        self.active = bool(alive() and st and st["book"] == book and not st.get("standby"))
        self.st = st if self.active else None
        return self.active

    def _send(self, lines, line, book, standby):
        items = split_sentences(lines, max(0, line - 60))
        if not items:
            return False
        first = next((n for n, x in enumerate(items) if x[1] >= line), len(items) - 1)
        os.makedirs(DATA, exist_ok=True)
        write(JOB, json.dumps({"book": book, "items": items, "start": first, "standby": standby}, ensure_ascii=False))
        if os.path.exists(STATE):
            os.remove(STATE)
        if alive():
            write(CMD, "play")
        else:
            if os.path.exists(CMD):
                os.remove(CMD)
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "serve"], start_new_session=True,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=open(os.path.join(DATA, "listen.log"), "w"))
            write(PID, str(p.pid))
            self.proc = p
        return True

    def warm_up(self):
        """Mở mục đọc sách: bật dịch vụ và nạp giọng sẵn (chưa gắn với truyện nào)."""
        try:
            if not alive():
                # self.warm vẫn False: màn hình thư viện gọi release() liên tục, không được tắt mất
                self._send(["Xin chào."], 0, "", True)
        except Exception as e:          # nạp sẵn hỏng thì vẫn phải đọc được sách
            sys.stderr.write("không nạp sẵn được giọng: %r\n" % e)

    def shutdown(self):
        """Thoát trình đọc: tắt dịch vụ nếu không đang đọc."""
        if not self.active:
            self.stop()

    def prepare(self, lines, line, book):
        """Mở truyện: nạp giọng và tạo sẵn câu đầu để bấm Nghe là phát ngay."""
        self.active = self.menu = False
        self.warm = self._send(lines[:line + 80], line, book, True)

    def start(self, lines, line, book):
        if self._send(lines, line, book, False):
            self.active, self.st, self.since, self.warm, self.menu = True, None, time.time(), False, False
            self.conf = load_conf()

    def release(self):
        if self.warm and not self.active:
            self.stop()
        self.warm = False

    def stop(self):
        if alive():
            write(CMD, "stop")
            for _ in range(20):
                if getattr(self, "proc", None) and self.proc.poll() is not None or not alive():
                    break
                time.sleep(0.05)
        self.active = False

    def tick(self):
        st = read_state()
        if st and not st.get("standby"):     # bỏ trạng thái cũ của lúc chờ sẵn
            self.st = st
        dead = getattr(self, "proc", None) and self.proc.poll() is not None
        if dead or (not alive() and time.time() - self.since > 2):
            self.active = False
            return None
        return self.st["line"] if self.st else None

    def button(self, b):
        s = sdl2
        d = {s.SDL_CONTROLLER_BUTTON_DPAD_LEFT: -1, s.SDL_CONTROLLER_BUTTON_DPAD_RIGHT: 1}.get(b)
        v = {s.SDL_CONTROLLER_BUTTON_DPAD_UP: -1, s.SDL_CONTROLLER_BUTTON_DPAD_DOWN: 1}.get(b)
        if b in (s.SDL_CONTROLLER_BUTTON_X, s.SDL_CONTROLLER_BUTTON_Y):
            self.menu = not self.menu
        elif b == s.SDL_CONTROLLER_BUTTON_A:        # nút B trên máy
            if self.menu:
                self.menu = False
            else:
                self.stop()
        elif b == s.SDL_CONTROLLER_BUTTON_B:        # nút A trên máy
            write(CMD, "toggle")
        elif b == s.SDL_CONTROLLER_BUTTON_LEFTSHOULDER:
            write(CMD, "prev")
        elif b == s.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:
            write(CMD, "next")
        elif self.menu and v:
            self.row = (self.row + v) % len(ROWS)
        elif self.menu and d:
            k, _, vals = ROWS[self.row]
            self.conf[k] = (self.conf[k] + d) % len(vals)
            write(CONF, "".join("%s=%d\n" % kv for kv in self.conf.items()))
        elif d:
            write(CMD, "pnext" if d > 0 else "pprev")

    def draw(self, renderer, render_text, font, theme):
        rd = renderer.sdlrenderer
        def put(text, cx, y, color):
            tex, w, h = render_text(text, font, color)
            if tex:
                sdl2.SDL_RenderCopy(rd, tex, None, sdl2.SDL_Rect(cx - w // 2, y, w, h))
                sdl2.SDL_DestroyTexture(tex)
        def tri(x, y, d):                            # tam giác chỉ trái (-1) / phải (1)
            sdl2.SDL_SetRenderDrawColor(rd, 235, 240, 235, 255)
            for k in range(16):
                half = (15 - k) * 3 // 4
                sdl2.SDL_RenderDrawLine(rd, x + d * k, y - half, x + d * k, y + half)
        st = self.st or dict(status="Đang nạp giọng đọc...", paused=False)
        renderer.fill((0, 648, 1024, 120), (38, 40, 40, 255))
        cy = 682
        for x, d, bar, two in ((250, -1, True, False), (375, -1, False, True), (640, 1, False, True), (765, 1, True, False)):
            tri(x, cy, d)
            if two:
                tri(x + d * 17, cy, d)
            if bar:
                renderer.fill((x + d * 18 - 2, cy - 11, 5, 23), (235, 240, 235, 255))
        ios.panel(renderer, 480, 650, 64, 64, 32, (205, 232, 205), 255)
        if st.get("paused"):
            sdl2.SDL_SetRenderDrawColor(rd, 25, 45, 30, 255)
            for k in range(22):
                sdl2.SDL_RenderDrawLine(rd, 502 + k, 682 - (21 - k) * 2 // 3, 502 + k, 682 + (21 - k) * 2 // 3)
        else:
            for x in (500, 516):
                renderer.fill((x, 668, 8, 28), (25, 45, 30, 255))
        c = load_conf() if not self.menu else self.conf
        info = "Hẹn giờ: %s     %gx     %s" % (ROWS[4][2][c["sleep"]], SPEEDS[c["speed"]], st.get("status", ""))
        put("◷ " + ROWS[4][2][c["sleep"]], 170, 718, (215, 222, 215))
        put(("%.2fx" % SPEEDS[c["speed"]]).replace(".", ","), 340, 718, (215, 222, 215))
        put("Tắt (B)", 512, 718, (215, 222, 215))
        put("≡♪", 684, 718, (215, 222, 215))
        put("⚙", 854, 718, (215, 222, 215))
        if st.get("status") != "Đang đọc":
            put(st.get("status", ""), 512, 618, (150, 200, 165))
        put("A dừng/tiếp  B thoát  L1/R1 câu  ◄► đoạn  X cài đặt", 512, 743, (140, 155, 145))
        if self.menu:
            ios.panel(renderer, 112, 340, 800, 296, 24, (30, 34, 34), 250, 60)
            for n, (k, label, vals) in enumerate(ROWS):
                yy = 366 + n * 52
                if n == self.row:
                    ios.panel(renderer, 132, yy - 8, 760, 46, 12, (90, 120, 100), 170)
                put(label, 300, yy, (235, 240, 235))
                put("‹  %s  ›" % vals[self.conf[k]], 700, yy, (255, 255, 255))


if __name__ == "__main__" and sys.argv[1:] == ["serve"]:
    serve()
