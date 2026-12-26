# -*- coding: utf-8 -*-
"""Phat video YouTube trong Giai tri (One All v1.5.2). Khong dung bo trich xuat nang (35 MB), khong can JavaScript.

  resolve(video_id)  -> {"url", "ua", "quality", "title"}   link phat truc tiep (tron hinh + tieng, itag 18 uu tien)
  search(q)          -> list muc poster (giong ytapi.parse_search), KHONG can khoa API

Cach lam: goi Innertube /youtubei/v1/player bang client Android (lan luot ANDROID_VR, ANDROID, IOS),
lay dinh dang "tron" (co ca hinh va tieng) co san URL. mpv phat qua relay.py (tuan theo User-Agent cua client).
Du phong: neu Innertube hong (YouTube doi giao thuc), dung yt-dlp cua app YouTube DA CAI san tren may
(khong dong goi them vao One All), xem YTDLP_PATHS.
Video co gioi han tuoi / rieng tu / ban quyen khu vuc se bao loi ro rang, khong crash.
Khong ghi URL luong hay cookie ra log.
"""
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.error
import urllib.request

import ytapi

PLAYER = "https://www.youtube.com/youtubei/v1/player?prettyPrint=false"
SEARCH = "https://www.youtube.com/youtubei/v1/search?prettyPrint=false"
TIMEOUT = 10
VID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")

CLIENTS = (
    # ANDROID_VR 1.65 da bi bo: tu 17/08/2026 moi link cua client nay deu HTTP 403.
    {"clientName": "VISIONOS", "clientVersion": "1.02", "num": "101", "deviceMake": "Apple",
     "deviceModel": "RealityDevice17,1", "osName": "visionOS", "osVersion": "26.5.23O471",
     "userAgent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15"},
    {"clientName": "ANDROID", "clientVersion": "21.26.364", "num": "3", "androidSdkVersion": 30,
     "userAgent": "com.google.android.youtube/21.26.364 (Linux; U; Android 11) gzip",
     "osName": "Android", "osVersion": "11"},
    {"clientName": "IOS", "clientVersion": "21.26.4", "num": "5",
     "userAgent": "com.google.ios.youtube/21.26.4 (iPhone16,2; U; CPU iOS 18_3_2 like Mac OS X;)",
     "deviceMake": "Apple", "deviceModel": "iPhone16,2", "osName": "iPhone", "osVersion": "18.3.2.22D82"},
)
WEB_CLIENT = {"clientName": "WEB", "clientVersion": "2.20260708.00.00", "hl": "vi", "gl": "VN"}
WEB_UA = ("Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/120.0.0.0 Mobile Safari/537.36")


HERE = os.path.dirname(os.path.abspath(__file__))
YTDLP_PATHS = (
    os.path.join(HERE, "..", "..", "runtime", "giaitri", "bin", "yt-dlp"),
    "/mnt/SDCARD/Apps/youtube/yt-dlp",
    "/mnt/SDCARD/Apps/YouTube/yt-dlp",
    "/mnt/SDCARD/Apps/RomCloud/RomCloud/bin/yt-dlp",
)
YTDLP_TIMEOUT = 45
FINAL_ERRORS = ("tồn tại", "riêng tư", "độ tuổi")      # loi chac chan: khong thu duong du phong


class PlayError(Exception):
    """Loi co thong bao tieng Viet, hien thang cho nguoi dung. detail = loai loi ky thuat (khong co URL)."""

    def __init__(self, msg, detail=""):
        super().__init__(msg)
        self.detail = detail


def _post(url, body, headers, timeout=TIMEOUT):
    data = json.dumps(body, separators=(",", ":")).encode("utf-8")
    h = {"Content-Type": "application/json", "Accept": "*/*", "Origin": "https://www.youtube.com"}
    h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    ctx = ytapi.make_ssl_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        raw = r.read(6 * 1024 * 1024)
    return json.loads(raw.decode("utf-8", "replace"))


def _player_body(client, vid):
    c = {k: v for k, v in client.items() if k not in ("num", "userAgent")}
    c.update({"hl": "vi", "gl": "VN"})
    return {"context": {"client": c}, "videoId": vid, "contentCheckOk": True, "racyCheckOk": True,
            "playbackContext": {"contentPlaybackContext": {"html5Preference": "HTML5_PREF_WANTS"}}}


