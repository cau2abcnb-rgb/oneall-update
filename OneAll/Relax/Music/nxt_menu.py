# -*- coding: utf-8 -*-
"""Them vao App cua Nghe nhac (ui.py): Radio, YouTube Music, SoundCloud va giao dien NXT.

Lop nay lay Item / ListScreen tu namespace cua ui.py (self._ui_globals()) de tranh import vong.
Khong sua hanh vi cu: App chi ke thua them lop nay va goi cac ham moi o menu moi.
"""
import nxt_radio
import nxt_theme
import nxt_ytdlp

NXT_MENU_TITLE = "Radio & nhạc mạng"
SOURCE_TITLE = {"ytm": "YouTube Music", "sc": "SoundCloud"}


class NxtMenu:
    def _ui(self):
        return self._ui_globals()

    # ------------------------------------------------ menu Radio & nhac mang
    def nxt_label(self):
        return "Radio · YouTube Music · SoundCloud"

    def open_nxt_menu(self):
        U = self._ui()
        ok = nxt_ytdlp.available()
        items = [
            U["Item"]("Radio", "Đài phát trực tuyến theo quốc gia",
                      act=self.open_radio, icon="speaker"),
            U["Item"]("YouTube Music", "Tìm bài nhạc trên YouTube Music" if ok else "Cần gói yt-dlp (xem README)",
                      act=lambda: self.open_ytdl("ytm"), icon="note"),
            U["Item"]("SoundCloud", "Tìm bài công khai trên SoundCloud" if ok else "Cần gói yt-dlp (xem README)",
                      act=lambda: self.open_ytdl("sc"), icon="arrow"),
        ]
        self.push(U["ListScreen"](NXT_MENU_TITLE, items, hint="A mở · B quay lại"))

    # ------------------------------------------------ radio
    def open_radio(self):
        U = self._ui()
        cs = nxt_radio.countries()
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
        if not nxt_ytdlp.available():
            self.toast("Chưa có gói yt-dlp trong thư mục One All/ytdlp")
            return
        title = SOURCE_TITLE[kind]

        def submit(text):
            q = nxt_ytdlp.clean_query(text)
            if not q:
                return
            self.pop()
            self.ytdl_search(kind, q, title)
        self.push_keys("Tìm trên " + title, submit)

    def ytdl_search(self, kind, q, title):
        self.toast("Đang tìm...", 1.5)

        def work():
            return nxt_ytdlp.search(kind, q)

        def done(res):
            if isinstance(res, Exception):
                self.toast(str(res)[:70] or "Không tìm được")
                return
            if not res:
                self.toast("Không có kết quả")
                return
            self.push(self.track_screen(title + ": " + q, res))
        self.bg(work, done)

    # ------------------------------------------------ giao dien NXT
    def theme_label(self):
        cur = self.s.get("theme") or ""
        t = nxt_theme.find(cur) if cur else None
        return t["name"] if t else "Mặc định"

    def _theme_items(self):
        U = self._ui()
        cur = self.s.get("theme") or ""
        items = [U["Item"]("Mặc định One All", "Giao diện gốc của Nghe nhạc",
                           act=lambda: self.apply_theme(""), icon="star" if cur else "check")]
        for t in nxt_theme.load_themes():
            items.append(U["Item"](t["name"], "Nền #%s · nhấn A để dùng" % str(t["bg"]).lstrip("#").upper(),
                                   act=(lambda tid=t["id"]: self.apply_theme(tid)),
                                   icon="check" if cur == t["id"] else "star"))
        return items

    def open_themes(self):
        U = self._ui()
        self.push(U["ListScreen"]("Giao diện NXT", self._theme_items(), hint="A áp dụng · B quay lại"))

    def apply_theme(self, tid):
        t = nxt_theme.apply(self._ui_globals(), tid)
        self.s["theme"] = tid if t else ""
        self.save()
        scr = self.screen()
        if getattr(scr, "title", "") == "Giao diện NXT":
            scr.items = self._theme_items()
        self.toast("Giao diện: " + (t["name"] if t else "Mặc định"))
        self.dirty = True
