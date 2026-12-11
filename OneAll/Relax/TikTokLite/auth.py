# -*- coding: utf-8 -*-
"""auth.py - dang nhap TikTok bang ma QR (giong dang nhap tren web: quet QR bang app TikTok tren dien thoai).

Quy trinh (giong trang tiktok.com/login/qrcode):
  1. new_qr()  -> xin ma QR (url + token) tu TikTok passport
  2. may hien QR, nguoi dung mo TikTok tren dien thoai > quet > bam "Dang nhap"
  3. poll()    -> hoi trang thai moi 2 giay: new -> scanned -> confirmed (hoac expired)
  4. khi confirmed: theo redirect_url de nhan cookie sessionid, luu vao data/session.json

Moi buoc deu ghi log "auth: ..." (vao tiktok.log / tiktok_debug.log) de de chinh neu TikTok doi API.
Dia chi co the doi bang bien moi truong TIKTOK_PASSPORT_BASE (dung khi kiem thu).
"""
import os, sys, json, time, random, string, ssl, threading
import http.cookiejar, urllib.request, urllib.parse, urllib.error

import store

BASE = os.environ.get("TIKTOK_PASSPORT_BASE", "https://www.tiktok.com").rstrip("/")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0.0.0 Safari/537.36")
SESSION_FILE = "session.json"
POLL_SECS = 2.0
def _make_ctx():
    """Kiem tra chung chi TLS (truoc day tat hoan toan, nguy hiem vi phien dang nhap di qua day).
    Dung cacert.pem di kem One All hoac CA he thong; chi tat khi dat TIKTOK_INSECURE=1."""
    if os.environ.get("TIKTOK_INSECURE") == "1":
        return ssl._create_unverified_context()
    here = os.path.dirname(os.path.abspath(__file__))
    for ca in (os.environ.get("SSL_CERT_FILE"), os.path.join(here, "..", "..", "assets", "cacert.pem"),
               "/mnt/SDCARD/.system/shared/ssl/ca-certificates.crt", "/etc/ssl/certs/ca-certificates.crt"):
        if ca and os.path.isfile(ca):
            try:
                return ssl.create_default_context(cafile=ca)
            except Exception:
                pass
    return ssl.create_default_context()


try:
    CTX = _make_ctx()
except Exception:
    CTX = None

LAST_ERROR = [""]


class AuthError(Exception):
    pass


def _log(msg):
    try:
        sys.stderr.write("auth: %s\n" % msg); sys.stderr.flush()
    except Exception:
        pass


# ---------------------------------------------------------------- saved session
def load():
    """-> dict {"cookies": {...}, "name": str, "avatar": str, "ts": int} hoac None"""
    d = store.load(SESSION_FILE, None)
    if isinstance(d, dict) and ((d.get("cookies") or {}).get("sessionid") or d.get("source") == "nxt"):
        return d
    return None


def logged_in():
    return load() is not None


def user_label():
    d = load()
    if not d:
        return ""
    return d.get("name") or "TikTok"


def logout():
    try:
        os.remove(os.path.join(store.DATA, SESSION_FILE))
    except Exception:
        pass
    try:                    # xoa luon phien cua core Native (launch.sh dung o lan mo sau)
        import shutil
        shutil.rmtree(os.path.join(store.DATA, "nxt"), ignore_errors=True)
    except Exception:
        pass


def cookie_header():
    d = load()
    if not d:
        return ""
    return "; ".join("%s=%s" % (k, v) for k, v in d["cookies"].items())


def explain(err=None):
    """loi ky thuat -> cau tieng Viet ngan de hien tren man hinh"""
    e = (LAST_ERROR[0] if err is None else str(err)) or ""
    el = e.lower()
    if "captcha" in el or "verify" in el:
        return "TikTok yêu cầu xác minh (captcha) - thử lại sau"
    if "ma 7" in el or "maximum number" in el:
        return "TikTok từ chối kiểm tra mã (7) - thử lại sau vài phút hoặc đổi mạng"
    if "403" in e or "forbidden" in el:
        return "TikTok chặn truy cập (403)"
    if "429" in e or "too many" in el or "frequent" in el:
        return "Thử quá nhanh - chờ ít phút rồi thử lại"
    if "timed out" in el or "timeout" in el:
        return "Quá thời gian chờ - mạng chậm"
    if "name or service" in el or "resolution" in el or "gaierror" in el or "unreachable" in el or "refused" in el:
        return "Không có mạng - kiểm tra WiFi"
    if "bad json" in el:
        return "TikTok trả về dữ liệu lạ (có thể bị chặn)"
    return e[:70] if e else "lỗi mạng"


