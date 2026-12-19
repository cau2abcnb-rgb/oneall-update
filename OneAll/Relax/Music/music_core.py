# -*- coding: utf-8 -*-
"""Loi cua app Nghe nhac (Thu gian): khong ve giao dien, khong goi mang.

Gom: quet nhac trong the SD, tim khong dau, yeu thich/playlist, cai dat (co kiem tra gioi han),
hen gio tat, cau hinh EQ cho mpv, truy van nhac Viet moi nhat theo the loai.
Moi ham deu thuan (pure) de kiem thu duoc tren may tinh.
"""
import os, json, time, unicodedata, re

AUDIO_EXTS = (".mp3", ".flac", ".ogg", ".m4a", ".aac", ".wav", ".opus")
COVER_EXTS = (".jpg", ".jpeg", ".png")                    # gfx (pygame/PIL) doc duoc cac dinh dang nay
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


# ---------------------------------------------------------------- anh bia bai hat (trong the nho)
def find_cover(track_path, covers_dir=None):
    """Tim anh bia cua mot bai. Thu theo thu tu:
       1) cung ten voi bai, cung thu muc: <thu_muc>/<ten_bai>.jpg|jpeg|png
       2) thu muc anh bia (covers_dir): <covers_dir>/<ten_bai>.jpg|jpeg|png
       3) anh chung cua album: cover|folder.jpg|png trong cung thu muc bai
    Tra ve duong dan hoac None."""
    if not track_path:
        return None
    d, fn = os.path.split(track_path)
    stem = os.path.splitext(fn)[0]
    cands = [os.path.join(d, stem + e) for e in COVER_EXTS]              # anh rieng, cung thu muc bai
    if covers_dir:
        cands += [os.path.join(covers_dir, stem + e) for e in COVER_EXTS]  # anh rieng trong thu muc covers
    cands += [os.path.join(d, n + e) for n in SIDE_COVER_NAMES for e in COVER_EXTS]   # anh chung cua album
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def cover_status(tracks, covers_dir=None):
    """-> [(bai, duong_anh_hoac_None)] de man hinh 'Anh bai hat' hien trang thai tung bai."""
    return [(t, find_cover(t.get("path") or "", covers_dir)) for t in tracks]


# ---------------------------------------------------------------- anh bia nhung trong file (ID3 / FLAC / M4A)
SIDE_COVER_NAMES = ("cover", "folder", "front", "album")   # ten anh chung cua album (them front/album)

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


def _parse_flac_picture(b):
    """Khoi METADATA_BLOCK_PICTURE cua FLAC -> bytes anh, hoac None."""
    try:
        i = 4
        i += 4 + int.from_bytes(b[i:i + 4], "big")          # mime
        i += 4 + int.from_bytes(b[i:i + 4], "big")          # mo ta
        i += 16                                              # rong, cao, do sau mau, so mau
        n = int.from_bytes(b[i:i + 4], "big")
        img = b[i + 4:i + 4 + n]
        return img or None
    except Exception:
        return None


def flac_cover(path):
    """Anh bia nhung trong .flac (khoi PICTURE). Chi doc phan metadata dau file."""
    try:
        with open(path, "rb") as f:
            if f.read(4) != b"fLaC":
                return None
            for _ in range(64):
                h = f.read(4)
                if len(h) < 4:
                    return None
                last, typ, ln = h[0] & 0x80, h[0] & 0x7F, int.from_bytes(h[1:4], "big")
                if typ == 6:
                    if ln > 16 * 1024 * 1024:
                        return None
                    return _parse_flac_picture(f.read(ln))
                f.seek(ln, 1)
                if last:
                    return None
    except OSError:
        return None
    return None


