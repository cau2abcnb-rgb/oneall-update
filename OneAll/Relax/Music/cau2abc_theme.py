# -*- coding: utf-8 -*-
"""Giao dien Cau2abc cho Nghe nhac: doi mau nen/chu/nhan theo bang mau cua Cau2abc Retro Music.

Chi ap len cac hang mau (ACC, WHITE, BG, ...) cua ui.py. Gia tri goc duoc luu lai lan dau,
chon "Mac dinh" thi khoi phuc dung nhu v2.0.5. Code ve giao dien khong doi.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES_PATH = os.path.join(HERE, "cau2abc", "themes.json")

# Hang mau ui.py dung; ap dung theo ten (xem ui.py).
KEYS = ("ACC", "ACC2", "WHITE", "GREY", "BG", "TOP", "BOT", "CARD", "CARD_SEL", "BAR")

_ORIG = {}            # id(namespace) -> (gia tri goc, SRC_COLOR["sd"] goc), chup lan dau cho moi namespace


def _rgb(h):
    h = str(h).lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _mix(a, b, t):
    return tuple(max(0, min(255, int(round(x + (y - x) * t)))) for x, y in zip(a, b))


def load_themes(path=THEMES_PATH):
    """Danh sach giao dien (dict co id, name, bg, panel, ink, muted, accent). Loi file -> danh sach rong."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    out = []
    for t in data.get("themes") or []:
        if isinstance(t, dict) and t.get("id") and t.get("name"):
            out.append(t)
    return out


def find(theme_id, themes=None):
    for t in (load_themes() if themes is None else themes):
        if t.get("id") == theme_id:
            return t
    return None


def colors_for(t):
    """Bang mau cho mot giao dien Cau2abc. Tat ca la bo 3 RGB nhu cac hang mau goc cua ui.py."""
    bg, panel = _rgb(t["bg"]), _rgb(t["panel"])
    ink, muted, acc = _rgb(t["ink"]), _rgb(t["muted"]), _rgb(t["accent"])
    return {
        "ACC": acc,
        "ACC2": _mix(acc, ink, 0.45),
        "WHITE": ink,
        "GREY": muted,
        "BG": bg,
        "TOP": _mix(bg, ink, 0.05),
        "BOT": _mix(bg, (0, 0, 0), 0.40),
        "CARD": panel,
        "CARD_SEL": _mix(panel, acc, 0.25),
        "BAR": _mix(bg, panel, 0.50),
    }


def apply(ns, theme_id, themes=None):
    """Ghi bang mau vao namespace cua ui.py (vars(ui)). theme_id rong/khong hop le -> mac dinh.
    Tra ve giao dien dang dung (dict) hoac None neu la mac dinh."""
    key = id(ns)
    if key not in _ORIG:
        _ORIG[key] = ({k: ns[k] for k in KEYS if k in ns}, (ns.get("SRC_COLOR") or {}).get("sd"))
    orig, orig_sd = _ORIG[key]
    t = find(theme_id, themes) if theme_id else None
    if t is None:
        ns.update(orig)
        src = ns.get("SRC_COLOR")
        if isinstance(src, dict) and orig_sd is not None:
            src["sd"] = orig_sd
        return None
    cols = colors_for(t)
    ns.update(cols)
    src = ns.get("SRC_COLOR")
    if isinstance(src, dict):
        src["sd"] = cols["ACC"]
    return t
