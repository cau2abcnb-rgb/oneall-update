# -*- coding: utf-8 -*-
"""Tim phim tren Internet Archive + lich su tim kiem (khong phu thuoc giao dien, khong mang).

Cach tim:
  1. Tach cau tim thanh cac NHOM tu. Cum tieng Viet da biet ("hoạt hình", "kinh dị", ...)
     doi sang tu khoa tieng Anh ma Internet Archive dung ("animation", "cartoon", "horror", ...).
     Tu con lai giu nguyen (ten phim tieng Anh, so, ten rieng).
  2. Truy van CHINH XAC: moi nhom phai khop it nhat mot tu (AND giua cac nhom, OR trong nhom),
     tim trong tieu de, chu de va mo ta.
  3. Neu khong co ket qua nao, dung truy van GAN DUNG: chi can khop mot nhom (OR). Ket qua
     gan dung duoc bao ro cho nguoi dung.
Mien la khong phan biet dau, hoa/thuong.
"""
import json, os, re, unicodedata

# Tu khoa tieng Viet -> tu khoa tieng Anh tren Internet Archive. Khoa viet co dau; ban so sanh khong dau.
VI_EN = {
    "hoạt hình": ["animation", "cartoon", "animated"],
    "hoạt họa": ["animation", "cartoon"],
    "kinh dị": ["horror", "ghost"],
    "hài": ["comedy"],
    "hài hước": ["comedy"],
    "tình cảm": ["romance", "love story"],
    "lãng mạn": ["romance"],
    "tình yêu": ["love", "romance"],
    "hành động": ["action"],
    "viễn tưởng": ["science fiction", "sci-fi"],
    "khoa học viễn tưởng": ["science fiction", "sci-fi"],
    "phiêu lưu": ["adventure"],
    "chiến tranh": ["war"],
    "hình sự": ["crime"],
    "tài liệu": ["documentary"],
    "phim câm": ["silent"],
    "cổ trang": ["historical", "costume"],
    "lịch sử": ["history", "historical"],
    "võ thuật": ["martial arts", "kung fu"],
    "thần thoại": ["mythology", "fantasy"],
    "gia đình": ["family"],
    "trẻ em": ["children", "kids"],
    "thiếu nhi": ["children", "kids"],
    "âm nhạc": ["music", "musical"],
    "thể thao": ["sports"],
    "bí ẩn": ["mystery"],
    "tâm lý": ["psychological"],
    "chính kịch": ["drama"],
    "kinh điển": ["classic"],
    "phim ngắn": ["short"],
    "phim bộ": ["series", "tv series"],
    "phim việt": ["vietnamese"],
    "việt nam": ["vietnam", "vietnamese"],
    "học đường": ["school"],
}
# Cum KHONG dich thanh tu khoa (chi la tu chung chung khi tim phim le / phim bo)
DROP_PHRASES = {"phim le"}
# Tu chung chung, bo di neu con tu khac
STOP = {"phim", "film", "films", "movie", "movies", "xem", "tim", "kiem", "cua", "va", "la", "cac", "mot", "tren"}


def norm(text):
    """Bo dau tieng Viet, chu thuong; đ -> d."""
    t = unicodedata.normalize("NFD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def _tokens(text):
    return [w for w in re.split(r"[^0-9a-z]+", norm(text)) if w]


# khoa da chuan hoa -> (danh sach tu khoa, la_cum_bi_bo)
_MAP = {}
for _k, _v in VI_EN.items():
    _MAP[norm(_k)] = (_v, False)
for _k in DROP_PHRASES:
    _MAP[norm(_k)] = ([], True)
_MAX_N = max(len(k.split()) for k in _MAP)


def _parse(text):
    """-> (nhom, co_cum_bi_bo, cac_tu). Nhom rong + cac_tu co = chi toan tu chung chung: duyet tat ca phim."""
    toks = _tokens(text)
    out, dropped, i = [], False, 0
    while i < len(toks):
        hit = False
        for n in range(min(_MAX_N, len(toks) - i), 0, -1):          # uu tien cum dai nhat
            ph = " ".join(toks[i:i + n])
            if ph in _MAP:
                terms, drop = _MAP[ph]
                if terms:
                    out.append(list(dict.fromkeys(norm(t) for t in terms)))
                dropped = dropped or drop
                i += n; hit = True
                break
        if hit:
            continue
        t = toks[i]
        if t not in STOP:
            out.append([t])
        i += 1
    return out, dropped, toks


def groups(text):
    """Cau tim -> danh sach nhom; moi nhom la danh sach tu khoa thay the nhau (OR)."""
    return _parse(text)[0]


def _term(t):
    return '"%s"' % t if " " in t or "-" in t else t


def _field_block(terms):
    body = " OR ".join(_term(t) for t in terms)
    return "(title:(%s) OR subject:(%s) OR description:(%s))" % (body, body, body)


def build_query(text, mode="and"):
    """-> chuoi truy van Internet Archive, hoac None neu cau tim trong.
    mode 'and': moi nhom phai khop (chinh xac). mode 'or': khop mot nhom bat ky (gan dung).
    Cau chi toan tu chung chung (vd 'phim', 'phim lẻ'): duyet toan bo phim cua Internet Archive."""
    gs, _, toks = _parse(text)
    if not gs:
        return "mediatype:movies" if toks else None
    joiner = " AND " if mode == "and" else " OR "
    body = joiner.join(_field_block(g) for g in gs)
    return "mediatype:movies AND (%s)" % body


def broad_differs(text):
    """Truy van gan dung co khac truy van chinh xac khong (de biet co can thu lai)."""
    return len(groups(text)) > 1


def title_match(title, text):
    """Kiem tra tieu de (phim cua ban trong M3U) co khop cau tim: moi nhom co it nhat mot tu la tu nguyen."""
    gs = groups(text)
    if not gs:                       # chi toan tu chung chung: hien tat ca muc cua ban
        return bool(_tokens(text))
    padded = " " + " ".join(_tokens(title)) + " "
    for g in gs:
        if not any((" %s " % t) in padded for t in g):
            return False
    return True


# ---------------------------------------------------------------- lich su tim kiem
HIST_MAX = 20


def hist_load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [str(x) for x in data if str(x).strip()][:HIST_MAX] if isinstance(data, list) else []
    except Exception:
        return []


def _hist_save(path, items):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    os.replace(tmp, path)


def hist_add(path, q):
    """Them cau tim len dau (khong trung, khong phan biet dau/hoa-thuong). Tra ve danh sach moi."""
    q = " ".join(str(q or "").split())
    if not q or not _tokens(q):
        return hist_load(path)
    key = " ".join(_tokens(q))
    items = [x for x in hist_load(path) if " ".join(_tokens(x)) != key]
    items.insert(0, q)
    items = items[:HIST_MAX]
    try:
        _hist_save(path, items)
    except Exception:
        pass
    return items


def hist_clear(path):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass
