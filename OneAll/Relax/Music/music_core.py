# -*- coding: utf-8 -*-
"""Loi cua app Nghe nhac (Thu gian): khong ve giao dien, khong goi mang.

Gom: quet nhac trong the SD, tim khong dau, yeu thich/playlist, cai dat (co kiem tra gioi han),
hen gio tat, cau hinh EQ cho mpv, truy van nhac Viet moi nhat theo the loai.
Moi ham deu thuan (pure) de kiem thu duoc tren may tinh.
"""
import os, json, time, unicodedata, re

AUDIO_EXTS = (".mp3", ".flac", ".ogg", ".m4a", ".aac", ".wav", ".opus")
MAX_DEPTH = 4
MAX_FILES = 5000


# ---------------------------------------------------------------- tim kiem khong dau
def norm(text):
    """Bo dau tieng Viet, chu thuong; đ -> d (giong 'Phim Hay' = 'phim hay')."""
    t = unicodedata.normalize("NFD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def words_of(q):
    return [w for w in re.split(r"[^0-9a-zA-Z]+", norm(q)) if w][:6]


def match(title, q):
    """Moi tu trong cau tim phai xuat hien trong tieu de (khong dau, khong phan biet hoa thuong)."""
    ws = words_of(q)
    if not ws:
        return False
    t = norm(title)
    return all(w in t for w in ws)


def search_tracks(tracks, q):
    return [t for t in tracks if match(t.get("title", ""), q) or match(t.get("artist", ""), q)]


# ---------------------------------------------------------------- quet nhac trong the SD
def parse_name(filename):
    """'Son Tung M-TP - Chac ai do se ve.mp3' -> (artist, title). Khong co ' - ' thi artist rong."""
    base = os.path.splitext(os.path.basename(filename))[0].strip()
    if " - " in base:
        a, t = base.split(" - ", 1)
        return a.strip(), t.strip()
    return "", base


def scan_library(root, max_depth=MAX_DEPTH, max_files=MAX_FILES):
    """Duyet thu muc nhac (bo qua thu muc an, gioi han do sau va so file de khong treo may)."""
    out = []
    if not root or not os.path.isdir(root):
        return out
    base_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if dirpath.count(os.sep) - base_depth >= max_depth:
            dirnames[:] = []
        for fn in sorted(filenames):
            if fn.startswith(".") or not fn.lower().endswith(AUDIO_EXTS):
                continue
            artist, title = parse_name(fn)
            out.append({"id": os.path.join(dirpath, fn), "path": os.path.join(dirpath, fn),
                        "title": title, "artist": artist, "src": "sd"})
            if len(out) >= max_files:
                return out
    return out


# ---------------------------------------------------------------- cai dat (co kiem tra gioi han)
SLEEP_CHOICES = (0, 15, 30, 45, 60, 90)
REPEAT_CHOICES = ("off", "all", "one")
EQ_PRESETS = {
    "phang": [0, 0, 0, 0, 0],
    "bass": [6, 4, 0, 0, 0],
    "giong_hat": [-2, 0, 3, 4, 2],
    "rock": [4, 2, -1, 3, 5],
    "pop": [-1, 2, 4, 2, -1],
}
EQ_BANDS = (60, 250, 1000, 4000, 12000)   # Hz
DEFAULTS = {
    "music_root": "/mnt/SDCARD/Music",
    "repeat": "all",
    "shuffle": False,
    "sleep_min": 0,
    "eq": "phang",
    "eq_custom": [0, 0, 0, 0, 0],
    "speed": 1.0,
    "volume": 70,
    "online_yt": True,
    "online_archive": True,
    "genres": ["pop", "ballad", "rap", "indie", "remix"],
    "view": "disc",            # disc | led | cover (kieu hien thi man Dang phat)
    "lyrics": True,            # mac dinh hien loi bai hat
    "cover_mode": "auto",      # auto: anh cua bai | custom: anh rieng (cover_custom)
    "cover_custom": "",
    "led_palette": "xanh",     # bang mau LED (xem LED_PALETTES)
    "led_density": "vua",      # mat do luoi (xem LED_DENSITY)
}
VIEW_CHOICES = ("disc", "led", "wave", "cover")   # dia | cot LED | song LED | anh bia
COVER_MODES = ("auto", "custom")
LED_PALETTES = {                # ten -> cac mau tu DINH xuong DAY (dai mau chuyen dan theo chieu cao)
    "xanh": ["0xffe14a", "0x9cff3a", "0x25f4ee", "0x3a6bff"],
    "lua": ["0xffffff", "0xffe14a", "0xff8a3a", "0xff3a5a"],
    "tim": ["0xffffff", "0xff8ad0", "0xff3acd", "0x8a3aff"],
    "trang": ["0xffffff", "0xdddddd", "0xaaaaaa", "0x777777"],
}
LED_DENSITY = {                 # ten -> (cot, hang); o luoi = 1024/cot x 768/hang (cot 64 -> o 16 px)
    "thua": (32, 24),
    "vua": (64, 48),
    "day": (128, 96),
}
KEEP_FIELDS = ("id", "path", "title", "artist", "src", "url", "thumb")


def clean_settings(raw):
    """Nhan cai dat tu file (co the hong / sai kieu): sua ve gia tri hop le, khong nem loi."""
    s = dict(DEFAULTS)
    raw = raw if isinstance(raw, dict) else {}
    s["music_root"] = str(raw.get("music_root") or DEFAULTS["music_root"])
    s["repeat"] = raw.get("repeat") if raw.get("repeat") in REPEAT_CHOICES else DEFAULTS["repeat"]
    s["shuffle"] = bool(raw.get("shuffle", DEFAULTS["shuffle"]))
    try:
        sm = int(raw.get("sleep_min", 0))
    except (TypeError, ValueError):
        sm = 0
    s["sleep_min"] = sm if sm in SLEEP_CHOICES else 0
    s["eq"] = raw.get("eq") if raw.get("eq") in EQ_PRESETS or raw.get("eq") == "custom" else DEFAULTS["eq"]
    cust = raw.get("eq_custom") if isinstance(raw.get("eq_custom"), list) else []
    s["eq_custom"] = [max(-12, min(12, int(x))) if isinstance(x, (int, float)) else 0
                      for x in (cust + [0] * 5)[:5]]
    try:
        sp = float(raw.get("speed", 1.0))
    except (TypeError, ValueError):
        sp = 1.0
    s["speed"] = min(2.0, max(0.5, sp))
    try:
        vol = int(raw.get("volume", 70))
    except (TypeError, ValueError):
        vol = 70
    s["volume"] = min(100, max(0, vol))
    s["online_yt"] = bool(raw.get("online_yt", True))
    s["online_archive"] = bool(raw.get("online_archive", True))
    g = raw.get("genres")
    s["genres"] = [x for x in g if x in GENRES] if isinstance(g, list) else list(DEFAULTS["genres"])
    s["view"] = raw.get("view") if raw.get("view") in VIEW_CHOICES else DEFAULTS["view"]
    s["lyrics"] = bool(raw.get("lyrics", DEFAULTS["lyrics"]))
    s["cover_mode"] = raw.get("cover_mode") if raw.get("cover_mode") in COVER_MODES else DEFAULTS["cover_mode"]
    s["cover_custom"] = str(raw.get("cover_custom") or "")
    s["led_palette"] = raw.get("led_palette") if raw.get("led_palette") in LED_PALETTES else DEFAULTS["led_palette"]
    s["led_density"] = raw.get("led_density") if raw.get("led_density") in LED_DENSITY else DEFAULTS["led_density"]
    return s


def load_settings(path):
    try:
        with open(path, encoding="utf-8") as f:
            return clean_settings(json.load(f))
    except Exception:
        return clean_settings({})


def save_settings(path, s):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(clean_settings(s), f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


# ---------------------------------------------------------------- yeu thich va playlist
def load_lists(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("playlists"), dict):
            return d
    except Exception:
        pass
    return {"favorites": [], "playlists": {}}


def save_lists(path, d):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def toggle_favorite(d, track):
    fav = d.setdefault("favorites", [])
    key = track["id"]
    if any(t["id"] == key for t in fav):
        d["favorites"] = [t for t in fav if t["id"] != key]
        return False
    fav.append({k: track.get(k, "") for k in KEEP_FIELDS})
    return True


def create_playlist(d, name):
    name = (name or "").strip()[:40]
    if not name:
        raise ValueError("ten playlist trong")
    if name in d["playlists"]:
        raise ValueError("playlist da ton tai")
    d["playlists"][name] = []
    return name


def add_to_playlist(d, name, track):
    lst = d["playlists"].get(name)
    if lst is None:
        raise ValueError("khong co playlist")
    if not any(t["id"] == track["id"] for t in lst):
        lst.append({k: track.get(k, "") for k in KEEP_FIELDS})


def remove_playlist(d, name):
    if name not in d["playlists"]:
        raise ValueError("khong co playlist")
    del d["playlists"][name]


def remove_from_playlist(d, name, track_id):
    lst = d["playlists"].get(name)
    if lst is None:
        raise ValueError("khong co playlist")
    d["playlists"][name] = [t for t in lst if t.get("id") != track_id]


# ---------------------------------------------------------------- hen gio tat
def sleep_remaining(now, end_at):
    """Giay con lai cua hen gio; 0 neu chua hen (end_at=None) hoac da den gio."""
    if not end_at:
        return 0
    return max(0, int(end_at - now))


def sleep_end(now, minutes):
    return None if not minutes else now + minutes * 60


# ---------------------------------------------------------------- EQ cho mpv
def eq_gains(s):
    if s.get("eq") == "custom":
        return list(s["eq_custom"])
    return list(EQ_PRESETS.get(s.get("eq"), EQ_PRESETS["phang"]))


def eq_parts(gains):
    if not any(gains):
        return []
    return ["equalizer=f=%d:width_type=o:width=1:g=%d" % (f, g) for f, g in zip(EQ_BANDS, gains)]


def eq_af(gains):
    """Chuoi bo loc mpv (lavfi equalizer) cho 5 dai; bo qua neu tat ca bang 0."""
    parts = eq_parts(gains)
    return "lavfi=[%s]" % ",".join(parts) if parts else ""


# ---------------------------------------------------------------- hieu ung LED (mpv tu ve, thoi gian thuc)
# mpv ve phổ/sóng ngay trong bo loc video (C, nhanh), roi thu nho thanh luoi 48x24 o va nhan voi mat na cham.
# Khong doc du lieu ve Python nen khong bi tre (xem tests/music_visual_test.py).
VIZ_DIR = "/tmp/music_viz"
VIZ_W, VIZ_H = 1024, 768             # bang kich thuoc man hinh (khong letterbox)
VIZ_BASE_W, VIZ_BASE_H = 512, 384    # phổ tinh o do phan giai thap hon cho nhe CPU


def viz_grad_path(palette="xanh"):
    return os.path.join(VIZ_DIR, "grad_%s_%dx%d.png" % (palette if palette in LED_PALETTES else "xanh", VIZ_W, VIZ_H))


def viz_mask_path(density="vua"):
    cols, rows = LED_DENSITY.get(density, LED_DENSITY["vua"])
    return os.path.join(VIZ_DIR, "dot_mask_%dx%d.png" % (cols, rows))


def viz_lavfi(kind, palette="xanh", density="vua"):
    """Chuoi lavfi-complex cho mpv. kind: 'led' (cot phổ) | 'wave' (song). Khac -> '' (tat).
    Phổ ve trang; nhan voi mat na cham (luoi) roi voi anh gradient (mau theo chieu cao)."""
    if palette not in LED_PALETTES:
        palette = "xanh"
    cols, rows = LED_DENSITY.get(density, LED_DENSITY["vua"])
    white = "0xffffff|0xffffff"
    if kind == "led":
        src = "showfreqs=s=%dx%d:mode=bar:ascale=log:fscale=log:colors=%s" % (VIZ_BASE_W, VIZ_BASE_H, white)
    elif kind == "wave":
        src = "showwaves=s=%dx%d:mode=cline:colors=%s" % (VIZ_BASE_W, VIZ_BASE_H, white)
    else:
        return ""
    return ("[aid1]%s,format=rgb24,scale=%d:%d:flags=area,scale=%d:%d:flags=neighbor[big];"
            "movie=%s,format=rgb24[mask];movie=%s,format=rgb24[grad];"
            "[big][mask]blend=all_mode=multiply[m1];[m1][grad]blend=all_mode=multiply[vo]"
            % (src, cols, rows, VIZ_W, VIZ_H, viz_mask_path(density), viz_grad_path(palette)))


def write_gradient(path, stops, w=VIZ_W, h=VIZ_H):
    """PNG RGB: dai mau theo chieu cao (stops tu tren xuong duoi, noi suy tuyen tinh)."""
    import zlib, struct
    rgb = [tuple(int(c[i:i + 2], 16) for i in (2, 4, 6)) for c in stops]
    n = len(rgb)
    rows = []
    for y in range(h):
        t = y / float(max(1, h - 1)) * (n - 1)
        i = min(int(t), n - 2) if n > 1 else 0
        f = t - i if n > 1 else 0.0
        c = rgb[i] if n == 1 else tuple(int(round(rgb[i][k] + (rgb[i + 1][k] - rgb[i][k]) * f)) for k in range(3))
        rows.append(b"\x00" + bytes(c) * w)
    raw = b"".join(rows)

    def chunk(tag, data):
        cc = struct.pack(">I", len(data)) + tag + data
        return cc + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(png)
    os.replace(tmp, path)
    return path


def write_dot_mask(path=None, w=VIZ_W, h=VIZ_H, pitch=None, dot=None, density="vua"):
    """Ghi PNG (RGB, khong nen) gom cac cham trang tren nen den: mot cham o moi o luoi.
    Mot o = pitch px (o vuong). Tao nhanh: moi hang chi ghep lai mau cua mot o."""
    import zlib, struct
    if path is None:
        path = viz_mask_path(density)
    if pitch is None:
        pitch = w // LED_DENSITY.get(density, LED_DENSITY["vua"])[0]
    if dot is None:
        dot = max(2, int(pitch * 0.7))
    r2 = (dot / 2.0) ** 2
    half = pitch // 2
    cell = []                                   # mot hang trong o (pitch byte mau)
    for ry in range(pitch):
        dy = ry - half
        cell.append(bytes(v for rx in range(pitch) for v in ((255, 255, 255) if (rx - half) ** 2 + dy * dy <= r2 else (0, 0, 0))))
    reps = w // pitch
    rowbytes = []
    for y in range(h):
        pix = cell[y % pitch]
        rowbytes.append(b"\x00" + pix * reps + bytes(3 * (w - reps * pitch)))
    raw = b"".join(rowbytes)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(png)
    os.replace(tmp, path)
    return path


def ensure_viz_mask(density="vua", palette="xanh"):
    """Dam bao co du mat na cham va anh gradient cho mau/mat do da chon. -> True neu san sang."""
    path = viz_mask_path(density)
    if not os.path.isfile(path) or os.path.getsize(path) < 1000:
        write_dot_mask(path, density=density)
    g = viz_grad_path(palette)
    if not os.path.isfile(g) or os.path.getsize(g) < 1000:
        write_gradient(g, LED_PALETTES.get(palette, LED_PALETTES["xanh"]))
    return True


# ---------------------------------------------------------------- nhac Viet moi nhat theo the loai
GENRES = {
    "pop": "nhạc pop",
    "ballad": "nhạc ballad",
    "rap": "rap việt",
    "indie": "indie việt",
    "remix": "remix việt",
    "bolero": "bolero",
    "lofi": "lofi chill",
    "thieu_nhi": "nhạc thiếu nhi",
    "nhac_phim": "nhạc phim",
}


def latest_queries(genre_key, year, extra=""):
    """Truy van tim bai Viet moi nhat cua the loai. Them nam de uu tien bai moi."""
    g = GENRES.get(genre_key)
    if not g:
        raise ValueError("the loai khong hop le")
    base = "%s mới nhất %s" % (g, year)
    return [base] + ([base + " " + extra] if extra else [])


def now_ts():
    return time.time()


# ---------------------------------------------------------------- anh bia
SIDE_COVER_NAMES = ("cover", "folder", "front", "album")
IMG_EXTS = (".jpg", ".jpeg", ".png")


def _id3_syncsafe(b):
    return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]


def _parse_apic(body):
    """Frame APIC (anh nhung trong ID3v2) -> bytes anh, hoac None."""
    if len(body) < 4:
        return None
    enc = body[0]
    i = body.find(b"\x00", 1)            # MIME type, ket thuc bang 0
    if i < 0:
        return None
    i += 2                              # bo qua byte loai anh (picture type)
    if enc in (1, 2):                   # UTF-16: mo ta ket thuc bang 00 00 (can chan 2 byte)
        k = i
        while k + 1 < len(body) and not (body[k] == 0 and body[k + 1] == 0):
            k += 2
        i = k + 2
    else:
        k = body.find(b"\x00", i)
        if k < 0:
            return None
        i = k + 1
    img = body[i:]
    return img or None


def id3_cover(path):
    """Doc anh bia nhung trong mp3 (ID3v2.3 / v2.4). Chi doc phan tag dau file. -> bytes hoac None."""
    try:
        with open(path, "rb") as f:
            head = f.read(10)
            if len(head) < 10 or head[:3] != b"ID3":
                return None
            ver = head[3]
            flags = head[5]
            size = _id3_syncsafe(head[6:10])
            if size > 16 * 1024 * 1024:
                return None
            tag = f.read(size)
    except OSError:
        return None
    if ver not in (3, 4):
        return None
    pos = 0
    if flags & 0x40:                    # co extended header: bo qua
        ext = _id3_syncsafe(tag[0:4]) if ver == 4 else int.from_bytes(tag[0:4], "big") + 4
        pos = ext
    while pos + 10 <= len(tag):
        fid = tag[pos:pos + 4]
        if fid[:1] == b"\x00":
            break
        fsz = _id3_syncsafe(tag[pos + 4:pos + 8]) if ver == 4 else int.from_bytes(tag[pos + 4:pos + 8], "big")
        body = tag[pos + 10:pos + 10 + fsz]
        pos += 10 + fsz
        if fid == b"APIC":
            return _parse_apic(body)
    return None


def local_cover_bytes(path):
    """Anh bia cho file nhac trong the: cover.jpg/folder.jpg/ten-bai.jpg cung thu muc, roi anh nhung ID3."""
    base = os.path.splitext(path)[0]
    folder = os.path.dirname(path)
    cands = [base + e for e in IMG_EXTS] + [os.path.join(folder, n + e) for n in SIDE_COVER_NAMES for e in IMG_EXTS]
    for c in cands:
        if os.path.isfile(c):
            try:
                with open(c, "rb") as f:
                    return f.read(4 * 1024 * 1024)
            except OSError:
                pass
    if path.lower().endswith(".mp3"):
        return id3_cover(path)
    return None


# ---------------------------------------------------------------- loi bai hat
import bisect as _bisect
_LRC_TS = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")


def parse_lrc(text):
    """Loi dong bo kieu LRC: [mm:ss.xx]cau hat -> [(giay, cau)] da sap xep."""
    out = []
    for line in str(text or "").splitlines():
        stamps = _LRC_TS.findall(line)
        if not stamps:
            continue
        words = _LRC_TS.sub("", line).strip()
        for m, sec, frac in stamps:
            t = int(m) * 60 + int(sec) + (int(frac) / (10 ** len(frac)) if frac else 0.0)
            out.append((t, words))
    out.sort(key=lambda x: x[0])
    return out


def parse_lyrics(text):
    """Chuoi loi (co the la LRC hoac chu thuong) -> {'synced': [...], 'plain': [...]}."""
    text = str(text or "")
    synced = parse_lrc(text)
    if synced:
        return {"synced": synced, "plain": []}
    plain = [l.strip() for l in text.splitlines() if l.strip()]
    return {"synced": [], "plain": plain}


def local_lyrics(path):
    """Loi di kem file (ten-bai.lrc hoac ten-bai.txt cung thu muc). -> dict hoac None."""
    base = os.path.splitext(path)[0]
    for ext in (".lrc", ".txt"):
        if os.path.isfile(base + ext):
            try:
                with open(base + ext, encoding="utf-8", errors="replace") as f:
                    lyr = parse_lyrics(f.read())
            except OSError:
                continue
            if lyr["synced"] or lyr["plain"]:
                lyr["state"] = "done"
                return lyr
    return None


def lyrics_from_lrclib(data):
    """Ket qua JSON cua lrclib.net -> dict loi (hoac None neu khong co)."""
    if not isinstance(data, dict):
        return None
    if data.get("syncedLyrics"):
        lyr = parse_lyrics(data["syncedLyrics"])
    elif data.get("plainLyrics"):
        lyr = parse_lyrics(data["plainLyrics"])
    else:
        return None
    lyr["state"] = "done"
    return lyr


def lyric_index(synced, pos):
    """Dong dang hat o thoi diem pos (giay). -1 neu chua toi dong dau."""
    if not synced:
        return -1
    return _bisect.bisect_right([t for t, _ in synced], pos or 0.0) - 1