def _mp4_find(buf, start, end, path):
    """Tim atom theo duong dan trong buf[start:end] -> (bat_dau_noi_dung, ket_thuc) hoac None."""
    pos = start
    while pos + 8 <= end:
        size = int.from_bytes(buf[pos:pos + 4], "big")
        typ = buf[pos + 4:pos + 8]
        hdr = 8
        if size == 1:
            size = int.from_bytes(buf[pos + 8:pos + 16], "big")
            hdr = 16
        elif size == 0:
            size = end - pos
        if size < hdr:
            return None
        if typ == path[0]:
            body = pos + hdr + (4 if typ == b"meta" else 0)      # meta co 4 byte version/flags
            stop = min(pos + size, end)
            if len(path) == 1:
                return (body, stop)
            r = _mp4_find(buf, body, stop, path[1:])
            if r:
                return r
        pos += size
    return None


def m4a_cover(path):
    """Anh bia nhung trong .m4a/.mp4 (atom covr). Doc atom moov, khong doc phan nhac."""
    buf = None
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            total = f.tell()
            pos = 0
            while pos + 8 <= total:
                f.seek(pos)
                h = f.read(16)
                size, typ = int.from_bytes(h[:4], "big"), h[4:8]
                if size == 1:
                    size = int.from_bytes(h[8:16], "big")
                elif size == 0:
                    size = total - pos
                if size < 8:
                    return None
                if typ == b"moov":
                    if size > 32 * 1024 * 1024:
                        return None
                    f.seek(pos)
                    buf = f.read(size)
                    break
                pos += size
    except OSError:
        return None
    if not buf:
        return None
    r = _mp4_find(buf, 0, len(buf), (b"moov", b"udta", b"meta", b"ilst", b"covr"))
    if not r:
        return None
    d = _mp4_find(buf, r[0], r[1], (b"data",))
    if not d:
        return None
    return buf[d[0] + 8:d[1]] or None                       # bo 8 byte loai/ngon ngu



def cover_bytes(track_path, covers_dir=None):
    """Anh bia cua bai (bytes), thu theo thu tu:
       1) file anh roi: find_cover (cung ten, thu muc covers, cover/folder/front/album)
       2) anh nhung trong file: ID3 (mp3), FLAC PICTURE, M4A covr.
    Khong co -> None."""
    p = find_cover(track_path, covers_dir)
    if p:
        try:
            with open(p, "rb") as f:
                return f.read(4 * 1024 * 1024)
        except OSError:
            pass
    low = (track_path or "").lower()
    if low.endswith(".mp3"):
        return id3_cover(track_path)
    if low.endswith(".flac"):
        return flac_cover(track_path)
    if low.endswith((".m4a", ".aac")):
        return m4a_cover(track_path)
    return None


# ---------------------------------------------------------------- loi bai hat (LRC)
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


def lyric_index(synced, pos):
    """Dong dang hat o thoi diem pos (giay). -1 neu chua toi dong dau."""
    if not synced:
        return -1
    return _bisect.bisect_right([t for t, _ in synced], pos or 0.0) - 1


def local_lyrics(path):
    """Loi di kem file (ten-bai.lrc hoac ten-bai.txt cung thu muc). -> dict hoac None."""
    base = os.path.splitext(path)[0]
    for ext in (".lrc", ".txt"):
        if os.path.isfile(base + ext):
            try:
                with open(base + ext, encoding="utf-8", errors="replace") as f:
                    lyr = parse_lyrics(f.read(512 * 1024))      # gioi han: file .lrc hong/qua lon khong lam day RAM 1GB
            except OSError:
                continue
            if lyr["synced"] or lyr["plain"]:
                lyr["state"] = "done"
                return lyr
    return None



