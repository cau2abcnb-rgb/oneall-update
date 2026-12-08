# -*- coding: utf-8 -*-
"""Tien trinh nen cua lop he thong. Logic o core.py. Ve overlay la 'renderer' cam vao (xem ghi chu cuoi file)."""
import os, sys, time, json, select, logging

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core as C

LOG = os.path.join(HERE, "sysoverlay.log")
DEFAULT_DEV = "/dev/input/js0"


class NullRenderer:
    """Chua ve gi. Dung de chay thu logic. Ban that se thay bang bo ve dung SDL cua firmware."""
    def show(self, view):
        logging.info("menu: %s", json.dumps(view, ensure_ascii=False))

    def hide(self):
        logging.info("menu dong")


class Overlay:
    def __init__(self, apps_root, renderer=None, on_one_all=None, now=time.time):
        self.menu = C.Menu(apps_root)
        self.combo = C.ComboDetector()
        self.r = renderer or NullRenderer()
        self.on_one_all = on_one_all or (lambda: logging.info("mo One All"))
        self.now = now

    def step(self, events, t=None):
        """events: [(nut, gia_tri, thoi_diem)]. Tra ve danh sach hanh dong da lam."""
        acts = []
        for btn, val, ts in events:
            t_ev = ts if t is None else t
            if self.menu.open:
                if val == 1:                              # chi nhan luc nhan xuong
                    res = self.menu.handle(btn)
                    if res:
                        acts.append(res)
                        if res[0] in ("close", "open_one_all"):
                            self.r.hide()
                            if res[0] == "open_one_all":
                                self.on_one_all()
                        else:
                            logging.info("doi trang thai app: %s", res[1])
                    if self.menu.open:
                        self.r.show(self.menu.view())
                continue
            if self.combo.feed(btn, val, t_ev):
                self.menu.show()
                self.r.show(self.menu.view())
                acts.append(("open", None))
        return acts


def run(dev=DEFAULT_DEV, state_dir=HERE, apps_root="/mnt/SDCARD/Apps", renderer=None, once=False):
    logging.basicConfig(filename=LOG, level=logging.INFO, format="%(asctime)s %(message)s")
    now = time.time()
    breaker = C.CrashBreaker(os.path.join(state_dir, "starts.json"))
    if not C.enabled(state_dir):
        logging.info("tat: chua bat (thieu file 'enabled')")
        return 0
    if breaker.tripped(now) or not breaker.record_start(now):
        logging.info("tat: khoi dong qua nhieu lan trong %d giay; xoa starts.json de bat lai", C.CRASH_WINDOW_S)
        return 4
    try:
        fd = os.open(dev, os.O_RDONLY | os.O_NONBLOCK)
    except OSError as e:
        logging.info("khong mo duoc %s: %s", dev, e)
        return 2
    ov = Overlay(apps_root, renderer)
    buf = b""
    try:
        while True:
            r, _, _ = select.select([fd], [], [], 0.05)
            if fd in r:
                try:
                    buf += os.read(fd, 64 * 8)
                except BlockingIOError:
                    pass
                n = len(buf) - len(buf) % C.JS_EVENT.size
                evs = [(num, val, t) for num, val, t in C.parse_js(buf[:n])]
                buf = buf[n:]
                ov.step(evs, t=time.time())
            if once:
                break
    finally:
        os.close(fd)
    return 0


# Ghi chu: de ve overlay len man hinh firmware can mot bo ve dung framebuffer/SDL cua firmware.
# Tren Brick chua co moi truong de kiem chung dieu nay, nen renderer ban that duoc viet o buoc sau,
# sau khi thu tren may. Cho den luc do chi co NullRenderer (chi ghi log).

if __name__ == "__main__":
    sys.exit(run())
