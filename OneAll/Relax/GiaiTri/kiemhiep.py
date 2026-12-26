# -*- coding: utf-8 -*-
"""Muc Phim kiem hiep: CHI lay video cua cac kenh YouTube chinh thuc trong CHANNELS (loc theo ma kenh)."""
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed

import ytplay

CHANNELS = (("YOUKU Vietnam", "UCGL4rIvKrANb0_t0G-2hY0A"),
            ("WeTV Vietnam", "UCH-_NjZ3ojREOwBZt-3pYLA"))
VN_CHANNELS = (("Thế Giới Phim VTV", "UCDzUWCeW8Rr14sZaECxnvrA"),
               ("VTV Go", "UCfxbE4_BAlry2GFoNLDXPRA"),
               ("THVL Phim", "UCrS7tv883mVqv07HKgVuwAA"))
DONGHUA_CHANNELS = (("Tencent Video Animation", "UCdpiId0eJGnnIvfhpbJIM1w"),
                    ("YOUKU Animation", "UCcYw1UUwxjIMYfvmdQrcyUA"))
# (ten muc, tu khoa chinh, tu khoa du phong)
DONGHUA = (("Tiên hiệp", "hoạt hình tiên hiệp", ("hoạt hình 3D kiếm tiên",)),
           ("Tu tiên", "hoạt hình tu tiên", ("hoạt hình 3D tu chân",)),
           ("Xuyên không", "hoạt hình xuyên không", ("hoạt hình 3D dị giới",)),
           ("Trọng sinh", "hoạt hình trọng sinh", ("hoạt hình 3D chuyển sinh",)),
           ("Huyền huyễn", "hoạt hình huyền huyễn", ("hoạt hình 3D đấu khí",)))
PAGES = 1                  # lan dau chi 1 trang moi kenh cho nhanh; phan con lai tai khi cuon (more)
MIN_EPISODE = 20 * 60      # bo trailer, clip cat
MIN_MOVIE = 60 * 60


def dubbed(title, cid):
    """Chi nhan phim thuyet minh / long tieng; kenh Viet Nam la tieng goc Viet nen nhan, tru ban vietsub."""
    t = unicodedata.normalize("NFC", title).lower()
    if "thuyết minh" in t or "lồng tiếng" in t:
        return True
    if "vietsub" in t or "phụ đề" in t:
        return False
    return cid in {c for _, c in VN_CHANNELS}


def episode(title):
    m = re.search(r"(?:t\u1eadp|\bep(?:isode)?)\s*\.?\s*(\d{1,3})", title.lower())
    return int(m.group(1)) if m else 0


ENOUGH = 8
ALL = CHANNELS + VN_CHANNELS + DONGHUA_CHANNELS
GENRES_LE = (("Kiếm hiệp", "phim lẻ kiếm hiệp"), ("Hành động", "phim lẻ hành động"), ("Hài", "phim hài"),
             ("Tình cảm", "phim lẻ tình cảm"), ("Kinh dị", "phim lẻ kinh dị"), ("Hoạt hình", "phim hoạt hình"),
             ("Võ thuật", "phim võ thuật"), ("Cổ trang", "phim lẻ cổ trang"), ("Hình sự", "phim hình sự"),
             ("Chiến tranh", "phim chiến tranh"), ("Viễn tưởng", "phim viễn tưởng"))
