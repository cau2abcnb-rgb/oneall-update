#!/usr/bin/env python3
"""Sinh bộ icon mẫu của One All (icons/default/*.png), 256x256, nền trong suốt.

Chạy (cần Pillow):   python3 tools/make_default_icons.py
Icon mẫu chỉ là điểm xuất phát: muốn đổi, chép file sang icons/ rồi sửa/thay (xem icons/README.txt).
Vẽ ở 4 lần độ phân giải rồi thu nhỏ để mép mịn.
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "icons", "default")
S = 1024  # kích thước vẽ; thu về 256 ở cuối
WHITE = (255, 255, 255, 255)


def gradient_tile(c1, c2):
    """Ô bo góc kiểu iOS với nền chuyển màu dọc."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)
        gd.line([(0, y), (S, y)], fill=col)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.2237), fill=255)
    img.paste(grad, (0, 0), mask)
    return img


def finish(img, name):
    img = img.resize((256, 256), Image.LANCZOS)
    img.save(os.path.join(OUT, name), optimize=True)
    print("ok", name)


def game():
    im = gradient_tile((255, 107, 107), (226, 52, 84))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([190, 330, 834, 720], radius=190, fill=WHITE)            # thân tay cầm
    d.ellipse([390, 420, 560, 590], fill=(226, 52, 84, 255))                     # chữ thập trái
    d.rectangle([430, 365, 520, 645], fill=(226, 52, 84, 255))
    d.rectangle([355, 455, 595, 545], fill=(226, 52, 84, 255))
    d.ellipse([650, 400, 730, 480], fill=(226, 52, 84, 255))                     # nút phải
    d.ellipse([740, 480, 820, 560], fill=(226, 52, 84, 255))
    finish(im, "game.png")


def tool():
    im = gradient_tile((79, 140, 255), (37, 99, 235))
    d = ImageDraw.Draw(im)
    d.line([(330, 700), (600, 430)], fill=WHITE, width=120)                     # cán
    d.ellipse([520, 200, 840, 520], fill=WHITE)                                  # đầu cờ lê
    d.polygon([(640, 230), (790, 300), (690, 430), (600, 410)], fill=(0, 0, 0, 0))  # khe mở
    d.line([(330, 700), (600, 430)], fill=WHITE, width=120)
    d.ellipse([280, 650, 380, 750], fill=WHITE)
    finish(im, "tool.png")


def fix():
    im = gradient_tile((255, 176, 32), (249, 115, 22))
    d = ImageDraw.Draw(im)
    d.polygon([(590, 170), (300, 580), (500, 580), (420, 860), (740, 430), (540, 430), (640, 170)], fill=WHITE)
    finish(im, "fix.png")


def other():
    im = gradient_tile((167, 139, 250), (124, 58, 237))
    d = ImageDraw.Draw(im)
    top = [(512, 200), (800, 350), (512, 500), (224, 350)]
    left = [(224, 350), (512, 500), (512, 830), (224, 680)]
    right = [(512, 500), (800, 350), (800, 680), (512, 830)]
    d.polygon(top, fill=(255, 255, 255, 255))
    d.polygon(left, fill=(230, 220, 255, 255))
    d.polygon(right, fill=(200, 180, 245, 255))
    finish(im, "other.png")


def music():
    im = gradient_tile((244, 114, 182), (219, 39, 119))
    d = ImageDraw.Draw(im)
    d.ellipse([300, 640, 480, 820], fill=WHITE)
    d.ellipse([560, 540, 740, 720], fill=WHITE)
    d.rectangle([450, 300, 500, 700], fill=WHITE)
    d.rectangle([710, 220, 760, 620], fill=WHITE)
    d.polygon([(450, 300), (760, 220), (760, 300), (450, 380)], fill=WHITE)
    finish(im, "music.png")


def video():
    im = gradient_tile((52, 211, 153), (5, 150, 105))
    d = ImageDraw.Draw(im)
    d.polygon([(390, 280), (390, 744), (760, 512)], fill=WHITE)
    finish(im, "video.png")


def web():
    im = gradient_tile((56, 189, 248), (2, 132, 199))
    d = ImageDraw.Draw(im)
    d.ellipse([212, 212, 812, 812], outline=WHITE, width=56)
    d.ellipse([400, 212, 624, 812], outline=WHITE, width=44)
    d.line([(212, 512), (812, 512)], fill=WHITE, width=44)
    d.line([(260, 352), (764, 352)], fill=WHITE, width=34)
    d.line([(260, 672), (764, 672)], fill=WHITE, width=34)
    finish(im, "web.png")


def terminal():
    im = gradient_tile((75, 85, 99), (17, 24, 39))
    d = ImageDraw.Draw(im)
    d.line([(280, 360), (460, 512), (280, 664)], fill=(74, 222, 128, 255), width=76, joint="curve")
    d.rounded_rectangle([520, 650, 780, 728], radius=20, fill=(74, 222, 128, 255))
    finish(im, "terminal.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (game, tool, fix, other, music, video, web, terminal):
        fn()
