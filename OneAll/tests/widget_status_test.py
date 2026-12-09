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
    check("ghi: tra ve True", W.write(tmp, "TikTok", "Đang xem: video #12 / 30", "Nguồn: Dành cho bạn") is True)
    lines = W.read(tmp)
    check("doc lai dung 3 dong", lines == ["TikTok", "Đang xem: video #12 / 30", "Nguồn: Dành cho bạn"], lines)
    W.write(tmp, "A\nB\r", "x" * 200, "")
    lines = W.read(tmp)
    check("xuong dong bi thay bang khoang trang", "\n" not in lines[0] and "\r" not in lines[0] and lines[0] == "A B", lines[0])
    check("chi tiet bi cat toi da 80 ky tu", len(lines[1]) <= 80, len(lines[1]))
    check("file ghi nguyen tu: khong con .tmp", not os.path.exists(os.path.join(tmp, "widget.txt.tmp")))
check("thu muc khong ton tai: khong nem loi, tra ve False", W.write("/khong/co/thu_muc", "a") is False)
check("doc thu muc khong co file: tra ve danh sach rong", W.read("/khong/co/thu_muc") == [])
print("\n--- widget_status_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
