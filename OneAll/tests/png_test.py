#!/usr/bin/env python3
"""Kiểm thử bộ giải PNG (src/pngdec.cpp) bằng PNG sinh ngẫu nhiên: mọi kiểu màu x độ sâu bit x
xen kẽ (Adam7) x mọi bộ lọc dòng, kèm tRNS. Bộ mã hóa trong file này độc lập với bộ giải."""
import os, random, struct, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def chunk(t, d):
    c = struct.pack(">I", len(d)) + t + d
    return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

CH = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
OK = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
ADAM = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]

def scale8(v, depth):
    return v >> 8 if depth == 16 else (v if depth == 8 else v * 255 // ((1 << depth) - 1))

def pack_row(samples, depth):
    if depth == 8: return bytes(samples)
    if depth == 16: return b"".join(struct.pack(">H", s) for s in samples)
    out, acc, n = bytearray(), 0, 0
    per = 8 // depth
    for s in samples:
        acc = (acc << depth) | s; n += 1
        if n == per: out.append(acc); acc = n = 0
    if n: out.append(acc << (depth * (per - n)))
    return bytes(out)

def apply_filter(ft, row, prev, bpp):
    out = bytearray()
    for i, x in enumerate(row):
        a = row[i - bpp] if i >= bpp else 0
        b = prev[i]
        c = prev[i - bpp] if i >= bpp else 0
        if ft == 0: p = 0
        elif ft == 1: p = a
        elif ft == 2: p = b
        elif ft == 3: p = (a + b) // 2
        else:
            pp = a + b - c; pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
            p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
        out.append((x - p) & 255)
    return bytes(out)

def make(rng, w, h, ctype, depth, interlace, trns):
    ch = CH[ctype]; mx = (1 << depth) - 1
    px = [[[rng.randint(0, mx) for _ in range(ch)] for _ in range(w)] for _ in range(h)]
    plte = None; alpha = None; key = None
    if ctype == 3:
        n = rng.randint(1, 1 << depth)
        plte = [tuple(rng.randint(0, 255) for _ in range(3)) for _ in range(n)]
        for row in px:
            for p in row: p[0] = rng.randint(0, n - 1)
        if trns: alpha = [rng.randint(0, 255) for _ in range(rng.randint(1, n))]
    if trns and ctype in (0, 2):
        key = tuple(px[0][0]) if rng.random() < .9 else tuple(rng.randint(0, mx) for _ in range(ch))
    exp = bytearray()
    for row in px:
        for p in row:
            if ctype == 0: g = scale8(p[0], depth); r = (g, g, g, 255 if key is None or p[0] != key[0] else 0)
            elif ctype == 2: r = (*[scale8(v, depth) for v in p], 255 if key is None or tuple(p) != key else 0)
            elif ctype == 3:
                a = alpha[p[0]] if alpha and p[0] < len(alpha) else 255
                r = (*plte[p[0]], a)
            elif ctype == 4: g = scale8(p[0], depth); r = (g, g, g, scale8(p[1], depth))
            else: r = tuple(scale8(v, depth) for v in p)
            exp += bytes(r)
    bpp = max(1, ch * depth // 8)
    raw = bytearray()
    passes = ADAM if interlace else [(0, 0, 1, 1)]
    for xs, ys, dx, dy in passes:
        pw = (w - xs + dx - 1) // dx; ph = (h - ys + dy - 1) // dy
        if pw <= 0 or ph <= 0: continue
        prev = bytes((pw * ch * depth + 7) // 8)
        for y in range(ph):
            samples = [v for x in range(pw) for v in px[ys + y * dy][xs + x * dx]]
            row = pack_row(samples, depth)
            ft = rng.randint(0, 4)
            raw += bytes([ft]) + apply_filter(ft, row, prev, bpp)
            prev = row
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, interlace))
    if plte: png += chunk(b"PLTE", b"".join(bytes(c) for c in plte))
    if alpha: png += chunk(b"tRNS", bytes(alpha))
    if key is not None: png += chunk(b"tRNS", b"".join(struct.pack(">H", k) for k in key))
    comp = zlib.compress(bytes(raw), rng.choice([0, 1, 6, 9]))
    half = max(1, len(comp) // 2)  # chia IDAT làm 2 chunk để thử ghép
    png += chunk(b"IDAT", comp[:half]) + chunk(b"IDAT", comp[half:]) + chunk(b"IEND", b"")
    return png, bytes(exp)

def run(cli, path, box=None):
    cmd = [cli, path] + ([str(box)] if box else [])
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode, r.stdout, r.stderr

def main():
    tmp = tempfile.mkdtemp(prefix="pngtest")
    cli = os.path.join(tmp, "png_cli")
    subprocess.check_call(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-fsanitize=address,undefined", "-o", cli,
                           os.path.join(HERE, "png_cli.cpp"), os.path.join(ROOT, "src", "pngdec.cpp")])
    rng = random.Random(1234)
    n = bad = 0
    for ctype, depths in OK.items():
        for depth in depths:
            for inter in (0, 1):
                for trns in (False, True):
                    for (w, h) in ((1, 1), (7, 5), (16, 13), (33, 9)):
                        png, exp = make(rng, w, h, ctype, depth, inter, trns)
                        p = os.path.join(tmp, "t.png"); open(p, "wb").write(png)
                        rc, out, err = run(cli, p)
                        n += 1
                        nl = out.find(b"\n")
                        ok = rc == 0 and out[:nl].decode() == f"{w} {h}" and out[nl + 1:] == exp
                        if not ok:
                            bad += 1; print(f"FAIL ctype={ctype} depth={depth} inter={inter} trns={trns} {w}x{h} rc={rc} {err[:200]}")
    # file hỏng/cắt cụt không được làm sập (ASan/UBSan) và phải báo lỗi
    png, _ = make(rng, 20, 20, 6, 8, 0, False)
    for cut in (0, 8, 20, 33, len(png) // 2, len(png) - 20):
        p = os.path.join(tmp, "c.png"); open(p, "wb").write(png[:cut])
        rc, _, err = run(cli, p); n += 1
        if rc == 0 and cut < len(png) - 20: bad += 1; print("FAIL truncated", cut, "được chấp nhận")
        if b"AddressSanitizer" in err or b"runtime error" in err: bad += 1; print("FAIL sanitizer", cut, err[:200])
    for i in range(200):  # lật byte ngẫu nhiên
        b = bytearray(png); 
        for _ in range(3): b[rng.randrange(len(b))] ^= 1 << rng.randrange(8)
        p = os.path.join(tmp, "f.png"); open(p, "wb").write(bytes(b))
        rc, _, err = run(cli, p); n += 1
        if b"AddressSanitizer" in err or b"runtime error" in err: bad += 1; print("FAIL sanitizer fuzz", err[:200])
    # thu nhỏ: giữ tỉ lệ, không phóng to
    png, _ = make(rng, 64, 48, 6, 8, 0, False)
    p = os.path.join(tmp, "s.png"); open(p, "wb").write(png)
    rc, out, _ = run(cli, p, 16); n += 1
    if rc != 0 or out.split(b"\n")[0] != b"16 12": bad += 1; print("FAIL fitBox", out[:20])
    rc, out, _ = run(cli, p, 200); n += 1
    if rc != 0 or out.split(b"\n")[0] != b"64 48": bad += 1; print("FAIL fitBox no-upscale", out[:20])
    print(f"png_test: {n - bad}/{n} đạt")
    sys.exit(1 if bad else 0)

main()
