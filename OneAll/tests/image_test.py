#!/usr/bin/env python3
"""Kiểm thử ảnh nền và kiểu icon (v1.3.0): bộ giải JPEG baseline (src/jpegdec.cpp), phủ kín khung
(src/imagefile.cpp), dựng kiểu icon (src/iconstyle.cpp). Ảnh thử sinh bằng Pillow; đối chiếu với PIL.

Dùng (từ thư mục OneAll/):  python3 tests/image_test.py      (cần Pillow, numpy, g++)
Đặt ASAN=1 để build có AddressSanitizer + UBSan.
"""
import os, subprocess, sys, tempfile, math
try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError as e:
    print(f"SKIP: thiếu thư viện ({e}); cài: pip install pillow numpy"); sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PASS = FAIL = 0

def check(name, ok, detail=""):
    global PASS, FAIL
    if ok: PASS += 1
    else: FAIL += 1
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))

def build(tmp):
    exe = os.path.join(tmp, "image_cli")
    flags = ["-std=c++17", "-O1", "-Wall", "-Wextra", "-I" + os.path.join(ROOT, "src")]
    if os.environ.get("ASAN") == "1":
        flags += ["-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined"]
    srcs = [os.path.join(HERE, "image_cli.cpp")] + [os.path.join(ROOT, "src", f) for f in
            ("jpegdec.cpp", "imagefile.cpp", "iconstyle.cpp", "pngdec.cpp")]
    r = subprocess.run(["g++"] + flags + ["-o", exe] + srcs, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr); sys.exit(1)
    return exe

def run(exe, *args):
    return subprocess.run([exe, *args], capture_output=True)

def parse(out):
    nl = out.index(b"\n"); w, h = map(int, out[:nl].split())
    return np.frombuffer(out[nl + 1:], np.uint8).reshape(h, w, 4)

def pil_cover(path, W, H):
    """Đối chiếu: phủ kín + cắt giữa bằng lọc hộp của PIL (cùng công thức với C++)."""
    src = Image.open(path).convert("RGB")
    sw, sh = src.size
    s = max(W / sw, H / sh)
    offX = (sw * s - W) / 2.0; offY = (sh * s - H) / 2.0
    return np.asarray(src.resize((W, H), Image.BOX, box=(offX / s, offY / s, (offX + W) / s, (offY + H) / s))).astype(int)

def make_samples(d):
    im = Image.new("RGB", (317, 211))
    px = im.load()
    for y in range(211):
        for x in range(317):
            px[x, y] = (int(255 * x / 316), int(255 * y / 210), int(128 + 127 * math.sin(x / 9.0) * math.cos(y / 7.0)))
    dr = ImageDraw.Draw(im); dr.ellipse((60, 40, 200, 170), fill=(230, 40, 40)); dr.rectangle((10, 10, 60, 40), fill=(20, 220, 60))
    files = {}
    files["c444"] = os.path.join(d, "c444.jpg"); im.save(files["c444"], quality=95, subsampling=0)
    files["c420"] = os.path.join(d, "c420.jpg"); im.save(files["c420"], quality=90, subsampling=2)
    files["c422"] = os.path.join(d, "c422.jpg"); im.save(files["c422"], quality=85, subsampling=1)
    files["rst"] = os.path.join(d, "rst.jpg"); im.save(files["rst"], quality=90, subsampling=2, restart_marker_blocks=3)
    files["gray"] = os.path.join(d, "gray.jpg"); im.convert("L").save(files["gray"], quality=90)
    files["prog"] = os.path.join(d, "prog.jpg"); im.save(files["prog"], quality=90, progressive=True)
    big = Image.effect_mandelbrot((1600, 1200), (-2, -1.2, 1, 1.2), 200).convert("RGB")
    files["big"] = os.path.join(d, "big.jpg"); big.save(files["big"], quality=88, subsampling=2)
    files["bigpng"] = os.path.join(d, "big.png"); big.save(files["bigpng"])
    return files