# Cac tab cua muc Phim trong Giai tri: (ma, ten tab, toi thieu giay, toi da giay (0=khong), xep theo tap, kenh,
#                                       [(ten the loai, tu khoa, tu khoa du phong)])
TABS = (
    ("all", "Tất cả", 180, 0, False, ALL, [("Tất cả", "", ())]),
    ("bo", "Phim bộ", MIN_EPISODE, 0, True, CHANNELS,
     [("Kiếm hiệp, cổ trang", "kiếm hiệp cổ trang tập 1", ()), ("Tiên hiệp", "tiên hiệp tập 1", ())]),
    ("le", "Phim lẻ", MIN_MOVIE, 0, False, ALL, [(n, q, ()) for n, q in GENRES_LE]),
    ("dh", "Hoạt hình 3D", 8 * 60, 0, True, CHANNELS + DONGHUA_CHANNELS, [(n, q, x) for n, q, x in DONGHUA]),
    ("ng", "Phim ngắn", 180, 40 * 60, False, ALL, [("Phim ngắn", "phim ngắn", ())]),
    ("vn", "Việt Nam", MIN_EPISODE, 0, True, VN_CHANNELS, [("Phim truyền hình", "phim tập 1", ())]),
)
SEARCH_MIN = 180
# Tu khoa du phong khi mot muc ra it ket qua (van chi trong cac kenh chinh thuc)
EXTRA = {
    "kiếm hiệp cổ trang tập 1": ("phim cổ trang tập 1", "tiên hiệp tập 1", "võ hiệp thuyết minh"),
    "phim lẻ kiếm hiệp": ("phim võ thuật", "phim cổ trang trọn bộ", "phim tiên hiệp full"),
    "phim tập 1": ("phim truyền hình tập 1", "phim Việt Nam full"),
    "phim lẻ hành động": ("phim võ thuật", "phim hình sự"),
    "phim hài": ("hài kịch", "phim hài hước full"),
    "phim lẻ tình cảm": ("phim ngôn tình full", "phim tâm lý"),
    "phim lẻ kinh dị": ("phim ma", "phim kỳ bí"),
    "phim hoạt hình": ("hoạt hình trọn bộ", "hoạt hình full"),
}


def find(query, min_secs, search_page=None, channels=CHANNELS, max_secs=0, extra=(), verified=False, on_part=None):
    """-> video cua kenh chinh thuc (cac kenh duoc hoi song song). It hon ENOUGH thi thu them tu khoa;
    phim le van it thi nhan ca video tu 40 phut. Nem loi neu khong goi duoc lan nao (mat mang)."""
    search_page = search_page or ytplay.search_page
    allowed = {cid for _, cid in channels}
    vn = {cid for _, cid in VN_CHANNELS}
    floor = min(min_secs, 40 * 60)
    top = max_secs or 10 ** 9
    out, short, seen, err, ok = [], [], set(), None, False

    def one(name, cid, q, pages):
        got, token = [], None
        for _ in range(pages):
            try:
                items, token = search_page("%s %s%s" % (name, q, "" if cid in vn else " thuyết minh"), token)
            except ytplay.PlayError as e:
                return got, (True if getattr(e, "detail", "") == "empty" else False), e
            got += items
            if not token:
                break
        return got, True, None

    with ThreadPoolExecutor(max_workers=7) as pool:
        for n, q in enumerate((query,) + (tuple(extra) or EXTRA.get(query, ()))):
            if n and out:              # da co phim: tu khoa du phong de danh cho luc cuon
                break
            jobs = [pool.submit(one, name, cid, q, PAGES if n == 0 else 1) for name, cid in channels]
            if on_part:                            # kenh nao tra loi truoc thi hien truoc
                early = list(out)
                for f in as_completed(jobs):
                    early += [dict(it, kh=True) for it in f.result()[0]
                              if it.get("channel_id") in allowed and min_secs <= it.get("secs", 0) <= top
                              and dubbed(it["title"], it["channel_id"]) and it["vid"] not in {x["vid"] for x in early}]
                    if early:
                        on_part(list(early))
            for job in jobs:                       # giu thu tu kenh de ket qua on dinh
                got, good, e = job.result()
                ok = ok or good
                err = e if (e is not None and not good) else err
                for it in got:
                    if it.get("channel_id") in allowed and floor <= it.get("secs", 0) <= top and dubbed(it["title"], it["channel_id"]) and it["vid"] not in seen:
                        seen.add(it["vid"])
                        (out if it["secs"] >= min_secs else short).append(dict(it, kh=True))
            if on_part and out:
                on_part(list(out))
            if not ok and err:
                break                              # mat mang: khong thu them tu khoa
    if verified and len(out) + len(short) < ENOUGH:
        # Khong co tren cac kenh da chon: tim tren YouTube nhung CHI nhan kenh da xac minh (dau tich) va co thuyet minh/long tieng
        for q in (query + " thuyết minh", query + " lồng tiếng"):
            try:
                items, _t = search_page(q, None)
            except ytplay.PlayError as e:
                err = None if getattr(e, "detail", "") == "empty" else (err or e)
                ok = ok or getattr(e, "detail", "") == "empty"
                continue
            ok = True
            for it in items:
                t = unicodedata.normalize("NFC", it["title"]).lower()
                if (it.get("verified") and it["vid"] not in seen and it.get("secs", 0) >= floor
                        and ("thuyết minh" in t or "lồng tiếng" in t)):
                    seen.add(it["vid"])
                    (out if it["secs"] >= min_secs else short).append(dict(it, kh=True))
    if not ok and err:
        raise err
    return out if len(out) >= ENOUGH else out + short


