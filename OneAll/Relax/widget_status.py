# -*- coding: utf-8 -*-
"""Ghi trang thai cho widget Dashboard: <thu_muc_app>/widget.txt, 3 dong:
   dong 1: tieu de (vd. ten app)   dong 2: chi tiet (dang xem gi)   dong 3: ghi chu.
Ghi nguyen tu (tmp roi doi ten). Loi ghi khong lam app dung (chi bo qua)."""
import os

def write(app_dir, title="", detail="", note=""):
    try:
        lines = [" ".join(str(x).split())[:80] for x in (title, detail, note)]   # gop khoang trang, bo xuong dong
        path = os.path.join(app_dir, "widget.txt")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp, path)
        return True
    except OSError:
        return False

def read(app_dir):
    try:
        with open(os.path.join(app_dir, "widget.txt"), encoding="utf-8") as f:
            return [x.rstrip("\n") for x in f.readlines()[:3]]
    except OSError:
        return []
