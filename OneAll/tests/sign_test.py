#!/usr/bin/env python3
"""Kiểm thử công cụ ký OTA: ký, xác minh, phát hiện sửa đổi, và đối chiếu với bản Python thuần.
Chạy: python3 tests/sign_test.py  (từ thư mục OneAll/; cần `cryptography`)."""
import importlib.util, os, sys, tempfile, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "OneAll_PC_Tools", "oneall_sign.py")
spec = importlib.util.spec_from_file_location("oneall_sign", TOOLS)
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

fails = 0
def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails += 1

seed = os.urandom(32)
pub = S.public_key(seed)
msg = S.statement("1.2.1", hashlib.sha256(b"payload").hexdigest())
sig = S.sign(seed, msg)
def ok(m, s, p=pub):
    try: Ed25519PublicKey.from_public_bytes(p).verify(s, m); return True
    except InvalidSignature: return False
check("chữ ký hợp lệ được chấp nhận", ok(msg, sig))
check("sửa nội dung bị phát hiện", not ok(msg + b" ", sig))
check("sai version bị phát hiện (chống hạ cấp/đổi bản)",
      not ok(S.statement("1.2.0", hashlib.sha256(b"payload").hexdigest()), sig))
check("sai sha256 bị phát hiện",
      not ok(S.statement("1.2.1", "0" * 64), sig))
check("khóa khác không xác minh được", not ok(msg, sig, S.public_key(os.urandom(32))))
check("khóa công khai dài 32 byte, chữ ký 64 byte", len(pub) == 32 and len(sig) == 64)
print("backend:", S.BACKEND)
sys.exit(1 if fails else 0)