MIN_SERIES = 3          # danh sach phat it hon 3 video khong phai mot bo phim


def find_series(query, channels=CHANNELS, search_pl=None, extra=(), on_part=None):
    """Cac BO PHIM (danh sach phat chinh thuc cua kenh) khop tu khoa, chi thuyet minh/long tieng.
    -> [{plid, title, count, length='N tap', thumb, channel, channel_id, kh, series}]. [] neu khong co."""
    search_pl = search_pl or ytplay.search_playlists
    allowed = {cid for _, cid in channels}
    vn = {cid for _, cid in VN_CHANNELS}
    out, seen, err, ok = [], set(), None, False

    def one(name, cid, q):
        try:
            return search_pl("%s %s%s" % (name, q, "" if cid in vn else " thuyết minh")), None
        except ytplay.PlayError as e:
            return [], e

    with ThreadPoolExecutor(max_workers=7) as pool:
        for n, q in enumerate((query,) + (tuple(extra) or EXTRA.get(query, ()))):
            if n and out:              # da co phim: tu khoa du phong de danh cho luc cuon
                break
            jobs = [pool.submit(one, name, cid, q) for name, cid in channels]
            if on_part:
                early = list(out)
                for f in as_completed(jobs):
                    early += [dict(p, kh=True, series=True, length="%d tập" % p["count"], sub=p["channel"]) for p in f.result()[0]
                              if p["channel_id"] in allowed and p["count"] >= MIN_SERIES
                              and p["plid"] not in {x["plid"] for x in early} and dubbed(p["title"], p["channel_id"])]
                    if early:
                        on_part(list(early))
            for job in jobs:
                got, e = job.result()
                if e is None:
                    ok = True
                else:
                    err = e
                for p in got:
                    if (p["channel_id"] in allowed and p["count"] >= MIN_SERIES and p["plid"] not in seen
                            and dubbed(p["title"], p["channel_id"])):
                        seen.add(p["plid"])
                        out.append(dict(p, kh=True, series=True, length="%d tập" % p["count"], sub=p["channel"]))
            if on_part and out:
                on_part(list(out))
            if not ok and err:
                break
    if not ok and err:
        raise err
    return out


def episodes(plid, playlist_videos=None):
    """Cac tap cua mot bo phim, DUNG THU TU danh sach phat; bo video duoi 3 phut (trailer/clip)."""
    pv = playlist_videos or ytplay.playlist_videos
    eps = [dict(v, kh=True) for v in pv(plid) if v["secs"] >= 180]
    if not eps:
        raise ytplay.PlayError("Danh sách phim trống hoặc đã bị xóa.", "empty")
    for i, e in enumerate(eps, 1):
        e["ep"] = i
    return eps


