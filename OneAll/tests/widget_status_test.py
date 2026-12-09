# -*- coding: utf-8 -*-
"""Kiem thu Relax/widget_status.py (trang thai widget Dashboard cua TikTok / Giai tri)."""
import sys, os, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax"))
import widget_status as W
ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)
with tempfile.TemporaryDirectory() as tmp:
    check("ghi: tra ve True", W.write(tmp, "TikTok", "Đang xem: video #12 / 30", "Dành cho bạn", (12, 30)) is True)
    d = W.read(tmp)
    check("ghi dung vao data/widget.txt", os.path.isfile(os.path.join(tmp, "data", "widget.txt")))
    check("khoa title/sub/value/progress dung", d.get("title") == "TikTok" and d.get("sub") == "Đang xem: video #12 / 30"
          and d.get("value") == "Dành cho bạn" and d.get("progress") == "12/30", d)
    check("co ts= (thoi diem ghi)", d.get("ts", "").isdigit())
    W.write(tmp, "A\nB\r", "x" * 200)
    d = W.read(tmp)
    check("xuong dong bi gop thanh khoang trang", d.get("title") == "A B", d.get("title"))
    check("sub bi cat toi da 80 ky tu", len(d.get("sub", "")) <= 80)
    check("khong co progress khi khong truyen", "progress" not in d)
    check("file ghi nguyen tu: khong con .tmp", not os.path.exists(os.path.join(tmp, "data", "widget.txt.tmp")))
check("thu muc khong ton tai: khong nem loi, tra ve False", W.write("/khong/co/thu_muc", "a") is False)
check("doc thu muc khong co file: tra ve rong", W.read("/khong/co/thu_muc") == {})
print("\n--- widget_status_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