def _player_headers(client):
    return {"User-Agent": client["userAgent"], "X-YouTube-Client-Name": client["num"],
            "X-YouTube-Client-Version": client["clientVersion"]}


def pick_format(resp):
    """Chon dinh dang tron (co hinh + tieng) co URL san. Uu tien itag 18 (360p mp4), roi muxed cao nhat <= 720p."""
    sd = (resp or {}).get("streamingData") or {}
    fmts = [f for f in (sd.get("formats") or []) if f.get("url")]
    muxed = []
    for f in fmts:
        mt = str(f.get("mimeType", "")).lower()
        if "video/" in mt and "mp4a" in mt or str(f.get("itag")) == "18":
            muxed.append(f)
    if not muxed:
        return None
    for f in muxed:
        if str(f.get("itag")) == "18":
            return f
    muxed.sort(key=lambda f: int(f.get("height") or 0))
    ok = [f for f in muxed if int(f.get("height") or 0) <= 720]
    return (ok or muxed)[-1]


def _fail_message(playability):
    """playabilityStatus -> thong bao tieng Viet."""
    st = str((playability or {}).get("status", "")).upper()
    reason = str((playability or {}).get("reason", "") or "").lower()
    if st == "LOGIN_REQUIRED":
        if "age" in reason or "tuổi" in reason:
            return "Video giới hạn độ tuổi, máy không phát được."
        if "private" in reason or "riêng tư" in reason:
            return "Video riêng tư."
        return "Video cần đăng nhập, máy không phát được."
    if st == "UNPLAYABLE":
        if "region" in reason or "country" in reason or "quốc gia" in reason or "khu vực" in reason:
            return "Video bị chặn ở khu vực của bạn."
        return "Video không phát được (bản quyền hoặc bị chặn)."
    if st == "ERROR":
        return "Video không tồn tại hoặc đã bị xóa."
    if st == "LIVE_STREAM_OFFLINE":
        return "Buổi phát trực tiếp chưa bắt đầu."
    return ""


def find_ytdlp(paths=None):
    for p in (paths or YTDLP_PATHS):
        p = os.path.abspath(p)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def ua_for_url(url):
    """Link googlevideo ghi ro client da lay no (c=...). Phat bang User-Agent khac se bi HTTP 403."""
    m = re.search(r"[?&]c=([A-Z_]+)", str(url))
    for cl in CLIENTS:
        if m and cl["clientName"] == m.group(1):
            return cl["userAgent"]
    return WEB_UA


MAX_HEIGHT = 480          # giai ma phan mem tren Brick: cao hon se giat / cho lau


def _probe(url, ua):
    """Tai thu vai byte (hoac ca danh sach HLS). Tra ve (ma HTTP, noi dung)."""
    h = {"User-Agent": ua, "Accept": "*/*", "Accept-Encoding": "identity"}
    hls = ".m3u8" in url or "/manifest/" in url
    if not hls:
        h["Range"] = "bytes=0-1"
    try:
        req = urllib.request.Request(url, headers=h)
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ytapi.make_ssl_context()) as r:
            body = r.read(2 * 1024 * 1024 if hls else 2)
            return getattr(r, "status", 200) or 200, body.decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def _check(url, ua, probe, sleep):
    """(chay duoc?, noi dung). Link vua cap co the bi 403 trong vai giay dau -> cho roi thu lai 1 lan."""
    code, body = probe(url, ua)
    if code == 403:
        sleep(5)
        code, body = probe(url, ua)
    return code in (200, 206), body


def _attrs(line):
    return {k: v.strip('"') for k, v in re.findall(r'([A-Z0-9-]+)=("[^"]*"|[^,]*)', line.split(":", 1)[1])}