def main():
    with tempfile.TemporaryDirectory() as d:
        exe = build(d)
        F = make_samples(d)

        # --- Giải mã JPEG ở đúng kích thước gốc (1:1) ---
        ref = np.asarray(Image.open(F["c444"]).convert("RGB")).astype(int); H, W = ref.shape[:2]
        a = parse(run(exe, "jpeg", F["c444"], str(W), str(H)).stdout)[..., :3].astype(int)
        d1 = np.abs(a - ref)
        check("JPEG 4:4:4 1:1 khớp PIL", d1.mean() < 0.5 and d1.max() <= 6, f"MAE={d1.mean():.3f} max={d1.max()}")

        ref = np.asarray(Image.open(F["c420"]).convert("RGB")).astype(int); H, W = ref.shape[:2]
        a = parse(run(exe, "jpeg", F["c420"], str(W), str(H)).stdout)[..., :3].astype(int)
        d2 = np.abs(a - ref)
        check("JPEG 4:2:0 1:1 gần PIL (sai số nội suy chroma)", d2.mean() < 2.6 and np.percentile(d2, 99) <= 20,
              f"MAE={d2.mean():.2f} p99={np.percentile(d2, 99):.0f}")

        ref = np.asarray(Image.open(F["gray"]).convert("L")).astype(int); H, W = ref.shape
        a = parse(run(exe, "jpeg", F["gray"], str(W), str(H)).stdout)[..., 0].astype(int)
        check("JPEG xám 1:1 khớp PIL", np.abs(a - ref).mean() < 0.5, f"MAE={np.abs(a - ref).mean():.3f}")

        # restart marker: xác nhận file THỰC SỰ có RSTn (FF D0..D7) rồi so với PIL
        raw = open(F["rst"], "rb").read()
        has_rst = any(raw[i] == 0xFF and 0xD0 <= raw[i + 1] <= 0xD7 for i in range(len(raw) - 1))
        check("ảnh thử có restart marker thật (RSTn)", has_rst)
        ref = np.asarray(Image.open(F["rst"]).convert("RGB")).astype(int); H, W = ref.shape[:2]
        a = parse(run(exe, "jpeg", F["rst"], str(W), str(H)).stdout)[..., :3].astype(int)
        check("JPEG có restart marker giải đúng", np.abs(a - ref).mean() < 2.6, f"MAE={np.abs(a - ref).mean():.2f}")

        # --- Phủ kín khung (cover) ---
        for W, H in [(1024, 768), (320, 240), (2000, 1500)]:
            a = parse(run(exe, "jpeg", F["big"], str(W), str(H)).stdout)[..., :3].astype(int)
            e = np.abs(a - pil_cover(F["big"], W, H))
            check(f"JPEG big -> cover {W}x{H} khớp PIL", e.mean() < 1.5, f"MAE={e.mean():.2f} p99={np.percentile(e, 99):.0f}")
        a = parse(run(exe, "bg", F["bigpng"], "1024", "768").stdout)[..., :3].astype(int)
        e = np.abs(a - pil_cover(F["bigpng"], 1024, 768))
        check("PNG nền -> cover 1024x768 khớp PIL", e.mean() < 1.0, f"MAE={e.mean():.2f}")
        a = parse(run(exe, "bg", F["big"], "1024", "768").stdout)
        check("loadBackgroundFile nhận JPG (chữ ký, không theo đuôi)", a.shape == (768, 1024, 4) and (a[..., 3] == 255).all())

        # --- Lỗi và độ bền ---
        r = run(exe, "jpeg", F["prog"], "1024", "768")
        check("JPEG progressive bị từ chối có thông báo", r.returncode == 1 and b"progressive" in r.stderr, r.stderr.decode(errors="ignore").strip())
        data = open(F["c420"], "rb").read()
        for frac in (0.3, 0.6, 0.9):
            p = os.path.join(d, f"cut{int(frac*100)}.jpg"); open(p, "wb").write(data[: int(len(data) * frac)])
            r = run(exe, "jpeg", p, "1024", "768")
            check(f"JPEG cắt cụt {int(frac*100)}% không làm sập chương trình", r.returncode in (0, 1), f"rc={r.returncode}")
        junk = os.path.join(d, "junk.jpg"); open(junk, "wb").write(os.urandom(4096))
        r = run(exe, "jpeg", junk, "1024", "768")
        check("dữ liệu rác không làm sập chương trình", r.returncode in (0, 1), f"rc={r.returncode}")

        # --- Kiểu icon (dựng trên CPU) ---
        icon = os.path.join(d, "icon.png")
        Image.new("RGBA", (256, 192), (0, 0, 0, 0)).save(icon)
        ic = Image.open(icon); px = ic.load()
        for y in range(192):
            for x in range(256):
                px[x, y] = (230, 60, 60, 255) if (x - 128) ** 2 + (y - 96) ** 2 < 60 ** 2 else (0, 0, 0, 0)
        ic.save(icon)
        for style, name in [(1, "iOS"), (2, "3D"), (3, "Kính"), (4, "Tròn")]:
            out = run(exe, "icon", icon, str(style), "96")
            ok = out.returncode == 0
            if not ok:
                check(f"icon kiểu {name} dựng được", False, out.stderr.decode(errors="ignore")); continue
            a = parse(out.stdout)
            check(f"icon kiểu {name} ra đúng ô 96x96", a.shape == (96, 96, 4))
            check(f"icon kiểu {name}: góc ô trong suốt", a[0, 0, 3] == 0 and a[-1, -1, 3] == 0 if name != "Kính" else a[0, 0, 3] < 40,
                  f"alpha góc={a[0,0,3]}")
            check(f"icon kiểu {name}: giữa ô có nội dung", a[48, 48, 3] > 200, f"alpha tâm={a[48,48,3]}")
        out = run(exe, "icon", icon, "0", "96")
        a = parse(out.stdout)
        check("icon kiểu Gốc giữ nguyên tỉ lệ 256x192 -> 96x72 (không dựng ô vuông)", a.shape == (72, 96, 4), str(a.shape))

    total = PASS + FAIL
    print(f"\n--- image_test: {PASS}/{total} đạt" + ("" if FAIL == 0 else f", {FAIL} lỗi"))
    return 0 if FAIL == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
