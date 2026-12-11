#!/usr/bin/env python3
"""Kiem thu weblogin.py: doc cookie WebKit (Netscape + sqlite), ghi session.json, auth.load() doc lai duoc.
Chay: python3 tests/tiktok_weblogin_test.py"""
import os, sys, shutil, tempfile, sqlite3, stat, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "TikTokLite")
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log", "pylib", "lib", "bin"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)
sys.path.insert(0, dst); os.chdir(dst)
import weblogin, auth
bad = 0
def check(n, c):
    global bad; print(("PASS " if c else "FAIL ") + n); bad += 0 if c else 1

wl = weblogin.WL
check("chua co file cookie -> chua dang nhap", not weblogin.has_session())
# 1) Netscape cookies.txt (co dong #HttpOnly_ va comment)
d1 = os.path.join(wl, "data", "a"); os.makedirs(d1)
with open(os.path.join(d1, "cookies.txt"), "w") as f:
    f.write("# Netscape HTTP Cookie File\n"
            ".tiktok.com\tTRUE\t/\tTRUE\t0\tttwid\tT1\n"
            "#HttpOnly_.tiktok.com\tTRUE\t/\tTRUE\t0\tsessionid\tSID9\n"
            ".example.com\tTRUE\t/\tFALSE\t0\tsessionid\tNOPE\n")
ck = weblogin.read_cookies()
check("Netscape: lay sessionid cua tiktok, bo domain khac", ck.get("sessionid") == "SID9" and ck.get("ttwid") == "T1")
check("has_session = True", weblogin.has_session())
check("import_session ghi session.json", weblogin.import_session())
p = os.path.join(dst, "data", "session.json")
check("session.json quyen 0600", stat.S_IMODE(os.stat(p).st_mode) == 0o600)
check("auth.load/logged_in doc lai duoc", auth.logged_in() and auth.load()["cookies"]["sessionid"] == "SID9")
check("cookie_header co sessionid", "sessionid=SID9" in auth.cookie_header())
auth.logout(); shutil.rmtree(wl); os.makedirs(wl)
# 2) sqlite
d2 = os.path.join(wl, "data", "b"); os.makedirs(d2)
con = sqlite3.connect(os.path.join(d2, "cookies.sqlite"))
con.execute("create table cookies (host_key text, name text, value text)")
con.executemany("insert into cookies values (?,?,?)", [(".tiktok.com", "sessionid", "SQL7"), (".tiktok.com", "sid_tt", "S2"), (".other.com", "sessionid", "X")])
con.commit(); con.close()
check("sqlite: doc duoc sessionid", weblogin.read_cookies().get("sessionid") == "SQL7" and weblogin.has_session())
shutil.rmtree(wl); os.makedirs(wl)
# 3) co cookie nhung chua dang nhap
with open(os.path.join(wl, "cookies.txt"), "w") as f: f.write(".tiktok.com\tTRUE\t/\tTRUE\t0\tttwid\tT1\n")
check("chua co sessionid -> import that bai, khong tao session", not weblogin.import_session() and not auth.logged_in())
# 4) file hong khong lam sap
with open(os.path.join(wl, "cookies.sqlite"), "wb") as f: f.write(b"SQLite format 3\x00garbage")
check("file sqlite hong khong nem loi", weblogin.has_session() in (True, False))
# 5) TLS: khong con tat kiem tra chung chi
import ssl
check("auth.CTX bat verify", auth.CTX is not None and auth.CTX.verify_mode == ssl.CERT_REQUIRED)
# 6) find_btk
check("find_btk: khong co BTK -> None", weblogin.find_btk() is None or os.path.isdir(weblogin.find_btk()))
fake = os.path.join(tmp, "BTK"); os.makedirs(os.path.join(fake, "bin")); os.makedirs(os.path.join(fake, "lib"))
open(os.path.join(fake, "bin", "bricktok-web"), "w").close(); open(os.path.join(fake, "lib", "ld-linux-aarch64.so.1"), "w").close()
os.environ["BTK_DIR"] = fake
check("find_btk: nhan BTK_DIR", weblogin.find_btk() == fake)

# 7) sync_btk: chep BTK di kem vao Apps/BTK (dung thu muc tam, khong dong vao may that)
import tempfile as _tf, shutil as _sh
_tmp = _tf.mkdtemp()
_bun = os.path.join(_tmp, "btk_bundle"); _dst = os.path.join(_tmp, "Apps", "BTK")
os.makedirs(os.path.join(_bun, "bin")); os.makedirs(os.path.join(_bun, "lib"))
open(os.path.join(_bun, "bin", "bricktok-web"), "w").write("x")
open(os.path.join(_bun, "BTK_BUNDLE_ID"), "w").write("btk-test1\n")
check("sync: chep lan dau", weblogin.sync_btk(_bun, _dst) == _dst and os.path.isfile(os.path.join(_dst, "bin", "bricktok-web")))
check("sync: co stamp khop -> khong chep lai", weblogin.sync_btk(_bun, _dst) == _dst)
open(os.path.join(_bun, "BTK_BUNDLE_ID"), "w").write("btk-test2\n")
check("sync: ban moi -> cap nhat stamp", weblogin.sync_btk(_bun, _dst) == _dst and open(os.path.join(_dst, "BTK_BUNDLE_ID")).read().strip() == "btk-test2")
check("sync: khong co bundle -> None khi dich cung khong co", weblogin.sync_btk(os.path.join(_tmp, "none"), os.path.join(_tmp, "nope")) is None)
_sh.rmtree(_tmp, ignore_errors=True)

print("\nTHAT BAI: %d" % bad if bad else "\nTAT CA DAT"); sys.exit(1 if bad else 0)
