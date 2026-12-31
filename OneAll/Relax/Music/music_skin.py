# -*- coding: utf-8 -*-
"""Chu de man hinh Dang phat (One All v2.0.7): 36 chu de kieu may nghe nhac co dien, lay tu Cau2abc Music (MIT).

Moi chu de = anh nen 1024x768 (skins/NN.jpg) + vi tri cac o (anh bia, ten bai, loi, thanh tien trinh) + bang mau,
khai bao trong skins/skins.json. Module nay thuan (khong ve), co kiem thu tren may tinh.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SKIN_DIR = os.path.join(HERE, "skins")
OFF = "off"
REF_W, REF_H = 1024, 768
_ID = re.compile(r"^[a-z0-9_-]{1,24}$")
RECTS = ("art", "song", "lyrics", "progress")
COLORS = ("bg", "panel", "ink", "muted", "accent", "button_ink")


def _rect(v):
    try:
        x, y, w, h = [int(round(float(n))) for n in v]
    except (TypeError, ValueError):
        return None
    return [x, y, w, h] if w > 0 and h > 0 and x >= 0 and y >= 0 else None


def _color(v):
    try:
        c = tuple(max(0, min(255, int(n))) for n in v)
    except (TypeError, ValueError):
        return None
    return c if len(c) == 3 else None


def load(directory=SKIN_DIR):
    """Doc skins.json -> danh sach chu de hop le (bo muc hong / thieu anh / sai toa do). Khong nem loi."""
    try:
        with open(os.path.join(directory, "skins.json"), encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return []
    items = raw.get("skins") if isinstance(raw, dict) else None
    out, seen = [], set()
    for d in items if isinstance(items, list) else []:
        if not isinstance(d, dict):
            continue
        sid, fn = str(d.get("id") or ""), str(d.get("file") or "")
        if not _ID.match(sid) or sid == OFF or sid in seen or not fn or "/" in fn or "\\" in fn:
            continue
        path = os.path.join(directory, fn)
        if not os.path.isfile(path):
            continue
        rects = {k: _rect(d.get(k)) for k in RECTS}
        cols = {k: _color(d.get(k)) for k in COLORS}
        if not rects["art"] or not rects["song"] or not rects["progress"] or any(c is None for c in cols.values()):
            continue
        seen.add(sid)
        out.append({"id": sid, "name": str(d.get("name") or sid)[:30], "path": path, "light": bool(d.get("light")),
                    "rects": rects, "colors": cols})
    return out


def by_id(skins, sid):
    for s in skins:
        if s["id"] == sid:
            return s
    return None


def order(skins):
    return [OFF] + [s["id"] for s in skins]


def cycle(skins, cur, d=1):
    ids = order(skins)
    i = ids.index(cur) if cur in ids else 0
    return ids[(i + d) % len(ids)]


def valid_id(value, default=OFF):
    v = str(value or "")
    return v if v == OFF or _ID.match(v) else default


def scale_rect(r, W, H):
    """Doi toa do tu 1024x768 sang man hinh that (giu nguyen khi dung 1024x768); luon nam trong man hinh."""
    if r is None:
        return None
    sx, sy = W / float(REF_W), H / float(REF_H)
    x, y, w, h = int(r[0] * sx), int(r[1] * sy), max(1, int(r[2] * sx)), max(1, int(r[3] * sy))
    x, y = min(max(0, x), W - 1), min(max(0, y), H - 1)
    return [x, y, min(w, W - x), min(h, H - y)]


def layout(skin, W, H):
    """Cac o da doi sang man hinh that + toa do hang nut dieu khien (duoi thanh tien trinh)."""
    r = {k: scale_rect(skin["rects"].get(k), W, H) for k in RECTS}
    p = r["progress"]
    if not r["lyrics"]:                                  # chu de khong co o loi: dat ngay duoi o ten bai
        s = r["song"]
        r["lyrics"] = [s[0], min(H - 60, s[1] + s[3] + 8), s[2], 0]
    ctl_y = min(H - 74, p[1] + p[3] + 44)
    return {"rects": r, "ctl_y": ctl_y, "hint_y": H - 28}


def lyric_lines(synced, idx, rows):
    """Cac dong loi hien trong o co `rows` hang: [(chuoi, la_dong_dang_hat)]. rows 1 = chi dong dang hat."""
    if not synced or idx < 0 or rows < 1:
        return []
    cur = synced[idx][1]
    if rows == 1:
        return [(cur, True)]
    out = []
    if rows >= 3 and idx - 1 >= 0:
        out.append((synced[idx - 1][1], False))
    out.append((cur, True))
    for k in range(1, rows):
        if len(out) >= rows:
            break
        if idx + k < len(synced):
            out.append((synced[idx + k][1], False))
    return out[:rows]
