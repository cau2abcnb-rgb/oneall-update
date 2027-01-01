#!/usr/bin/env python3
# Thay thế cho binary `oneall` khi kiểm thử trên máy tính (không phải ARM).
# Hỗ trợ đúng hai lệnh mà ota.sh dùng: --version và --verify <pubkey.hex> <sig.hex> <statement>.
import sys
VERSION = "1.2.0"
def main(argv):
    if len(argv) > 1 and argv[1] == "--version":
        print("AThu - One All - v" + VERSION)
        return 0
    if len(argv) == 5 and argv[1] == "--verify":
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
        pk = bytes.fromhex(open(argv[2]).read().split()[0])
        sig = bytes.fromhex(open(argv[3]).read().split()[0])
        msg = open(argv[4], "rb").read()
        try:
            Ed25519PublicKey.from_public_bytes(pk).verify(sig, msg)
            print("OK"); return 0
        except (InvalidSignature, ValueError):
            print("BAD"); return 1
    return 2
if __name__ == "__main__":
    sys.exit(main(sys.argv))
