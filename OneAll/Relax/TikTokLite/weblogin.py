# -*- coding: utf-8 -*-
"""weblogin.py - dang nhap TikTok bang trinh duyet that (WPE WebKit cua Apps/BTK), giong NXT Retro BrickTok.

Vi sao: TikTok web chi chap nhan dang nhap tu trinh duyet that (JS tu tinh msToken/X-Bogus/verifyFp).
auth.QrSession (urllib) bi captcha / loi 7. Cach nay KHONG gia lap gi: launch.sh mo trang
https://www.tiktok.com/login/qrcode trong WebKit, nguoi dung quet QR bang dien thoai, roi file nay doc
cookie WebKit da luu (cookies.txt hoac sqlite) va ghi data/session.json.

CLI (launch.sh dung):  python3 weblogin.py check   -> exit 0 neu da co sessionid trong profile
                       python3 weblogin.py import  -> ghi data/session.json, exit 0 neu duoc
                       python3 weblogin.py btk     -> in thu muc BTK tim thay (exit 1 neu thieu)
                       python3 weblogin.py sync    -> chep BTK di kem vao Apps/BTK neu can, in duong dan
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
WL = os.path.join(DATA, "web-login")            # profile WebKit rieng cua TikTokLite
BTK_CANDIDATES = ("/mnt/SDCARD/Apps/BTK", "/mnt/SDCARD/Tools/BTK")
BTK_BUNDLE = os.path.normpath(os.path.join(HERE, "..", "..", "btk_bundle"))   # BTK di kem trong goi One All
BTK_APPS = os.environ.get("BTK_APPS_DIR") or "/mnt/SDCARD/Apps/BTK"            # noi BTK phai nam (binary hard-code duong dan nay)
STAMP = "BTK_BUNDLE_ID"
NEED = ("sessionid",)
SESSION_FILE = "session.json"


def _log(msg):
    try:
        sys.stderr.write("weblogin: %s\n" % msg); sys.stderr.flush()
    except Exception:
        pass


def find_btk():
    """-> thu muc BTK dung duoc (co bricktok-web + loader) hoac None"""
    env = os.environ.get("BTK_DIR")
    for d in ((env,) if env else ()) + BTK_CANDIDATES + (BTK_BUNDLE,):
        if d and os.path.isfile(os.path.join(d, "bin", "bricktok-web")) \
                and os.path.isfile(os.path.join(d, "lib", "ld-linux-aarch64.so.1")):
            return d
    return None


def _bundle_id(d):
    try:
        with open(os.path.join(d, STAMP)) as f:
            return f.read().strip()
    except Exception:
        return ""


def sync_btk(bundle=BTK_BUNDLE, dest=BTK_APPS):
    """Chep BTK di kem vao Apps/BTK neu chua co hoac khac ban (stamp BTK_BUNDLE_ID).
    Chi them/ghi de file cua BTK, khong xoa du lieu cu cua BTK. -> duong dan dest hoac None"""
    import shutil
    if not os.path.isfile(os.path.join(bundle, "bin", "bricktok-web")):
        return dest if os.path.isfile(os.path.join(dest, "bin", "bricktok-web")) else None
    want = _bundle_id(bundle)
    if os.path.isfile(os.path.join(dest, "bin", "bricktok-web")) and want and _bundle_id(dest) == want:
        return dest
    try:
        shutil.copytree(bundle, dest, dirs_exist_ok=True)
        os.chmod(os.path.join(dest, "bin", "bricktok-web"), 0o755)
        _log("da chep BTK vao %s (ban %s)" % (dest, want or "?"))
        return dest
    except Exception as e:
        _log("chep BTK that bai: %r" % (e,))
        return None


def available():
    return find_btk() is not None


# ---------------------------------------------------------------- doc cookie WebKit
def _parse_netscape(path):
    out = {}
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line.startswith("#HttpOnly_"):
                line = line[len("#HttpOnly_"):]
            elif not line or line.startswith("#"):
                continue
            p = line.split("\t")
            if len(p) >= 7 and "tiktok" in p[0].lower():
                out[p[5]] = p[6]
    return out


def _parse_sqlite(path):
    import sqlite3          # runtime python co the thieu _sqlite3: chi nap khi that su can
    out = {}
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=2)
    try:
        for (tbl,) in con.execute("select name from sqlite_master where type='table'").fetchall():
            cols = [r[1].lower() for r in con.execute("pragma table_info('%s')" % tbl.replace("'", ""))]
            host = next((c for c in ("host_key", "host", "domain", "name_domain") if c in cols), None)
            if "name" in cols and "value" in cols and host:
                for n, v, h in con.execute('select name, value, "%s" from "%s"' % (host, tbl.replace('"', ""))):
                    if "tiktok" in str(h).lower() and isinstance(v, str) and v:
                        out[n] = v
    finally:
        con.close()
    return out


def read_cookies(root=WL):
    """tim file cookie trong profile roi doc -> dict ten->gia tri (chi tiktok). {} neu chua co"""
    best = {}
    for dp, _dn, fn in os.walk(root):
        for n in fn:
            low = n.lower()
            if not (low.startswith("cookies") or low.endswith(".sqlite")):
                continue
            p = os.path.join(dp, n)
            try:
                with open(p, "rb") as f:
                    sqlite_file = f.read(16).startswith(b"SQLite format 3")
                ck = _parse_sqlite(p) if sqlite_file else _parse_netscape(p)
            except Exception as e:
                _log("khong doc duoc %s: %r" % (n, e)); continue
            if len(ck) > len(best):
                best = ck
    return best


def has_session(root=WL):
    ck = read_cookies(root)
    return all(ck.get(k) for k in NEED)


def import_session(root=WL, data_dir=DATA):
    """ghi data/session.json (cung dinh dang auth.load). -> True/False"""
    ck = read_cookies(root)
    if not all(ck.get(k) for k in NEED):
        _log("chua co sessionid (cookie tim thay: %s)" % ",".join(sorted(ck)) if ck else "khong thay file cookie")
        return False
    import json
    os.makedirs(data_dir, exist_ok=True)
    p = os.path.join(data_dir, SESSION_FILE)
    tmp = p + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"cookies": ck, "name": "TikTok", "avatar": "", "ts": int(time.time()), "source": "web"},
                  f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    try:
        os.chmod(p, 0o600)
    except Exception:
        pass
    _log("da luu phien (%d cookie)" % len(ck))
    return True


def mark_native(data_dir=DATA):
    """danh dau da dang nhap qua core Native (phien nam trong data/nxt/native-core, khong luu cookie o day)"""
    import json
    os.makedirs(data_dir, exist_ok=True)
    p = os.path.join(data_dir, SESSION_FILE)
    fd = os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"cookies": {}, "name": "TikTok", "avatar": "", "ts": int(time.time()), "source": "nxt"}, f)
    os.replace(p + ".tmp", p)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "check":
        return 0 if has_session() else 1
    if cmd == "import":
        return 0 if import_session() else 1
    if cmd == "mark-native":
        mark_native(); return 0
    if cmd == "sync":
        d = sync_btk()
        if d:
            print(d)
        return 0 if d else 1
    if cmd == "btk":
        d = find_btk()
        if d:
            print(d)
        return 0 if d else 1
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
