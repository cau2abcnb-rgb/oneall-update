# -*- coding: utf-8 -*-
"""App 'Doc truyen' trong Thu gian: dung chung bo ve, ban phim, mpv cua Giai tri."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.normpath(os.path.join(HERE, "..", "GiaiTri"))]
import ui, truyen, comics, skin, nghe
truyen.Row, truyen.Menu, truyen.Keyboard = ui.Row, ui.Menu, ui.Keyboard
truyen.COL = ui.COL


class App(nghe.Listen, skin.Glass, comics.Comics, truyen.Screens, ui.App):
    def kh_warmup(self, pause=1.0):      # khong tai ngam phim
        pass

    def run_intro(self):                 # bo intro, chi mo tay cam
        self.pad.open()


if __name__ == "__main__":
    ui.App = App
    ui.main()
