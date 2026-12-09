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
    cands += [os.path.join(d, n + e) for n in ("cover", "folder") for e in COVER_EXTS]   # anh chung cua album
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def cover_status(tracks, covers_dir=None):
    """-> [(bai, duong_anh_hoac_None)] de man hinh 'Anh bai hat' hien trang thai tung bai."""
    return [(t, find_cover(t.get("path") or "", covers_dir)) for t in tracks]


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
    "cover_dir": "",                                   # rong = <music_root>/covers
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
}


def clean_settings(raw):
    """Nhan cai dat tu file (co the hong / sai kieu): sua ve gia tri hop le, khong nem loi."""
    s = dict(DEFAULTS)
    raw = raw if isinstance(raw, dict) else {}
    s["music_root"] = str(raw.get("music_root") or DEFAULTS["music_root"])
    s["cover_dir"] = str(raw.get("cover_dir") or "")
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
