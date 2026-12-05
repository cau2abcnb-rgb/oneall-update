# -*- coding: utf-8 -*-
"""ytlite.py - YouTube trong muc Giai tri (One All v1.4.8).

- Tim video va thinh hanh: goi innertube (giao dien web cua YouTube) bang urllib.
  KHONG can yt-dlp, nen tim kiem nhanh va nhe RAM.
- Lay luong phat: chay yt-dlp-glibc de lay URL MP4 720p ghep san (1 file co ca hinh lan tieng).
  yt-dlp-glibc nang ~40 MB nen KHONG nam trong goi OTA. Tim theo thu tu:
    1) <One All>/runtime/giaitri/bin/yt-dlp-glibc   (cung cho runtime Giai tri)
    2) /mnt/SDCARD/Apps/YouTube/bin/yt-dlp-glibc    (neu da cai app YouTube)
    3) yt-dlp trong PATH                           (may tinh, de kiem thu)

Chuoi loi trong module la tieng Viet; ui.py boc bang T() de dich.
"""
import glob
import json
import os
import shutil
import ssl
import subprocess
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ONEALL = os.path.dirname(os.path.dirname(HERE))

YTDLP_CANDIDATES = [
    os.path.join(ONEALL, "runtime", "giaitri", "bin", "yt-dlp-glibc"),
    "/mnt/SDCARD/Apps/YouTube/bin/yt-dlp-glibc",
]

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
CLIENT = {"clientName": "WEB", "clientVersion": "2.20231201.00.00", "hl": "vi", "gl": "VN"}
TRENDING_QUERY = "video thịnh hành Việt Nam"
# Muxed (hinh + tieng cung 1 file), toi da 720p. Khong dung bestvideo+bestaudio vi
# se lay 2 URL va mpv chi nhan 1.
FORMAT = "22/best[height<=720]"
STREAM_TIMEOUT = 25

try:
    CTX = ssl._create_unverified_context()     # cung cach voi cac nguon khac cua Giai tri
except AttributeError:
    CTX = None


class YTError(Exception):
    """Loi co thong bao tieng Viet de hien cho nguoi dung."""


# ------------------------------------------------------------ tim kiem
def _runs(obj):
    if not obj:
        return ""
    if "simpleText" in obj:
        return obj.get("simpleText", "")
    return "".join(r.get("text", "") for r in obj.get("runs", []))


def parse_search(data, limit=20):
    """Lay cac videoRenderer tu JSON innertube -> [{yt, title, sub}]."""
    out = []
    try:
        sections = (data["contents"]["twoColumnSearchResultsRenderer"]
                    ["primaryContents"]["sectionListRenderer"]["contents"])
    except (KeyError, TypeError):
        return out
    for sec in sections:
        for item in sec.get("itemSectionRenderer", {}).get("contents", []):
            vr = item.get("videoRenderer")
            if not vr or not vr.get("videoId"):
                continue
            title = _runs(vr.get("title")) or vr["videoId"]
            channel = _runs(vr.get("ownerText"))
            dur = _runs(vr.get("lengthText"))
            views = _runs(vr.get("viewCountText"))
            out.append({
                "yt": vr["videoId"],
                "thumb": "https://i.ytimg.com/vi/%s/mqdefault.jpg" % vr["videoId"],
                "title": title,
                "sub": " · ".join(x for x in (channel, dur, views) if x),
            })
            if len(out) >= limit:
                return out
    return out


def search(query, limit=20):
    """Tim video theo tu khoa. Raise YTError neu mang loi."""
    q = (query or "").strip()
    if not q:
        return []
    body = json.dumps({"context": {"client": CLIENT}, "query": q}).encode("utf-8")
    req = urllib.request.Request(
        "https://www.youtube.com/youtubei/v1/search", data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=10, context=CTX) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception:
        raise YTError("Không kết nối được YouTube. Kiểm tra WiFi rồi thử lại.")
    return parse_search(data, limit)


def trending(limit=20):
    return search(TRENDING_QUERY, limit)


# ------------------------------------------------------------ luong phat
def find_ytdlp():
    for p in YTDLP_CANDIDATES:
        if os.path.isfile(p):
            if not os.access(p, os.X_OK):
                try:
                    os.chmod(p, 0o755)      # exFAT/FAT32 mat quyen +x
                except OSError:
                    continue
            if os.access(p, os.X_OK):
                return p
    return shutil.which("yt-dlp")


def _clean_tmp():
    # PyInstaller giai nen vao /tmp/_MEI*; don de tranh day RAM (tmpfs)
    for p in glob.glob("/tmp/_MEI*"):
        shutil.rmtree(p, ignore_errors=True)


def stream_url(video_id):
    """Tra ve URL http(s) mot file MP4 de mpv phat. Raise YTError neu khong lay duoc."""
    if not video_id:
        raise YTError("Video không hợp lệ.")
    exe = find_ytdlp()
    if not exe:
        raise YTError("Chưa có yt-dlp: đặt yt-dlp-glibc vào runtime/giaitri/bin.")
    url = "https://www.youtube.com/watch?v=%s" % video_id
    base = [exe, "-g", "--no-playlist", "--no-warnings", "--no-check-certificates",
            "--socket-timeout", "10", "--cache-dir", "/tmp/yt_cache_giaitri", "-f", FORMAT]
    # Thu client android truoc (nhanh, khong can giai ma JS), roi mac dinh.
    attempts = [["--extractor-args", "youtube:player_client=android"], []]
    env = dict(os.environ)
    for extra in attempts:
        _clean_tmp()
        try:
            p = subprocess.run(base + extra + [url], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, timeout=STREAM_TIMEOUT, env=env)
        except subprocess.TimeoutExpired:
            continue
        except OSError:
            raise YTError("Không chạy được yt-dlp trên máy này.")
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            line = line.strip()
            if line.startswith("http"):
                return line
    raise YTError("Không lấy được luồng video. Video có thể bị giới hạn vùng hoặc cần cập nhật yt-dlp.")