def pick_hls(text, base):
    """Tu danh sach HLS tong: (luong hinh H.264 <= MAX_HEIGHT, luong tieng rieng hoac "")."""
    audio, variants = {}, []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for i, ln in enumerate(lines):
        if ln.startswith("#EXT-X-MEDIA:"):
            a = _attrs(ln)
            if a.get("TYPE") == "AUDIO" and a.get("URI"):
                # uu tien tieng goc (DEFAULT=YES), khong lay ban long tieng tu dong
                if a.get("GROUP-ID") not in audio or a.get("DEFAULT") == "YES":
                    audio[a.get("GROUP-ID")] = urllib.parse.urljoin(base, a["URI"])
        elif ln.startswith("#EXT-X-STREAM-INF:") and i + 1 < len(lines):
            a = _attrs(ln)
            m = re.search(r"x(\d+)", a.get("RESOLUTION", ""))
            if m and "avc1" in a.get("CODECS", "avc1"):
                variants.append((int(m.group(1)), int(a.get("BANDWIDTH") or 0),
                                 urllib.parse.urljoin(base, lines[i + 1]), a.get("AUDIO")))
    if not variants:
        return None
    variants.sort(key=lambda v: v[:2])
    ok = [v for v in variants if v[0] <= MAX_HEIGHT]
    h, _, url, group = ok[-1] if ok else variants[0]
    return url, audio.get(group, ""), h


def candidates(resp, ua, probe, sleep):
    """Sinh lan luot cac cach phat cua mot phan hoi, CHI tra ve link da tai thu duoc."""
    sd = (resp or {}).get("streamingData") or {}
    fmt = pick_format(resp)
    if fmt and _check(fmt["url"], ua, probe, sleep)[0]:
        return {"url": fmt["url"], "quality": str(fmt.get("qualityLabel") or "360p")}
    master = sd.get("hlsManifestUrl")
    if master:
        ok, body = _check(master, ua, probe, sleep)
        got = pick_hls(body, master) if ok else None
        if got and _check(got[0], ua, probe, sleep)[0]:
            return {"url": got[0], "audio": got[1], "quality": "%dp" % got[2]}
    ad = [f for f in sd.get("adaptiveFormats") or [] if f.get("url")]
    vids = [f for f in ad if "avc1" in str(f.get("mimeType")) and 0 < int(f.get("height") or 0) <= MAX_HEIGHT]
    auds = [f for f in ad if "mp4a" in str(f.get("mimeType"))]
    if vids and auds:
        v = max(vids, key=lambda f: int(f["height"]))
        a = max(auds, key=lambda f: ((f.get("audioTrack") or {}).get("audioIsDefault", True),
                                     int(f.get("bitrate") or 0)))
        if _check(v["url"], ua, probe, sleep)[0] and _check(a["url"], ua, probe, sleep)[0]:
            return {"url": v["url"], "audio": a["url"], "quality": "%dp" % int(v["height"])}
    return None


def ytdlp_url(vid, paths=None, run=None, timeout=YTDLP_TIMEOUT):
    """Du phong: hoi yt-dlp da cai san. Tra ve {"url","ua","quality","client"} hoac None. Khong ghi URL ra log."""
    exe = find_ytdlp(paths)
    if not exe:
        return None
    d = os.path.dirname(exe)
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = ":".join(x for x in (os.path.join(d, "libs"), os.path.join(d, "pyruntime", "lib"), d,
                                                  "/usr/trimui/lib", "/usr/lib", "/lib", env.get("LD_LIBRARY_PATH", "")) if x)
    env["PATH"] = d + ":" + env.get("PATH", "")
    base = [exe, "--socket-timeout", "10", "-4", "-f",
            "18/best[height<=480][vcodec!=none][acodec!=none]/best[height<=480]",
            "--get-url", "--no-warnings", "--no-playlist", "--cache-dir", "/tmp/giaitri_ytdlp",
            "https://www.youtube.com/watch?v=" + vid]
    qjs = os.path.join(d, "qjs")
    attempts = ([base[:-1] + ["--js-runtimes", "quickjs:" + qjs, base[-1]]] if os.path.isfile(qjs) else []) + [base]
    run = run or (lambda cmd: subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                                             timeout=timeout, universal_newlines=True))
    for cmd in attempts:
        try:
            r = run(cmd)
        except Exception:
            continue
        lines = [ln.strip() for ln in str(getattr(r, "stdout", "") or "").splitlines() if ln.strip().startswith("http")]
        if getattr(r, "returncode", 1) == 0 and lines:
            return {"url": lines[0], "ua": ua_for_url(lines[0]), "quality": "yt-dlp", "title": "", "client": "yt-dlp"}
    return None