# ---------------------------------------------------------------- cai dat (co kiem tra gioi han)
SLEEP_CHOICES = (0, 15, 30, 45, 60, 90)
VIEW_CHOICES = ("led", "disc", "cover")
# Nen LED: kieu hinh, bang mau (mau tam, mau mep), mat do luoi (cot, hang)
LED_STYLES = ("wave", "bars", "rings", "rain")
LED_PALETTES = {
    "xanh": ((120, 240, 120), (37, 244, 238)),
    "lua": ((255, 240, 120), (255, 90, 60)),
    "tim": ((255, 170, 240), (138, 58, 255)),
    "trang": ((255, 255, 255), (120, 120, 135)),
}
LED_DENSITY = {"thua": (32, 22), "vua": (44, 22), "day": (64, 30)}
LED_ENGINES = ("py", "mpv")   # py = Python ve (mac dinh); mpv = mpv tu ve pho nhac that bang bo loc lavfi (nhay theo am thanh)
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
    "cover_dir": "",                                   # rong = <music_root>/covers
    "view": "led",                                     # led | disc | cover (kieu hien thi man Dang phat)
    "lyrics": True,                                    # hien loi bai hat (file .lrc cung ten)
    "telex": True,                                     # go Telex tren ban phim ao (L1/R1 bat tat)
    "led_style": "wave",                               # wave | bars | rings | rain
    "led_palette": "xanh",                             # xem LED_PALETTES
    "led_density": "vua",                              # thua | vua | day (xem LED_DENSITY)
    "led_engine": "py",                                # py | mpv (xem LED_ENGINES; mpv chi ap dung cho kieu Song/Cot)
    "lyrics_online": True,                             # khong co file .lrc thi tai loi tu lrclib.net (gui ten bai + ca si)
    "repeat": "all",
    "shuffle": False,
    "sleep_min": 0,
    "eq": "phang",
    "eq_custom": [0, 0, 0, 0, 0],
    "speed": 1.0,
    "volume": 70,
    "online_yt": True,
    "online_archive": True,
    "online_sc": True,                                 # v2.0.6: SoundCloud qua yt-dlp (chi tac dung khi co yt-dlp)
    "online_ytm": True,                                # v2.0.6: YouTube Music qua yt-dlp
    "skin": "c2a00",                                   # v2.0.6: chu de man hinh Dang phat (xem music_skin.py); "off" = kieu LED/Dia/Anh bia cu
    "genres": ["pop", "ballad", "rap", "indie", "remix"],
}


def clean_settings(raw):
    """Nhan cai dat tu file (co the hong / sai kieu): sua ve gia tri hop le, khong nem loi."""
    s = dict(DEFAULTS)
    raw = raw if isinstance(raw, dict) else {}
    s["music_root"] = str(raw.get("music_root") or DEFAULTS["music_root"])
    s["cover_dir"] = str(raw.get("cover_dir") or "")
    s["view"] = raw.get("view") if raw.get("view") in VIEW_CHOICES else DEFAULTS["view"]
    s["lyrics"] = bool(raw.get("lyrics", DEFAULTS["lyrics"]))
    s["telex"] = bool(raw.get("telex", DEFAULTS["telex"]))
    s["led_style"] = raw.get("led_style") if raw.get("led_style") in LED_STYLES else DEFAULTS["led_style"]
    s["led_palette"] = raw.get("led_palette") if raw.get("led_palette") in LED_PALETTES else DEFAULTS["led_palette"]
    s["led_density"] = raw.get("led_density") if raw.get("led_density") in LED_DENSITY else DEFAULTS["led_density"]
    s["led_engine"] = raw.get("led_engine") if raw.get("led_engine") in LED_ENGINES else DEFAULTS["led_engine"]
    s["lyrics_online"] = bool(raw.get("lyrics_online", DEFAULTS["lyrics_online"]))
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
    s["online_sc"] = bool(raw.get("online_sc", True))
    s["online_ytm"] = bool(raw.get("online_ytm", True))
    sk = str(raw.get("skin", DEFAULTS["skin"]) or "")
    s["skin"] = sk if (sk == "off" or re.match(r"^[a-z0-9_-]{1,24}$", sk)) else DEFAULTS["skin"]
    g = raw.get("genres")
    s["genres"] = [x for x in g if x in GENRES] if isinstance(g, list) else list(DEFAULTS["genres"])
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


def remove_playlist(d, name):
    if name not in d["playlists"]:
        raise ValueError("khong co playlist")
    del d["playlists"][name]


def remove_from_playlist(d, name, track_id):
    lst = d["playlists"].get(name)
    if lst is None:
        raise ValueError("khong co playlist")
    d["playlists"][name] = [t for t in lst if t.get("id") != track_id]


