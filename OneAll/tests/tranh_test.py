#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Truyen tranh trong may doc chung voi truyen chu. Khong can mang. Dat SHOTS=thu_muc de chup man hinh."""
import io, os, sys, tempfile, zipfile
os.environ["TRUYEN_DIR"], os.environ["TRANH_DIR"] = tempfile.mkdtemp(), tempfile.mkdtemp()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Relax", "DocTruyen"))
import main, truyen, comics, ui, gfx
from PIL import Image, ImageDraw


def page(label, fmt="PNG"):
    im = Image.new("RGB", (600, 900), (60, 110, 80))
    d = ImageDraw.Draw(im)
    for y in (40, 320, 600):
        d.rectangle([40, y, 560, y + 240], outline="white", width=6)
    d.text((270, 440), label, fill="white")
    b = io.BytesIO(); im.save(b, fmt); return b.getvalue()


def cbz(path, n=2):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for i in range(n):
            z.writestr("%02d.png" % i, page(str(i)))


T, P = truyen.folder(), comics.folder()
cbz(os.path.join(P, "Truyện tranh A", "Chương 1.cbz")); cbz(os.path.join(P, "Truyện tranh A", "Chương 2.cbz"))
cbz(os.path.join(P, "Da tai", "Pepper&Carrot", "Tập 1.cbz"))          # da tai o ban truoc
cbz(os.path.join(T, "Tranh trong thư mục Truyen.cbz"))
open(os.path.join(P, "hong.cbz"), "wb").write(b"khong phai zip")
open(os.path.join(T, "Truyện chữ mẫu.txt"), "w").write("Chương 1\n" + "Đây là đoạn văn mẫu để thử trình đọc. " * 200 + "\nChương 2\nHết.")

app = main.App.__new__(main.App)
app.stack, app.state, app.k, app.playing = [], {}, 1.0, None
toasts = []
app.save_state = lambda *a: None
app.toast = lambda t, *a: toasts.append(t)
def bg(work, done=None):
    try: res = work()
    except Exception as e: res = e
    done(res)
app.bg = bg
titles = sorted(b["title"] for b in comics.library())
assert titles == sorted(["Truyện tranh A", "Pepper&Carrot", "Tranh trong thư mục Truyen", "hong"]), titles
app.stack = [app.home()]
assert not any("tranh" in r.label.lower() for r in app.stack[0].rows)
SHOTS, shots = os.environ.get("SHOTS"), []


def shot(name):
    if SHOTS:
        gfx.load_image = gfx.PilCanvas.load_image
        cv = gfx.PilCanvas(1024, 768)
        app.draw_menu(cv, app.stack[-1])
        p = os.path.join(SHOTS, "%02d_%s.png" % (len(shots) + 1, name)); cv.save_png(p); shots.append(p)


def back():
    del app.stack[1:]


def open_row(label):
    m = app.stack[-1]
    m.cur = [r.label for r in m.rows].index(label)
    app.on_pad("a", "down")


shot("trang_chu")
open_row("Cài đặt"); shot("cai_dat")
for _ in app.stack[-1].rows[:-1]:                    # moi dong cai dat bam duoc
    app.on_pad("a", "down"); app.on_pad("down", "down")
app.on_pad("a", "down"); back()                      # khoi phuc mac dinh
open_row("Thể loại"); shot("the_loai"); back()
open_row("Truyện đã tải (offline)"); shot("trong_may")
open_row("Truyện chữ mẫu"); shot("chu_muc_luc"); app.on_pad("down", "down"); app.on_pad("a", "down"); back()
open_row("Truyện đã tải (offline)")
open_row("Truyện tranh A"); shot("tranh_chuong"); app.on_pad("a", "down"); shot("tranh_doc")
m = app.stack[-1]
app.on_pad("right", "down"); app.on_pad("right", "down"); assert (m.reader["i"], m.reader["page"]) == (1, 0)
app.on_pad("x", "down"); shot("tranh_vua_trang")
app.on_pad("b", "down"); back()
app.tr_resume(); assert app.stack[-1].reader["i"] == 1
back(); open_row("Truyện đã tải (offline)"); open_row("Pepper&Carrot"); assert len(app.stack[-1].reader["pages"]) == 2
back(); open_row("Truyện đã tải (offline)"); open_row("hong"); assert app.stack[-1].reader["failed"]; shot("tranh_file_hong")
app.on_pad("right", "down"); app.on_pad("b", "down")
back()
def boom(*a): raise OSError("mat mang")
truyen.by_genre = truyen.search = boom
app.tr_genre("Tiên Hiệp"); assert app.stack[-1].empty == truyen.OFFLINE; shot("mat_mang")

if SHOTS:
    W, H, cols = 512, 384, 3
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W + (cols + 1) * 8, rows * H + (rows + 1) * 8), (90, 90, 90))
    for i, p in enumerate(shots):
        sheet.paste(Image.open(p).convert("RGB").resize((W, H)), (8 + i % cols * (W + 8), 8 + i // cols * (H + 8)))
    sheet.save(os.path.join(SHOTS, "00_tat_ca.png"))
print("PASS tranh")
