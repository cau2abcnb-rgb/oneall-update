# -*- coding: utf-8 -*-
"""Kiem thu phat nhac nen (v1.8.0): last.json, lenh 'play' tu Dashboard, phat tiep dung vi tri, ban giao khi thoat app. Dung mpv gia."""
import sys, os, tempfile, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
import importlib.util
_spec = importlib.util.spec_from_file_location("music_ui", os.path.join(ROOT, "Relax", "Music", "ui.py"))
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)
import music_core as mc
import gfx

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

class FakeMpv:
    alive = True
    def __init__(self, connect=False): self.calls = []; self.props = {}; self._c = connect
    def cmd(self, *a): self.calls.append(("cmd",) + a)
    def set(self, k, v): self.props[k] = v
    def overlay(self, *a): self.calls.append(("overlay",))
    def observe(self, *a): pass
    def connect(self, t=0): return self._c

tmp = tempfile.mkdtemp()
music = os.path.join(tmp, "Music"); os.makedirs(music)
names = ["A - Mot.mp3", "B - Hai.mp3", "C - Ba.mp3"]
for n in names: open(os.path.join(music, n), "w").close()
U.SETTINGS_PATH = os.path.join(tmp, "settings.json"); U.LISTS_PATH = os.path.join(tmp, "lists.json")
U.LOG = os.path.join(tmp, "music.log"); U.DATA = tmp
U.NOW_PATH = os.path.join(tmp, "now.txt"); U.CONTROL_PATH = os.path.join(tmp, "control.txt")
U.LAST_PATH = os.path.join(tmp, "last.json"); U.PID_PATH = os.path.join(tmp, "player.pid"); U.HANDOVER_PATH = os.path.join(tmp, "handover")
U.ART_DIR = os.path.join(tmp, "art"); U.LYR_DIR = os.path.join(tmp, "lyrics")
gfx.init_backend(prefer="pil", probe=False)

def fresh(mpv=None):
    s = mc.clean_settings({"music_root": music, "online_yt": False, "online_archive": False, "volume": 60})
    mc.save_settings(U.SETTINGS_PATH, s)
    mpv = mpv or FakeMpv()
    return U.App(None, mpv=mpv, pad=None, now=lambda: 1000.0), mpv

tracks = mc.scan_library(music)
check("co 3 bai thu", len(tracks) == 3)

# 1) dang phat -> write_now ghi last.json
app, mpv = fresh()
app.player.set_queue(tracks, 1); app.player.play_index(1); app.pos = 42.0
app.write_now()
d = json.load(open(U.LAST_PATH, encoding="utf-8"))
check("last.json: hang doi + idx + vi tri", len(d["queue"]) == 3 and d["idx"] == 1 and d["pos"] == 42.0 and d["paused"] is False)
check("now.txt: trang thai play", open(U.NOW_PATH, encoding="utf-8").read().splitlines()[2] == "play")

# 2) app moi (nhu dich vu nen) phat tiep bai gan nhat, nhay toi vi tri cu
app2, mpv2 = fresh()
check("chua co bai nao luc dau", app2.player.current() is None)
check("resume_last thanh cong", app2.resume_last(True))
check("resume: dung bai idx 1", app2.player.idx == 1 and app2.player.current()["path"] == tracks[1]["path"])
check("resume: mpv loadfile dung file", any(c[:2] == ("cmd", "loadfile") and c[2] == tracks[1]["path"] for c in mpv2.calls))
app2.on_mpv({"event": "property-change", "name": "duration", "data": 200.0})
check("resume: seek toi vi tri 42s khi biet thoi luong", ("cmd", "seek", 42.0, "absolute") in mpv2.calls)
app2.on_mpv({"event": "property-change", "name": "duration", "data": 200.0})
check("resume: chi seek mot lan", sum(1 for c in mpv2.calls if c[:2] == ("cmd", "seek")) == 1)

# 3) lenh 'play' tu Dashboard
app3, mpv3 = fresh()
open(U.CONTROL_PATH, "w").write("play\n")
app3.poll_control()
check("lenh play: chua co bai -> phat bai gan nhat", app3.player.current() is not None and not os.path.exists(U.CONTROL_PATH))
app3.paused = True; mpv3.props.pop("pause", None)
open(U.CONTROL_PATH, "w").write("play\n")
app3.poll_control()
check("lenh play: dang tam dung -> phat tiep", mpv3.props.get("pause") is False)
before = len(mpv3.calls)
app3.paused = False
open(U.CONTROL_PATH, "w").write("play\n"); app3.poll_control()
check("lenh play: dang phat -> khong lam gi them", len(mpv3.calls) == before)

# 4) khong co last.json: v1.8.3 phat theo thu tu tu thu muc Music (bai dau tien), khong loi
os.remove(U.LAST_PATH)
app4, _ = fresh()
check("khong co last.json + autoplay: phat tu thu muc Music", app4.resume_last(True) is True)
check("  -> bai dau theo thu tu la 'A - Mot.mp3'", app4.player.current() is not None and app4.player.current()["path"].endswith("A - Mot.mp3"))
if os.path.exists(U.LAST_PATH): os.remove(U.LAST_PATH)   # app4 da tu ghi last.json moi
app4b, _ = fresh()
check("khong co last.json, autoplay=False (giu trang thai): khong tu phat", app4b.resume_last(False) is False)
open(U.LAST_PATH, "w").write("{hong")
app4c, _ = fresh()
check("last.json hong + autoplay: phat tu thu muc Music", app4c.resume_last(True) is True)
check("  -> bai dau theo thu tu la 'A - Mot.mp3'", app4c.player.current() is not None and app4c.player.current()["path"].endswith("A - Mot.mp3"))

# 5) thoat app khi nhac dang phat -> de lai handover, khong xoa now.txt
app5, mpv5 = fresh(FakeMpv(connect=False))
app5.player.set_queue(tracks, 2); app5.player.play_index(2)
app5.run()
check("thoat app dang phat: co file handover", os.path.exists(U.HANDOVER_PATH))
check("thoat app dang phat: last.json duoc ghi", json.load(open(U.LAST_PATH, encoding="utf-8"))["idx"] == 2)
os.remove(U.HANDOVER_PATH)

# 6) thoat app khi khong co bai -> khong handover
app6, _ = fresh(FakeMpv())
app6.run()
check("thoat app khong co bai: khong handover", not os.path.exists(U.HANDOVER_PATH))

# 7) dich vu nen (headless) thoat: khong tao handover, xoa now.txt
app7, _ = fresh(FakeMpv())
app7.headless = True
app7.player.set_queue(tracks, 0); app7.player.play_index(0)
app7.run()
check("dich vu nen thoat: khong tao handover", not os.path.exists(U.HANDOVER_PATH))
check("dich vu nen thoat: now.txt ve none", open(U.NOW_PATH, encoding="utf-8").read().splitlines()[2] == "none")

# 8) khong co bo loc LED khi chay nen
app8, mpv8 = fresh()
app8.player.viz = False
app8.player.apply_settings()
check("nen: lavfi-complex rong (vo=null)", mpv8.props.get("lavfi-complex") == "")

print("\n--- music_bg_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
