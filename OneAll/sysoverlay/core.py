# -*- coding: utf-8 -*-
"""Lop he thong (overlay) - phan logic thuan, kiem thu duoc tren may tinh.

Khong ve hinh, khong doc thiet bi that o day. Gom:
- doc su kien joydev (tay cam), 8 byte moi su kien
- nhan to hop phim Select + Start giu du lau
- menu va hanh dong: an/hien app (cung quy tac voi app_manager.cpp), mo One All
- chong vong lap crash (qua nhieu lan khoi dong trong thoi gian ngan thi tat)
- cong tac: chi chay khi co file 'enabled'; file 'disable' hoac giu L1+R1 luc khoi dong = tat
"""
import os, struct, time, json

# ma nut joydev (khop Relax/GiaiTri/pad.py)
BTN_B, BTN_A, BTN_X, BTN_Y = 0, 1, 3, 2
BTN_L1, BTN_R1, BTN_SELECT, BTN_START = 4, 5, 6, 7
BTN_UP, BTN_DOWN, BTN_LEFT, BTN_RIGHT = 11, 12, 13, 14
JS_EVENT = struct.Struct("<IhBB")          # time(u32), value(s16), type(u8), number(u8)
JS_BUTTON = 0x01
COMBO_MS = 600                              # giu Select + Start bao lau thi mo menu
CRASH_WINDOW_S = 600
CRASH_MAX = 3


def parse_js(buf):
    """Tach cac su kien joydev tu bytes. Tra ve [(type, number, value, time)] cho nut bam."""
    out = []
    for off in range(0, len(buf) - JS_EVENT.size + 1, JS_EVENT.size):
        t, value, typ, num = JS_EVENT.unpack_from(buf, off)
        if typ & 0x80:                      # su kien khoi tao (init) - bo qua
            continue
        if typ & JS_BUTTON:
            out.append((num, value, t))
    return out


class ComboDetector:
    """Mo menu khi giu Select + Start du COMBO_MS. Chi bao mot lan cho moi lan giu."""
    def __init__(self, hold_ms=COMBO_MS):
        self.hold = hold_ms / 1000.0
        self.down = {}
        self.fired = False

    def feed(self, btn, value, now):
        if btn in (BTN_SELECT, BTN_START):
            if value:
                self.down.setdefault(btn, now)
            else:
                self.down.pop(btn, None)
                self.fired = False
        if BTN_SELECT in self.down and BTN_START in self.down and not self.fired:
            if now - max(self.down[BTN_SELECT], self.down[BTN_START]) >= self.hold:
                self.fired = True
                return True
        return False


# ---------------------------------------------------------------- an/hien app (cung quy tac C++)
ONE_ALL_HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY_NAME = "hidden_apps.txt"          # cung file voi app_manager.cpp (One All/hidden_apps.txt)


def _registry_path(home=None):
    return os.path.join(home or ONE_ALL_HOME, REGISTRY_NAME)


