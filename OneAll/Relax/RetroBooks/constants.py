import os
import sys

# Add local bundled vendor
VENDOR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
if os.path.exists(VENDOR_PATH):
    sys.path.insert(0, VENDOR_PATH)

if os.path.exists("/usr/trimui/lib"):
    os.environ["PYSDL2_DLL_PATH"] = "/usr/trimui/lib"

try:
    import sdl2
    import sdl2.ext
    def make_ext_color(r, g, b, a=255):
        return sdl2.ext.Color(r, g, b, a)
    def make_sdl_color(r, g, b, a=255):
        return sdl2.SDL_Color(r, g, b, a)
except Exception:
    class DummyColor:
        def __init__(self, r, g, b, a=255):
            self.r, self.g, self.b, self.a = r, g, b, a
    def make_ext_color(r, g, b, a=255):
        return DummyColor(r, g, b, a)
    def make_sdl_color(r, g, b, a=255):
        return DummyColor(r, g, b, a)

# Resolution & Hardware Dimensions
SCREEN_W = 1024
SCREEN_H = 768

# State Definitions
STATE_BROWSE = 0
STATE_READER = 1
STATE_TOC = 2
STATE_QUIT_CONFIRM = 3
STATE_IMAGE_VIEW = 4
STATE_ABOUT = 5

# Supported Book Extensions
VALID_EXTS = ['.txt', '.md', '.log', '.csv', '.json', '.epub', '.fb2', '.mobi', '.azw', '.azw3']
VALID_EXTS_SET = set(VALID_EXTS)

# Reader Themes
THEMES = [  # 4 bo mau kieu iOS cua Doc truyen
    {"name": "Tối", "bg": make_ext_color(10, 10, 14), "text": make_sdl_color(245, 245, 247, 255), "header": make_ext_color(44, 44, 48), "sel": make_ext_color(10, 132, 255)},
    {"name": "Sáng", "bg": make_ext_color(238, 238, 244), "text": make_sdl_color(28, 28, 30, 255), "header": make_ext_color(255, 255, 255), "sel": make_ext_color(0, 112, 235)},
    {"name": "Giấy", "bg": make_ext_color(242, 232, 208), "text": make_sdl_color(58, 44, 30, 255), "header": make_ext_color(250, 242, 222), "sel": make_ext_color(168, 90, 28)},
    {"name": "Xanh đêm", "bg": make_ext_color(10, 28, 48), "text": make_sdl_color(236, 242, 248, 255), "header": make_ext_color(26, 58, 88), "sel": make_ext_color(100, 210, 255)},
]

# Library-only palette
LIBRARY_THEMES = [
    {"bg": make_ext_color(10, 10, 14), "header": make_ext_color(44, 44, 48), "divider": make_ext_color(164, 164, 172), "text": make_sdl_color(245, 245, 247, 255), "secondary": make_sdl_color(164, 164, 172, 255),
     "accent": make_ext_color(10, 132, 255), "sel_border": make_ext_color(10, 132, 255), "sel_bg": make_ext_color(10, 132, 255), "sel_text": make_sdl_color(255, 255, 255, 255), "sel_sec": make_sdl_color(255, 255, 255, 255)},
    {"bg": make_ext_color(238, 238, 244), "header": make_ext_color(255, 255, 255), "divider": make_ext_color(108, 108, 114), "text": make_sdl_color(28, 28, 30, 255), "secondary": make_sdl_color(108, 108, 114, 255),
     "accent": make_ext_color(0, 112, 235), "sel_border": make_ext_color(0, 112, 235), "sel_bg": make_ext_color(0, 112, 235), "sel_text": make_sdl_color(255, 255, 255, 255), "sel_sec": make_sdl_color(255, 255, 255, 255)},
    {"bg": make_ext_color(242, 232, 208), "header": make_ext_color(250, 242, 222), "divider": make_ext_color(122, 102, 78), "text": make_sdl_color(58, 44, 30, 255), "secondary": make_sdl_color(122, 102, 78, 255),
     "accent": make_ext_color(168, 90, 28), "sel_border": make_ext_color(168, 90, 28), "sel_bg": make_ext_color(168, 90, 28), "sel_text": make_sdl_color(255, 250, 240, 255), "sel_sec": make_sdl_color(255, 250, 240, 255)},
    {"bg": make_ext_color(10, 28, 48), "header": make_ext_color(26, 58, 88), "divider": make_ext_color(160, 188, 212), "text": make_sdl_color(236, 242, 248, 255), "secondary": make_sdl_color(160, 188, 212, 255),
     "accent": make_ext_color(100, 210, 255), "sel_border": make_ext_color(100, 210, 255), "sel_bg": make_ext_color(100, 210, 255), "sel_text": make_sdl_color(6, 28, 46, 255), "sel_sec": make_sdl_color(6, 28, 46, 255)},
]

def get_book_display_metadata(filename):
    """Derive library label from a filename without changing the real path."""
    stem = os.path.splitext(filename)[0]
    return stem.strip(), ""