def toggle_favorite(d, track):
    fav = d.setdefault("favorites", [])
    key = track["id"]
    if any(t["id"] == key for t in fav):
        d["favorites"] = [t for t in fav if t["id"] != key]
        return False
    fav.append({k: track.get(k, "") for k in ("id", "path", "title", "artist", "src", "url")})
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
        lst.append({k: track.get(k, "") for k in ("id", "path", "title", "artist", "src", "url")})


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


def eq_af(gains):
    """Chuoi bo loc mpv (lavfi equalizer) cho 5 dai; bo qua neu tat ca bang 0."""
    if not any(gains):
        return ""
    parts = ["equalizer=f=%d:width_type=o:width=1:g=%d" % (f, g) for f, g in zip(EQ_BANDS, gains)]
    return "lavfi=[%s]" % ",".join(parts)


# ---------------------------------------------------------------- hieu ung LED (mpv tu ve, thoi gian thuc)
# mpv ve phổ/sóng ngay trong bo loc video (C, nhanh), roi thu nho thanh luoi 48x24 o va nhan voi mat na cham.
# Khong doc du lieu ve Python nen khong bi tre (xem tests/music_visual_test.py).
VIZ_PALETTES = {                # ten -> cac mau tu DINH xuong DAY (dai mau chuyen dan theo chieu cao), cho LED mpv
    "xanh": ["0xffe14a", "0x9cff3a", "0x25f4ee", "0x3a6bff"],
    "lua": ["0xffffff", "0xffe14a", "0xff8a3a", "0xff3a5a"],
    "tim": ["0xffffff", "0xff8ad0", "0xff3acd", "0x8a3aff"],
    "trang": ["0xffffff", "0xdddddd", "0xaaaaaa", "0x777777"],
}
VIZ_DENSITY = {"thua": (32, 24), "vua": (64, 48), "day": (128, 96)}   # (cot, hang); o luoi = 1024/cot x 768/hang
VIZ_STYLE_KIND = {"wave": "wave", "bars": "led"}   # kieu LED Python -> kieu lavfi (rings/rain khong co ban mpv)


def viz_kind(settings):
    """'led' | 'wave' neu nen LED nen do mpv ve (engine=mpv, view=led, kieu Song/Cot); nguoc lai '' (Python ve)."""
    if settings.get("skin", "off") != "off":          # v2.0.6: co chu de thi khong ve nen LED bang mpv
        return ""
    if settings.get("view") == "led" and settings.get("led_engine") == "mpv":
        return VIZ_STYLE_KIND.get(settings.get("led_style"), "")
    return ""


VIZ_DIR = "/tmp/music_viz"
VIZ_W, VIZ_H = 1024, 768             # bang kich thuoc man hinh (khong letterbox)
VIZ_BASE_W, VIZ_BASE_H = 512, 384    # phổ tinh o do phan giai thap hon cho nhe CPU


def viz_grad_path(palette="xanh"):
    return os.path.join(VIZ_DIR, "grad_%s_%dx%d.png" % (palette if palette in VIZ_PALETTES else "xanh", VIZ_W, VIZ_H))


def viz_mask_path(density="vua"):
    cols, rows = VIZ_DENSITY.get(density, VIZ_DENSITY["vua"])
    return os.path.join(VIZ_DIR, "dot_mask_%dx%d.png" % (cols, rows))


def viz_lavfi(kind, palette="xanh", density="vua"):
    """Chuoi lavfi-complex cho mpv. kind: 'led' (cot phổ) | 'wave' (song). Khac -> '' (tat).
    Phổ ve trang; nhan voi mat na cham (luoi) roi voi anh gradient (mau theo chieu cao)."""
    if palette not in VIZ_PALETTES:
        palette = "xanh"
    cols, rows = VIZ_DENSITY.get(density, VIZ_DENSITY["vua"])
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
        pitch = w // VIZ_DENSITY.get(density, VIZ_DENSITY["vua"])[0]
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
        write_gradient(g, VIZ_PALETTES.get(palette, VIZ_PALETTES["xanh"]))
    return True


# ---------------------------------------------------------------- loi tu lrclib (gop tu 1.6.6)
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