def resolve(video_id, timeout=TIMEOUT, post=None, ytdlp_paths=None, ytdlp_run=None, probe=None, sleep=time.sleep):
    """Tra ve {"url","ua","quality","title"} hoac nem PlayError. `post`, `ytdlp_*` chi de kiem thu."""
    vid = str(video_id or "").strip()
    if not VID_RE.match(vid):
        raise PlayError("Mã video không hợp lệ.", "bad-id")
    if probe is None:             # kiem thu (post gia) khong cham mang
        probe = _probe if post is None else (lambda url, ua: (200, ""))
    post = post or _post
    last_msg, last_detail, net_err = "", "", False
    visitor, tried = "", []
    waited, real_sleep = [], sleep

    def sleep(secs):              # ca mot lan mo phim chi cho 1 lan, tranh cong don
        if not waited:
            waited.append(secs)
            real_sleep(secs)
    for cl in CLIENTS:
        try:
            body, hdr = _player_body(cl, vid), _player_headers(cl)
            if visitor:
                body["context"]["client"]["visitorData"] = visitor
                hdr["X-Goog-Visitor-Id"] = visitor
            resp = post(PLAYER, body, hdr, timeout)
            fresh = ((resp or {}).get("responseContext") or {}).get("visitorData", "")
            if fresh and not visitor and not (resp or {}).get("streamingData"):
                visitor = fresh   # YouTube doi ma khach: gui lai kem ma
                body["context"]["client"]["visitorData"] = visitor
                hdr["X-Goog-Visitor-Id"] = visitor
                resp = post(PLAYER, body, hdr, timeout)
            visitor = visitor or fresh
        except urllib.error.HTTPError as e:
            last_detail = "%s HTTP %s" % (cl["clientName"], e.code); continue
        except Exception as e:
            net_err = True
            last_detail = "%s %s" % (cl["clientName"], type(e).__name__); continue
        net_err = False
        got = candidates(resp, cl["userAgent"], probe, sleep)
        if got:
            det = resp.get("videoDetails") or {}
            got.update({"ua": cl["userAgent"], "title": str(det.get("title") or ""), "client": cl["clientName"]})
            return got
        tried.append("%s=%s" % (cl["clientName"], (resp.get("playabilityStatus") or {}).get("status", "?")))
        msg = _fail_message(resp.get("playabilityStatus"))
        if msg:
            last_msg = msg
            if "tồn tại" in msg or "riêng tư" in msg or "độ tuổi" in msg:
                break           # client khac cung khong cuu duoc
        last_detail = "khong co link chay duoc: " + " ".join(tried)
    if last_msg and any(m in last_msg for m in FINAL_ERRORS):
        raise PlayError(last_msg, last_detail)
    if not net_err:                  # mang van tot nhung Innertube khong ra link -> thu yt-dlp co san tren may
        got = ytdlp_url(vid, ytdlp_paths, ytdlp_run)
        if got and _check(got["url"], got["ua"], probe, sleep)[0]:
            return got
    if last_msg:
        raise PlayError(last_msg, last_detail)
    if net_err:
        raise PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", last_detail)
    raise PlayError("Không lấy được luồng video. Thử video khác.", last_detail)


# ---------------------------------------------------------------- tim kiem khong can khoa
def _walk(o, key, out):
    if isinstance(o, dict):
        if key in o and isinstance(o[key], dict):
            out.append(o[key])
        for v in o.values():
            _walk(v, key, out)
    elif isinstance(o, list):
        for v in o:
            _walk(v, key, out)


def _txt(node):
    if not isinstance(node, dict):
        return ""
    if node.get("simpleText"):
        return str(node["simpleText"])
    return "".join(str(r.get("text", "")) for r in node.get("runs") or [] if isinstance(r, dict))


def _dur_secs(s):
    try:
        parts = [int(p) for p in str(s).split(":")]
    except ValueError:
        return 0
    n = 0
    for p in parts:
        n = n * 60 + p
    return n


