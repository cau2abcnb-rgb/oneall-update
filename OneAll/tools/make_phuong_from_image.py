#!/usr/bin/env python3
# Tạo sprite con "Phượng" (chim lông cầu vồng) cho chim bay ở menu máy từ một ảnh nền trắng:
#   python3 tools/make_phuong_from_image.py <ảnh.jpg|png>      ->  ghi chimbay/fly_phuong.raw (161x128, BGRA)
# Sau đó dựng 6 biểu cảm trong app:  python3 tools/make_bird_skins.py
# Tách nền: vùng trắng nối với viền ảnh bị bỏ (phần trắng BÊN TRONG con vật như mặt, ngực được giữ); bóp mép 2px để mất viền trắng.
# Cần Pillow, numpy, scipy.
import os, struct, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, TOP, BOT = 161, 128, 2, 126          # khung sprite; con vật cao từ y=TOP đến y=BOT (giống rồng/chim để chỗ đậu & đường bay không đổi)


def cutout(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float64)
    white = a.min(axis=2) >= 244
    core = ndi.binary_erosion(white, iterations=2, border_value=1)
    lab, _ = ndi.label(core)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = ndi.binary_dilation(np.isin(lab, list(border)), iterations=3) & white
    fg = ~bg
    lab2, n = ndi.label(fg)
    fg = lab2 == (int(np.argmax(ndi.sum(fg, lab2, range(1, n + 1)))) + 1)   # giữ khối lớn nhất (bỏ chấm lẻ, chữ mờ)
    fg = ndi.binary_fill_holes(fg)
    fg = ndi.binary_erosion(fg, iterations=2)                                # bóp mép: bỏ viền trắng trộn với nền
    alpha = Image.fromarray((fg * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.9))
    rgba = Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA"); rgba.putalpha(alpha)
    return rgba


def main():
    if len(sys.argv) != 2: sys.exit(__doc__)
    im = cutout(sys.argv[1]); box = im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox(); im = im.crop(box)
    h = BOT - TOP; w = max(1, round(im.width * h / im.height))
    if w > W: w = W; h = round(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    rgb = im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.9, percent=70, threshold=2)); rgb.putalpha(im.getchannel("A")); im = rgb
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0)); canvas.alpha_composite(im, ((W - w) // 2, TOP + (BOT - TOP - h)))
    px = canvas.tobytes("raw", "BGRA")
    open(os.path.join(ROOT, "chimbay", "fly_phuong.raw"), "wb").write(struct.pack("<II", W, H) + px)
    print(f"xong: chimbay/fly_phuong.raw ({W}x{H}, con vật {w}x{h})")


if __name__ == "__main__":
    main()
