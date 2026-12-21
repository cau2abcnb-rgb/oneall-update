# -*- coding: utf-8 -*-
"""Muc Phim kiem hiep: CHI lay video cua cac kenh YouTube chinh thuc trong CHANNELS (loc theo ma kenh)."""
import re
import unicodedata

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
PAGES = 2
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


def find(query, min_secs, search_page=None, channels=CHANNELS, max_secs=0, extra=()):
    """-> video cua kenh chinh thuc. It hon ENOUGH thi thu them tu khoa; phim le van it thi nhan ca video tu 40 phut.
    Nem loi cua lan goi cuoi neu khong goi duoc lan nao."""
    search_page = search_page or ytplay.search_page
    allowed = {cid for _, cid in channels}
    floor = min(min_secs, 40 * 60)
    top = max_secs or 10 ** 9
    out, short, seen, err, ok = [], [], set(), None, False
    for n, q in enumerate((query,) + (tuple(extra) or EXTRA.get(query, ()))):
        if len(out) >= ENOUGH:
            break
        for name, _ in channels:
            token = None
            for _i in range(PAGES if n == 0 else 1):
                try:
                    items, token = search_page("%s %s%s" % (name, q, "" if (name, _) in VN_CHANNELS else " thuyết minh"), token)
                except ytplay.PlayError as e:
                    err = e
                    break
                ok = True
                for it in items:
                    if it.get("channel_id") in allowed and floor <= it.get("secs", 0) <= top and dubbed(it["title"], it["channel_id"]) and it["vid"] not in seen:
                        seen.add(it["vid"])
                        (out if it["secs"] >= min_secs else short).append(dict(it, kh=True))
                if not token:
                    break
        if not ok and err:
            break                      # mat mang: khong thu them tu khoa
    if not ok and err:
        raise err
    return out if len(out) >= ENOUGH else out + short
