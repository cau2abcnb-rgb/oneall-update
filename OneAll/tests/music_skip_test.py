# Kiểm thử v1.8.3: bài không phát được (link hết hạn / mất mạng) phải được bỏ qua, không làm dịch vụ nhạc thoát.
# Chạy: python3 tests/music_skip_test.py   (từ thư mục OneAll/)
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "Music"))
import player as P

class FakeMpv:
    def __init__(self): self.loaded = []; self.props = {}
    def set(self, k, v): self.props[k] = v
    def cmd(self, name, *a):
        if name == "loadfile": self.loaded.append(a[0])

SETTINGS = {"volume": 50, "speed": 1.0, "repeat": "all", "shuffle": False, "eq": "phang",
            "led_density": "vua", "led_palette": "xanh"}
fails = passes = 0
def ck(c, msg):
    global fails, passes
    if c: passes += 1
    else:
        fails += 1; print("FAIL:", msg)

def make(bad_ids, n=5, repeat="all"):
    bad = set()                       # bài 0 luôn phát được lúc khởi tạo; các bài lỗi được thêm sau đó
    def resolver(vid):
        if vid in bad: raise RuntimeError("khong co URL phat")
        return {"url": "http://x/" + vid, "ua": None}
    s = dict(SETTINGS, repeat=repeat)
    p = P.Player(FakeMpv(), s, resolver=resolver)
    p.set_queue([{"id": "t%d" % i, "src": "yt", "title": "T%d" % i} for i in range(n)], 0)
    p.play_index(0)
    bad.update(bad_ids)
    return p

# 1) next gặp bài lỗi ở giữa: không ném lỗi, bỏ qua sang bài kế tiếp đang phát được
p = make({"t1"})
try:
    ok = p.play_next(); raised = False
except Exception:
    raised = True; ok = False
ck(not raised, "play_next không được ném lỗi ra ngoài")
ck(ok and p.idx == 2, "play_next bỏ qua bài lỗi t1 và sang t2 (idx=%r)" % p.idx)
ck(p.skipped and p.skipped[0][0] == 1, "ghi nhận bài bị bỏ qua")

# 2) toàn bộ bài còn lại lỗi (kể cả khi vòng lại về bài đầu): dừng êm, không lặp vô hạn
p = make({"t1", "t2", "t3", "t4", "t0"})
r = p.play_next()
ck(r is False and p.stopped is True, "toàn bộ bài lỗi thì dừng êm (stopped)")

# 3) prev gặp bài lỗi: lùi sang bài trước đó phát được
p = make({"t1"}); p.idx = 2
ck(p.play_prev() is True and p.idx == 0, "prev bỏ qua bài lỗi t1 và lùi về t0")

# 4) repeat=one với bài lỗi: không lặp vô hạn
p = make({"t0"}, repeat="one")
r = p.play_next()
ck(r is False and p.stopped, "repeat=one + bài lỗi thì dừng, không lặp vô hạn")

# 5) bài đầu hết hạn nhưng bài sau phát được -> play_next từ bài đầu tới bài 1
p = make({"t1"})
p.idx = 0
ck(p.play_next() is True and p.idx == 2, "bỏ qua bài lỗi giữa hàng đợi")

# 6) đường bình thường không đổi
p = make(set())
ck(p.play_next() is True and p.idx == 1 and not p.skipped, "phát tiếp bình thường (không có bài lỗi)")
ck(p.play_prev() is True and p.idx == 0, "lùi bình thường")

print("--- music_skip_test: %d đạt, %d lỗi" % (passes, fails))
sys.exit(1 if fails else 0)
