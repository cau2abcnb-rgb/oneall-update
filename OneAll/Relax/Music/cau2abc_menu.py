# -*- coding: utf-8 -*-
"""Them vao App cua Nghe nhac (ui.py): Radio, YouTube Music, SoundCloud va giao dien Cau2abc.

Lop nay lay Item / ListScreen tu namespace cua ui.py (self._ui_globals()) de tranh import vong.
Khong sua hanh vi cu: App chi ke thua them lop nay va goi cac ham moi o menu moi.
"""
import cau2abc_radio
import cau2abc_theme
import cau2abc_ytdlp

Cau2abc_MENU_TITLE = "Radio & nhạc mạng"
SOURCE_TITLE = {"ytm": "YouTube Music", "sc": "SoundCloud"}


class Cau2abcMenu:
    def _ui(self):
        return self._ui_globals()

    # ------------------------------------------------ menu Radio & nhac mang
    def cau2abc_label(self):
        return "Radio · YouTube Music · SoundCloud"

    def open_cau2abc_menu(self):
        U = self._ui()
        ok = cau2abc_ytdlp.available()
        items = [
            U["Item"]("Radio", "Đài phát trực tuyến theo quốc gia",
                      act=self.open_radio, icon="speaker"),
            U["Item"]("YouTube Music", "Tìm bài nhạc trên YouTube Music" if ok else "Cần gói yt-dlp (xem README)",
                      act=lambda: self.open_ytdl("ytm"), icon="note"),
            U["Item"]("SoundCloud", "Tìm bài công khai trên SoundCloud" if ok else "Cần gói yt-dlp (xem README)",
                      act=lambda: self.open_ytdl("sc"), icon="arrow"),
        ]
        self.push(U["ListScreen"](Cau2abc_MENU_TITLE, items, hint="A mở · B quay lại"))

    # ------------------------------------------------ radio
    def open_radio(self):
        U = self._ui()
        cs = cau2abc_radio.countries()
        if not cs:
            self.toast("Không có dữ liệu radio")
            return
        items = []
        for c in cs:
            items.append(U["Item"](c["name"], "%d đài" % len(c["stations"]),
                                   act=(lambda cc=c: self.open_radio_country(cc)), icon="speaker"))
        self.push(U["ListScreen"]("Radio", items, hint="A chọn quốc gia · B quay lại"))

    def open_radio_country(self, country):
        self.push(self.track_screen("Radio " + country["name"], country["stations"], empty="Không có đài"))

    # ------------------------------------------------ YouTube Music / SoundCloud
    def open_ytdl(self, kind):
        if not cau2abc_ytdlp.available():
            self.toast("Chưa có gói yt-dlp trong thư mục One All/ytdlp")
            return
        title = SOURCE_TITLE[kind]

        def submit(text):
            q = cau2abc_ytdlp.clean_query(text)
            if not q:
                return
            self.pop()
            self.ytdl_search(kind, q, title)
        self.push_keys("Tìm trên " + title, submit)

    def ytdl_search(self, kind, q, title):
        self.toast("Đang tìm...", 1.5)

        def work():
            return cau2abc_ytdlp.search(kind, q)

        def done(res):
            if isinstance(res, Exception):
                self.toast(str(res)[:70] or "Không tìm được")
                return
            if not res:
                self.toast("Không có kết quả")
                return
            self.push(self.track_screen(title + ": " + q, res))
        self.bg(work, done)

    # ------------------------------------------------ giao dien Cau2abc
    def theme_label(self):
        cur = self.s.get("theme") or ""
        t = cau2abc_theme.find(cur) if cur else None
        return t["name"] if t else "Mặc định"

    def _theme_items(self):
        U = self._ui()
        cur = self.s.get("theme") or ""
        items = [U["Item"]("Mặc định One All", "Giao diện gốc của Nghe nhạc",
                           act=lambda: self.apply_theme(""), icon="star" if cur else "check")]
        for t in cau2abc_theme.load_themes():
            items.append(U["Item"](t["name"], "Nền #%s · nhấn A để dùng" % str(t["bg"]).lstrip("#").upper(),
                                   act=(lambda tid=t["id"]: self.apply_theme(tid)),
                                   icon="check" if cur == t["id"] else "star"))
        return items

    def open_themes(self):
        U = self._ui()
        self.push(U["ListScreen"]("Giao diện Cau2abc", self._theme_items(), hint="A áp dụng · B quay lại"))

    def apply_theme(self, tid):
        t = cau2abc_theme.apply(self._ui_globals(), tid)
        self.s["theme"] = tid if t else ""
        self.save()
        scr = self.screen()
        if getattr(scr, "title", "") == "Giao diện Cau2abc":
            scr.items = self._theme_items()
        self.toast("Giao diện: " + (t["name"] if t else "Mặc định"))
        self.dirty = True
