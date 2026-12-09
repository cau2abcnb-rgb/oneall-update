# -*- coding: utf-8 -*-
"""Du lieu song cho widget Dashboard (spec: app ghi <thu_muc_app>/data/widget.txt, dang key=value).
   Cac khoa: title=, sub=, value=, progress=pos/tong (thanh tien trinh), ts= (thoi diem ghi).
   Ghi nguyen tu (tmp roi doi ten). Loi ghi khong lam app dung (chi bo qua)."""
import os, time

def _clean(x, n):
    return " ".join(str(x).split())[:n]

def write(app_dir, title="", sub="", value="", progress=None):
    """progress: None hoac (pos, tong) tinh bang don vi bat ky (vd. video thu 3 tren 12)."""
    if not os.path.isdir(app_dir):          # app khong ton tai: khong tao thu muc rac
        return False
    try:
        data = os.path.join(app_dir, "data")
        os.makedirs(data, exist_ok=True)
        lines = ["title=" + _clean(title, 80), "sub=" + _clean(sub, 80), "value=" + _clean(value, 20)]
        if progress is not None:
            pos, tot = progress
            lines.append("progress=%d/%d" % (int(pos), int(tot)))
        lines.append("ts=%d" % int(time.time()))
        path = os.path.join(data, "widget.txt")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp, path)
        return True
    except OSError:
        return False

def read(app_dir):
    """-> dict khoa->gia tri (chi de kiem thu; C++ doc truc tiep)."""
    out = {}
    for p in (os.path.join(app_dir, "data", "widget.txt"), os.path.join(app_dir, "widget.txt")):
        try:
            with open(p, encoding="utf-8") as f:
                for line in f:
                    if "=" in line:
                        k, v = line.rstrip("\n").split("=", 1)
                        out[k.strip()] = v
            if out:
                return out
        except OSError:
            continue
    return out