def start_jobs(query, channels, videos=True, playlists=False, extra=()):
    """Hang doi trang can tai: (la_danh_sach_phat, ten kenh, ma kenh, tu khoa, token)."""
    qs = (query,) + (tuple(extra) or EXTRA.get(query, ()))
    kinds = ([True] if playlists else []) + ([False] if videos else [])
    return [(pl, name, cid, q, None) for q in qs for pl in kinds for name, cid in channels]


def more(jobs, seen, min_secs, max_secs=0, batch=7, video_page=None, playlist_page=None, uploads_page=None, on_part=None):
    """Tai mot dot trang tiep theo -> (muc moi, hang doi con lai). Trang loi duoc giu lai de thu sau;
    nem loi neu ca dot deu loi. `seen` (ma phim da co) duoc cap nhat."""
    video_page = video_page or ytplay.search_page
    playlist_page = playlist_page or ytplay.search_playlist_page
    uploads_page = uploads_page or ytplay.playlist_page
    vn = {cid for _, cid in VN_CHANNELS}
    floor, top = min(min_secs, 40 * 60), max_secs or 10 ** 9
    now, rest = jobs[:batch], jobs[batch:]

    def one(job):
        pl, name, cid, q, token = job
        text = "%s %s%s" % (name, q, "" if cid in vn else " thuyết minh")
        try:
            if pl == "up":                     # toan bo video kenh da tai len
                got, nxt = uploads_page("UU" + cid[2:], token)
                got = [dict(it, channel_id=cid, channel=name, sub=name) for it in got]
            else:
                got, nxt = (playlist_page if pl else video_page)(text, token)
        except ytplay.PlayError as e:
            return job, [], None, (None if e.detail == "empty" else e)
        return job, got, nxt, None

    out, again, failed = [], [], []
    with ThreadPoolExecutor(max_workers=batch) as pool:
        for f in as_completed([pool.submit(one, j) for j in now]):     # kenh nao xong truoc xu ly truoc
            job, got, nxt, err = f.result()
            pl, name, cid, q, token = job
            if err is not None:
                failed.append(err)
                again.append(job)
                continue
            if pl == "up" and token is None and not got and not nxt:     # khong doc duoc danh sach kenh: lui ve tim kiem
                again += search_jobs(name, cid)
                continue
            if nxt and nxt != token:
                again.append((pl, name, cid, q, nxt))
            for it in got:
                key = it.get("plid") or it.get("vid")
                if key in seen or it.get("channel_id") != cid or not dubbed(it["title"], cid):
                    continue
                if pl is True:
                    if it["count"] < MIN_SERIES:
                        continue
                    it = dict(it, series=True, length="%d tập" % it["count"], sub=it["channel"])
                elif not floor <= it.get("secs", 0) <= top:
                    continue
                seen.add(key)
                out.append(dict(it, kh=True))
            if on_part and out:
                on_part(list(out))
    if now and len(failed) == len(now):
        raise failed[0]
    return out, rest + again


def all_jobs(channels=ALL):
    """Muc 'Tat ca': duyet toan bo video cua tung kenh, moi nhat truoc."""
    return [("up", name, cid, "", None) for name, cid in channels]


def search_jobs(name, cid):
    qs = []
    for tab in TABS:
        for _, q, _x in tab[6]:
            if q and any(c == cid for _, c in tab[5]) and q not in qs:
                qs.append(q)
    return [(False, name, cid, q, None) for q in qs]


def find_all(on_part=None, rounds=4):
    """Dot dau cua muc 'Tat ca'."""
    jobs, out, seen = all_jobs(), [], set()
    for _ in range(rounds):
        got, jobs = more(jobs, seen, SEARCH_MIN, on_part=(lambda g: on_part(out + g)) if on_part else None)
        out += got
        if out or not jobs:
            break
    if not out:
        raise ytplay.PlayError("Không có trên các kênh chính thức.", "empty")
    return out