# ---------------------------------------------------------------- helpers
def _b36(n):
    d = string.digits + string.ascii_lowercase
    s = ""
    while n:
        n, r = divmod(n, 36)
        s = d[r] + s
    return s or "0"


def make_fp():
    """verifyFp / s_v_web_id: chuoi giong ma trinh duyet TikTok web tao ra"""
    chars = string.digits + string.ascii_uppercase + string.ascii_lowercase
    u = [""] * 36
    u[8] = u[13] = u[18] = u[23] = "_"
    u[14] = "4"
    for i in range(36):
        if not u[i]:
            r = random.randrange(62)
            u[i] = chars[(3 & r) | 8] if i == 19 else chars[r]
    return "verify_" + _b36(int(time.time() * 1000)) + "_" + "".join(u)


def _status_of(data, top):
    s = (data or {}).get("status")
    if s is None:
        s = (top or {}).get("status")
    return str(s or "").lower()


class QrSession:
    """mot phien dang nhap QR (giu cookie giua cac buoc)"""

    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        handlers = [urllib.request.HTTPCookieProcessor(self.jar)]
        if CTX is not None:
            handlers.append(urllib.request.HTTPSHandler(context=CTX))
        self.opener = urllib.request.build_opener(*handlers)
        self.fp = make_fp()
        self._set_cookie("s_v_web_id", self.fp)
        self.token = ""
        self.url = ""
        self.t0 = 0.0
        self.ttl = 120
        self.warmed = False

    # -- cookies
    def _set_cookie(self, name, value):
        host = urllib.parse.urlparse(BASE).hostname or "www.tiktok.com"
        dom = "." + ".".join(host.split(".")[-2:]) if host.count(".") >= 1 and not host.replace(".", "").isdigit() else host
        c = http.cookiejar.Cookie(0, name, value, None, False, dom, True, dom.startswith("."), "/", True,
                                  False, None, True, None, None, {})
        self.jar.set_cookie(c)

    def cookie(self, name):
        for c in self.jar:
            if c.name == name:
                return c.value
        return ""

    def cookies(self):
        out = {}
        for c in self.jar:
            out[c.name] = c.value
        return out

    # -- http
    def _req(self, url, params=None, timeout=20, referer=None):
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
             "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.5",
             "Referer": referer or (BASE + "/login/qrcode"), "Origin": BASE}
        csrf = self.cookie("passport_csrf_token")
        if csrf:
            h["x-tt-passport-csrf-token"] = csrf
        req = urllib.request.Request(url, headers=h)
        try:
            with self.opener.open(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            try:
                body = e.read(400).decode("utf-8", "ignore")
            except Exception:
                body = ""
            return e.code, body

    def _base_params(self):
        # giong trang web that: chi can next + aid (them tham so la de bi TikTok tu choi)
        return {"next": "https://www.tiktok.com", "aid": "1459"}

    def _json(self, path, extra=None):
        p = self._base_params()
        p.update(extra or {})
        code, txt = self._req(BASE + path, p)
        _log("%s -> HTTP %s len=%d" % (path, code, len(txt or "")))
        if code != 200:
            LAST_ERROR[0] = "HTTP %s %s" % (code, (txt or "")[:60])
            raise AuthError(LAST_ERROR[0])
        try:
            j = json.loads(txt)
        except Exception:
            LAST_ERROR[0] = "bad json: " + (txt or "")[:60]
            raise AuthError(LAST_ERROR[0])
        return j

    # -- steps
    def warm(self):
        """mo trang dang nhap QR de nhan cookie ban dau (ttwid, msToken...) - loi o day khong chan"""
        if self.warmed:
            return
        self.warmed = True
        try:
            code, _ = self._req(BASE + "/login/qrcode", referer=BASE + "/")
            _log("warm -> HTTP %s cookies=%s" % (code, ",".join(sorted(self.cookies()))))
        except Exception as e:
            _log("warm loi: %r" % (e,))

    def new_qr(self):
        """xin ma QR moi -> {"url","token","ttl"}"""
        self.warm()
        j = self._json("/passport/web/get_qrcode/")
        d = j.get("data") or {}
        url = d.get("qrcode_index_url") or d.get("qrcode_url") or d.get("url") or ""
        tok = d.get("token") or ""
        if not url or not tok:
            why = d.get("description") or j.get("message") or d.get("captcha") or "khong co ma QR"
            if d.get("captcha"):
                why = "captcha"
            LAST_ERROR[0] = "get_qrcode: %s (code %s)" % (str(why)[:50], d.get("error_code", j.get("error_code", "?")))
            raise AuthError(LAST_ERROR[0])
        try:
            self.ttl = max(30, int(d.get("expire_time") or 120))
            if self.ttl > 100000:          # unix timestamp thay vi so giay
                self.ttl = max(30, self.ttl - int(time.time()))
        except Exception:
            self.ttl = 120
        self.token, self.url, self.t0 = tok, url, time.time()
        _log("QR moi: url=%s ttl=%ss" % (url[:60], self.ttl))
        return {"url": url, "token": tok, "ttl": self.ttl}

    def poll(self):
        """-> 'new' | 'scanned' | 'confirmed' | 'expired'  (confirmed = da co sessionid)"""
        if not self.token:
            raise AuthError("chua co ma QR")
        j = self._json("/passport/web/check_qrconnect/", {"token": self.token})
        if j.get("error_code") in (7, "7") or (j.get("data") or {}).get("error_code") in (7, "7"):
            LAST_ERROR[0] = "check_qrconnect: TikTok tu choi (ma 7)"
            raise AuthError(LAST_ERROR[0])
        d = j.get("data") or {}
        st = _status_of(d, j)
        if st == "confirmed":
            ru = d.get("redirect_url") or d.get("redirect_uri") or ""
            if ru and not self.cookie("sessionid"):
                try:
                    code, txt = self._req(ru, referer=BASE + "/login/qrcode")
                    _log("redirect -> HTTP %s cookies=%s" % (code, ",".join(sorted(self.cookies()))))
                except Exception as e:
                    _log("redirect loi: %r" % (e,))
            if not self.cookie("sessionid"):
                LAST_ERROR[0] = "da xac nhan nhung khong nhan duoc sessionid"
                raise AuthError(LAST_ERROR[0])
            return "confirmed"
        if st in ("new", "scanned", "expired"):
            return st
        if st == "":
            code = d.get("error_code") or j.get("error_code")
            if code not in (None, 0, "0"):
                LAST_ERROR[0] = "check_qrconnect: loi %s" % code
                raise AuthError(LAST_ERROR[0])
            return "new"
        return st

    def profile(self):
        """-> (ten hien thi, avatar) - dung cookie vua nhan; loi thi tra ten mac dinh"""
        try:
            j = self._json("/passport/web/account/info/")
            d = j.get("data") or {}
            name = (d.get("screen_name") or d.get("nickname") or d.get("username")
                    or d.get("unique_id") or d.get("name") or "")
            return str(name)[:40], str(d.get("avatar_url") or "")
        except Exception as e:
            _log("profile loi: %r" % (e,))
            return "", ""

    def save(self):
        name, avatar = self.profile()
        ck = {k: v for k, v in self.cookies().items() if v}
        store.save(SESSION_FILE, {"cookies": ck, "name": name or "TikTok", "avatar": avatar, "ts": int(time.time())})
        try:
            os.chmod(os.path.join(store.DATA, SESSION_FILE), 0o600)
        except Exception:
            pass
        _log("da luu phien dang nhap: %s (%d cookie)" % (name or "?", len(ck)))
        return name or "TikTok"


def matrix_for(url):
    """ma tran QR (list cac hang 0/1, chua co vien trang) hoac None neu thieu thu vien"""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        py = os.path.join(here, "pylib")
        if py not in sys.path:
            sys.path.append(py)
        import segno
        q = segno.make(url, error="l")
        return [list(row) for row in q.matrix]
    except Exception as e:
        _log("khong tao duoc QR: %r" % (e,))
        return None
