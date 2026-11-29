#!/usr/bin/env python3
"""Công cụ ký gói cập nhật OTA của One All (chạy trên máy tính, chỉ cần Python 3, không cần cài thêm gì).

  python3 oneall_sign.py keygen                      # tạo cặp khóa Ed25519 (làm 1 lần, GIỮ KÍN file .key)
  python3 oneall_sign.py sign OneAll_update.zip      # ký gói, tạo OneAll_update.zip.sig và in 3 dòng manifest
  python3 oneall_sign.py sign pkg.zip --url https://example.com/OneAll_update.zip   # in kèm dòng url=

Quy trình phát hành:
  1. keygen -> chép update_pubkey.hex vào OneAll/scripts/ trong thư mục cài đặt (cài tay lần đầu).
  2. Từ đó One All CHỈ nhận gói cập nhật có chữ ký đúng. Nén thư mục OneAll (có file VERSION mới hơn) thành zip.
  3. sign gói zip rồi chép zip + .sig vào gốc thẻ SD (tên oneall_update.zip và oneall_update.zip.sig),
     hoặc đưa version/url/sha256/sig lên máy chủ HTTPS cho OTA qua mạng.
Chữ ký ràng buộc cả SỐ PHIÊN BẢN lẫn sha256 của zip nên không thể dùng lại gói cũ để hạ cấp.
Ed25519 theo RFC 8032 (cài đặt tham chiếu, chậm nhưng đủ cho vài chữ ký)."""
import argparse, hashlib, os, re, sys, zipfile

p = 2**255 - 19
q = 2**252 + 27742317777372353535851937790883648493
def _inv(x): return pow(x, p - 2, p)
d = -121665 * _inv(121666) % p
_sqrt_m1 = pow(2, (p - 1) // 4, p)
def _add(P, Q):
    A, B = (P[1]-P[0]) * (Q[1]-Q[0]) % p, (P[1]+P[0]) * (Q[1]+Q[0]) % p
    C, D = 2 * P[3] * Q[3] * d % p, 2 * P[2] * Q[2] % p
    E, F, G, H = B-A, D-C, D+C, B+A
    return (E*F % p, G*H % p, F*G % p, E*H % p)
def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1: Q = _add(Q, P)
        P = _add(P, P); s >>= 1
    return Q
def _recover_x(y, sign):
    if y >= p: return None
    x2 = (y*y - 1) * _inv(d*y*y + 1) % p
    if x2 == 0: return None if sign else 0
    x = pow(x2, (p + 3) // 8, p)
    if (x*x - x2) % p != 0: x = x * _sqrt_m1 % p
    if (x*x - x2) % p != 0: return None
    if (x & 1) != sign: x = p - x
    return x
_gy = 4 * _inv(5) % p; _gx = _recover_x(_gy, 0); G = (_gx, _gy, 1, _gx * _gy % p)
def _compress(P):
    zi = _inv(P[2]); x = P[0] * zi % p; y = P[1] * zi % p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")
def _expand(secret):
    h = hashlib.sha512(secret).digest(); a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8; a |= (1 << 254); return a, h[32:]
def public_key(secret): return _compress(_mul(_expand(secret)[0], G))
def sign(secret, msg):
    a, prefix = _expand(secret); A = _compress(_mul(a, G))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % q
    Rs = _compress(_mul(r, G))
    h = int.from_bytes(hashlib.sha512(Rs + A + msg).digest(), "little") % q
    return Rs + int.to_bytes((r + h * a) % q, 32, "little")

def statement(version, sha256hex): return ("oneall-update\nversion=%s\nsha256=%s\n" % (version, sha256hex)).encode()
def zip_version(path):
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            parts = n.strip("/").split("/")
            if parts[-1] == "VERSION" and len(parts) <= 2:
                v = z.read(n).decode().splitlines()[0].strip()
                if re.fullmatch(r"[0-9]+(\.[0-9]+){0,3}", v): return v
    sys.exit("Không thấy VERSION hợp lệ trong zip (cần OneAll/VERSION, ví dụ 1.2.1)")
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser(description="Ký gói cập nhật One All (Ed25519)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keygen"); k.add_argument("--dir", default="."); k.add_argument("--force", action="store_true")
    s = sub.add_parser("sign"); s.add_argument("zip"); s.add_argument("--key", default="oneall_signing.key"); s.add_argument("--url", default=""); s.add_argument("--notes", default=""); s.add_argument("--out", default="", help="ghi luôn manifest vào file này (vd ota/latest.txt)")
    a = ap.parse_args()
    if a.cmd == "keygen":
        os.makedirs(a.dir, exist_ok=True)
        kp = os.path.join(a.dir, "oneall_signing.key"); pp = os.path.join(a.dir, "update_pubkey.hex")
        if os.path.exists(kp) and not a.force: sys.exit("Đã có %s. Dùng --force nếu CHẮC CHẮN muốn tạo khóa mới (khóa cũ sẽ mất)." % kp)
        seed = os.urandom(32)
        fd = os.open(kp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f: f.write(seed.hex() + "\n")
        with open(pp, "w") as f: f.write(public_key(seed).hex() + "\n")
        print("Đã tạo:\n  %s  (KHÓA BÍ MẬT, đừng chia sẻ, hãy sao lưu)\n  %s  (khóa công khai, chép vào OneAll/scripts/)" % (kp, pp))
    else:
        seed = bytes.fromhex(open(a.key).read().split()[0])
        if len(seed) != 32: sys.exit("File khóa không hợp lệ")
        ver = zip_version(a.zip); sha = sha256_file(a.zip); sig = sign(seed, statement(ver, sha))
        with open(a.zip + ".sig", "w") as f: f.write(sig.hex() + "\n")
        lines = ["version=%s" % ver]
        if a.url: lines.append("url=%s" % a.url)
        lines += ["sha256=%s" % sha, "sig=%s" % sig.hex()]
        if a.notes: lines.append("notes=%s" % " ".join(a.notes.split()))
        print("Đã ký %s\n  tạo %s.sig\n\nManifest cho OTA qua mạng:\n%s" % (a.zip, a.zip, "\n".join(lines)))
        if a.out:
            if not a.url: sys.exit("--out cần --url (link tải zip, bắt buộc https://)")
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            with open(a.out, "w") as f: f.write("\n".join(lines) + "\n")
            print("\nĐã ghi %s" % a.out)

if __name__ == "__main__":
    main()