def _registry_edit(dirpath, add, home=None):
    name = os.path.basename(os.path.normpath(dirpath))
    path = _registry_path(home)
    names = set()
    try:
        with open(path, encoding="utf-8") as f:
            names = {x.strip() for x in f if x.strip()}
    except OSError:
        pass
    names.add(name) if add else names.discard(name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("".join(n + "\n" for n in sorted(names)))
    os.replace(tmp, path)

def hide_app(dirpath, home=None):
    """Them config.json.oneall_hidden. File ẩn cũ con sót lại thi doi ten .bak.N truoc (khong xoa)."""
    visible = os.path.join(dirpath, "config.json")
    hidden = os.path.join(dirpath, "config.json.oneall_hidden")
    if not os.path.exists(visible):
        return False, "Không tìm thấy config.json"
    if os.path.exists(hidden):
        bak, k = hidden + ".bak", 1
        while os.path.exists(bak):
            k += 1
            bak = hidden + ".bak%d" % k
        os.rename(hidden, bak)
    os.rename(visible, hidden)
    _registry_edit(dirpath, True, home)
    return True, "Đã ẩn"


def show_app(dirpath, home=None):
    visible = os.path.join(dirpath, "config.json")
    hidden = os.path.join(dirpath, "config.json.oneall_hidden")
    if not os.path.exists(hidden):
        return False, "Không có file ẩn"
    if os.path.exists(visible):
        return False, "Không khôi phục: config.json đã tồn tại"
    os.rename(hidden, visible)
    _registry_edit(dirpath, False, home)
    return True, "Đã hiện lại"


def list_apps(apps_root):
    """-> [(ten, duong_dan, an_hay_khong)] tu thu muc Apps (chi app co config.json hoac file an)."""
    out = []
    if not os.path.isdir(apps_root):
        return out
    for name in sorted(os.listdir(apps_root)):
        d = os.path.join(apps_root, name)
        if name.startswith(".") or not os.path.isdir(d):
            continue
        vis = os.path.exists(os.path.join(d, "config.json"))
        hid = os.path.exists(os.path.join(d, "config.json.oneall_hidden"))
        if vis or hid:
            out.append((name, d, not vis and hid))
    return out


# ---------------------------------------------------------------- menu
MENU_ITEMS = ["Ẩn / hiện app", "Mở One All", "Đóng menu"]


class Menu:
    """Dieu khien menu bang nut. Tra ve hanh dong de daemon thuc hien."""
    def __init__(self, apps_root):
        self.apps_root = apps_root
        self.open = False
        self.screen = "main"           # main | apps
        self.cursor = 0
        self.apps = []
        self.message = ""

    def show(self):
        self.open, self.screen, self.cursor, self.message = True, "main", 0, ""

    def _items(self):
        if self.screen == "main":
            return MENU_ITEMS
        return ["%s  [%s]" % (n, "ẩn" if h else "hiện") for n, _, h in self.apps] + ["← Quay lại"]

    def handle(self, btn):
        """-> ('close'|'open_one_all'|'toggle', duong_dan) hoac None."""
        if not self.open:
            return None
        items = self._items()
        if btn == BTN_UP:
            self.cursor = max(0, self.cursor - 1)
        elif btn == BTN_DOWN:
            self.cursor = min(len(items) - 1, self.cursor + 1)
        elif btn == BTN_B:
            if self.screen == "apps":
                self.screen, self.cursor = "main", 0
            else:
                self.open = False
                return ("close", None)
        elif btn == BTN_A:
            if self.screen == "main":
                if self.cursor == 0:
                    self.apps, self.screen, self.cursor = list_apps(self.apps_root), "apps", 0
                elif self.cursor == 1:
                    self.open = False
                    return ("open_one_all", None)
                else:
                    self.open = False
                    return ("close", None)
            else:
                if self.cursor >= len(self.apps):
                    self.screen, self.cursor = "main", 0
                else:
                    name, d, hidden = self.apps[self.cursor]
                    ok, msg = (show_app(d) if hidden else hide_app(d))
                    self.message = msg
                    self.apps = list_apps(self.apps_root)
                    return ("toggle", d) if ok else None
        return None

    def view(self):
        return {"screen": self.screen, "cursor": self.cursor, "items": self._items(), "message": self.message}


# ---------------------------------------------------------------- cong tac + chong crash
def enabled(state_dir):
    return os.path.exists(os.path.join(state_dir, "enabled")) and not os.path.exists(os.path.join(state_dir, "disable"))


class CrashBreaker:
    """Luu thoi diem khoi dong gan day. Qua CRASH_MAX lan trong CRASH_WINDOW_S thi tu tat (can bat lai bang tay)."""
    def __init__(self, path):
        self.path = path

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return [float(x) for x in json.load(f)]
        except Exception:
            return []

    def record_start(self, now):
        times = [t for t in self._load() if now - t < CRASH_WINDOW_S] + [now]
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(times, f)
        os.replace(tmp, self.path)
        return len(times) <= CRASH_MAX

    def tripped(self, now):
        return len([t for t in self._load() if now - t < CRASH_WINDOW_S]) > CRASH_MAX