def parse_search(data, limit=None):
    """JSON Innertube /search -> danh sach muc poster (cung dang voi ytapi.parse_search)."""
    nodes = []
    _walk(data, "videoRenderer", nodes)
    out, seen = [], set()
    for v in nodes:
        vid = v.get("videoId")
        if not vid or vid in seen or not VID_RE.match(str(vid)):
            continue
        seen.add(vid)
        thumbs = (v.get("thumbnail") or {}).get("thumbnails") or []
        thumb = "https://i.ytimg.com/vi/%s/mqdefault.jpg" % vid
        owner = _txt(v.get("ownerText")) or _txt(v.get("longBylineText"))
        length = _txt(v.get("lengthText"))
        runs = (v.get("ownerText") or v.get("longBylineText") or {}).get("runs") or [{}]
        cid = ((runs[0].get("navigationEndpoint") or {}).get("browseEndpoint") or {}).get("browseId", "")
        verified = any("VERIFIED" in str(((b.get("metadataBadgeRenderer") or {}).get("style") or ""))
                       for b in (v.get("ownerBadges") or []))
        out.append({
            "title": _txt(v.get("title")) or "(không tên)",
            "yt": True, "archive": None, "vid": vid,
            "url": "https://youtu.be/" + vid,
            "sub": owner, "channel": owner, "channel_id": cid, "verified": verified,
            "year": "", "published": _txt(v.get("publishedTimeText")),
            "length": length, "secs": _dur_secs(length),
            "thumb": thumb, "tag": "YouTube",
        })
        if limit and len(out) >= limit:
            break
    return out


def next_token(data):
    """Token de lay trang tiep theo cua Innertube (None neu het ket qua)."""
    nodes = []
    _walk(data, "continuationCommand", nodes)
    for n in nodes:
        if n.get("token"):
            return n["token"]
    return None


BROWSE = "https://www.youtube.com/youtubei/v1/browse?prettyPrint=false"
_HDR = {"User-Agent": WEB_UA, "X-YouTube-Client-Name": "1", "X-YouTube-Client-Version": WEB_CLIENT["clientVersion"]}


def _digits(s):
    d = re.sub(r"[^0-9]", "", str(s or ""))
    return int(d) if d else 0


def _channel_of(v):
    runs = (v.get("shortBylineText") or v.get("longBylineText") or v.get("ownerText") or {}).get("runs") or [{}]
    r0 = runs[0] if runs else {}
    return r0.get("text", ""), ((r0.get("navigationEndpoint") or {}).get("browseEndpoint") or {}).get("browseId", "")


def parse_playlists(data):
    """Ket qua tim 'danh sach phat' -> [{plid, title, count, channel, channel_id, thumb}]."""
    nodes, out = [], []
    _walk(data, "playlistRenderer", nodes)
    for v in nodes:
        pid = v.get("playlistId")
        if not pid:
            continue
        name, cid = _channel_of(v)
        vid = ""
        for c in v.get("videos") or []:
            vid = ((c.get("childVideoRenderer") or {}).get("videoId")) or vid
            if vid:
                break
        vid = vid or (((v.get("navigationEndpoint") or {}).get("watchEndpoint") or {}).get("videoId", ""))
        out.append({"plid": pid, "title": _txt(v.get("title")), "count": _digits(v.get("videoCount") or _txt(v.get("videoCountText"))),
                    "channel": name, "channel_id": cid,
                    "thumb": "https://i.ytimg.com/vi/%s/mqdefault.jpg" % vid if vid else ""})
    return out


def search_playlists(q, timeout=TIMEOUT, post=None):
    """Tim danh sach phat (khong can khoa API). [] neu khong co; nem PlayError neu loi mang."""
    post = post or _post
    body = {"context": {"client": dict(WEB_CLIENT)}, "query": " ".join(str(q).split()), "params": "EgIQAw=="}
    try:
        data = post(SEARCH, body, _HDR, timeout)
    except urllib.error.HTTPError as e:
        raise PlayError("YouTube lỗi. Thử lại sau.", "HTTP %s" % e.code)
    except Exception as e:
        raise PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", type(e).__name__)
    return parse_playlists(data)


def search_playlist_page(q, token=None, timeout=TIMEOUT, post=None):
    """Mot trang ket qua 'danh sach phat' -> (muc, token trang sau hoac None)."""
    post = post or _post
    body = {"context": {"client": dict(WEB_CLIENT)}}
    if token:
        body["continuation"] = token
    else:
        body.update({"query": " ".join(str(q).split()), "params": "EgIQAw=="})
    try:
        data = post(SEARCH, body, _HDR, timeout)
    except urllib.error.HTTPError as e:
        raise PlayError("YouTube lỗi. Thử lại sau.", "HTTP %s" % e.code)
    except Exception as e:
        raise PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", type(e).__name__)
    return parse_playlists(data), next_token(data)


def playlist_page(plid, token=None, timeout=TIMEOUT, post=None):
    """Mot trang cua mot danh sach phat (vd danh sach 'da tai len' cua kenh) -> (muc, token trang sau hoac None)."""
    post = post or _post
    body = {"context": {"client": dict(WEB_CLIENT)}}
    body.update({"continuation": token} if token else {"browseId": "VL" + str(plid)})
    try:
        data = post(BROWSE, body, _HDR, timeout)
    except urllib.error.HTTPError as e:
        raise PlayError("YouTube lỗi. Thử lại sau.", "HTTP %s" % e.code)
    except Exception as e:
        raise PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", type(e).__name__)
    nodes, out = [], []
    _walk(data, "playlistVideoRenderer", nodes)
    for v in nodes:
        vid = v.get("videoId")
        secs = _digits(v.get("lengthSeconds")) or _dur_secs(_txt(v.get("lengthText")))
        if not vid or not secs or v.get("isPlayable") is False:
            continue
        name, cid = _channel_of(v)
        out.append({"vid": vid, "title": _txt(v.get("title")), "secs": secs, "yt": True,
                    "length": _txt(v.get("lengthText")) or "%d:%02d" % (secs // 60, secs % 60),
                    "thumb": "https://i.ytimg.com/vi/%s/mqdefault.jpg" % vid, "channel": name, "channel_id": cid, "sub": name})
    return out, next_token(data)


def playlist_videos(plid, timeout=TIMEOUT, post=None, max_pages=10):
    """Mot danh sach phat -> [{vid, title, secs, length, thumb, channel, channel_id}] DUNG THU TU cua danh sach."""
    post = post or _post
    out, token = [], None
    for _ in range(max_pages):
        if token:
            body = {"context": {"client": dict(WEB_CLIENT)}, "continuation": token}
        else:
            body = {"context": {"client": dict(WEB_CLIENT)}, "browseId": "VL" + str(plid)}
        try:
            data = post(BROWSE, body, _HDR, timeout)
        except urllib.error.HTTPError as e:
            raise PlayError("YouTube lỗi. Thử lại sau.", "HTTP %s" % e.code)
        except Exception as e:
            if out:
                break                    # da co mot phan: dung phan do con hon bao loi
            raise PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", type(e).__name__)
        nodes = []
        _walk(data, "playlistVideoRenderer", nodes)
        for v in nodes:
            vid = v.get("videoId")
            secs = _digits(v.get("lengthSeconds")) or _dur_secs(_txt(v.get("lengthText")))
            if not vid or not secs or v.get("isPlayable") is False:
                continue                 # video da bi xoa / rieng tu / khong phat duoc
            name, cid = _channel_of(v)
            out.append({"vid": vid, "title": _txt(v.get("title")), "secs": secs, "yt": True,
                        "length": _txt(v.get("lengthText")) or "%d:%02d" % (secs // 60, secs % 60),
                        "thumb": "https://i.ytimg.com/vi/%s/mqdefault.jpg" % vid, "channel": name, "channel_id": cid, "sub": name})
        token = next_token(data)
        if not token:
            break
    if not out:
        raise PlayError("Danh sách phim trống hoặc đã bị xóa.", "empty")
    return out


def search(q, timeout=TIMEOUT, post=None):
    """Trang dau ket qua tim (khong can khoa API). Nem PlayError neu loi."""
    return search_page(q, None, timeout, post)[0]


def search_page(q, token=None, timeout=TIMEOUT, post=None):
    """Mot trang Innertube -> (list muc, token trang sau hoac None). Nem PlayError (thong bao tieng Viet) neu loi."""
    post = post or _post
    if token:
        body = {"context": {"client": dict(WEB_CLIENT)}, "continuation": token}
    else:
        body = {"context": {"client": dict(WEB_CLIENT)}, "query": " ".join(str(q).split()), "params": "EgIQAQ=="}
    try:
        data = post(SEARCH, body, {"User-Agent": WEB_UA, "X-YouTube-Client-Name": "1",
                                   "X-YouTube-Client-Version": WEB_CLIENT["clientVersion"]}, timeout)
    except urllib.error.HTTPError as e:
        raise PlayError("YouTube lỗi. Thử lại sau.", "HTTP %s" % e.code)
    except Exception as e:
        raise PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", type(e).__name__)
    items = parse_search(data)
    if not items and not token:
        raise PlayError("Không thấy video nào.", "empty")
    return items, next_token(data)
