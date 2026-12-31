"""Giao dien kieu iOS 26 (chuyen tu Doc truyen): nen chuyen mau, the kinh mo bo tron, thanh nut noi."""
import sdl2

_bg = {}
WHITE = (255, 255, 255)


def rgb(c):
    return (c.r, c.g, c.b) if hasattr(c, "r") else tuple(c[:3])


def _fill(rd, x, y, w, h, c, a):
    sdl2.SDL_SetRenderDrawColor(rd, c[0], c[1], c[2], a)
    sdl2.SDL_RenderFillRect(rd, sdl2.SDL_Rect(x, y, w, h))


def panel(renderer, x, y, w, h, r, color, alpha=255, rim=0):
    """Chu nhat bo tron, khu rang cua o bon goc, them vien sang mong."""
    rd = renderer.sdlrenderer
    x, y, w, h = int(x), int(y), int(w), int(h)
    r = int(min(r, w // 2, h // 2))
    c = rgb(color)
    sdl2.SDL_SetRenderDrawBlendMode(rd, sdl2.SDL_BLENDMODE_BLEND)
    _fill(rd, x, y + r, w, h - 2 * r, c, alpha)
    for i in range(r):
        dx = r - (r * r - (r - i - 0.5) ** 2) ** 0.5
        n, frac = int(dx), dx - int(dx)
        edge = int(alpha * (1 - frac))
        for yy in (y + i, y + h - 1 - i):
            _fill(rd, x + n + 1, yy, w - 2 * n - 2, 1, c, alpha)
            _fill(rd, x + n, yy, 1, 1, c, edge)
            _fill(rd, x + w - 1 - n, yy, 1, 1, c, edge)
    if rim:
        _fill(rd, x + r, y, w - 2 * r, 1, WHITE, rim)


def light(color):
    return sum(rgb(color)) > 380


def glass(renderer, x, y, w, h, r, bg, strong=False):
    a = (215 if strong else 165) if light(bg) else (46 if strong else 24)
    panel(renderer, x, y, w, h, r, WHITE, a, 190 if light(bg) else 55)


def wallpaper(renderer, bg, accent):
    """Nen chuyen mau co vai quang mau; ve nho roi phong to, luu lai."""
    base, acc = rgb(bg), rgb(accent)
    key = (base, acc)
    if key not in _bg:
        sw, sh = 64, 48
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, sw, sh, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
        glows = ((8, 4, 34, acc), (60, 14, 30, (175, 82, 222)), (40, 50, 36, (48, 176, 199)))
        for y in range(sh):
            for x in range(sw):
                c = list(base)
                for gx, gy, rad, col in glows:
                    a = max(0.0, 1 - ((x - gx) ** 2 + (y - gy) ** 2) ** 0.5 / rad) * 0.34
                    c = [c[i] + (col[i] - c[i]) * a for i in range(3)]
                sdl2.SDL_FillRect(surf, sdl2.SDL_Rect(x, y, 1, 1),
                                  sdl2.SDL_MapRGB(surf.contents.format, int(c[0]), int(c[1]), int(c[2])))
        sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b"1")
        _bg[key] = sdl2.SDL_CreateTextureFromSurface(renderer.sdlrenderer, surf)
        sdl2.SDL_FreeSurface(surf)
    sdl2.SDL_RenderCopy(renderer.sdlrenderer, _bg[key], None, None)


def text(renderer, render_text, s, font, color, x, y, anchor="l", max_w=None):
    tex, w, h = render_text(s, font, color)
    if not tex:
        return 0
    dw = min(w, max_w) if max_w else w
    x = x - dw if anchor == "r" else x - dw // 2 if anchor == "c" else x
    sdl2.SDL_RenderCopy(renderer.sdlrenderer, tex, sdl2.SDL_Rect(0, 0, dw, h), sdl2.SDL_Rect(int(x), int(y), dw, h))
    sdl2.SDL_DestroyTexture(tex)
    return dw


def bar(renderer, render_text, s, font, theme, width, height):
    """Thanh goi y noi o day man hinh."""
    tex, w, h = render_text(s, font, theme["text"])
    if not tex:
        return
    w = min(w, width - 60)
    bw, x, y = w + 40, (width - w - 40) // 2, height - 52
    panel(renderer, x, y, bw, 40, 20, theme["header"], 230, 70)
    sdl2.SDL_RenderCopy(renderer.sdlrenderer, tex, sdl2.SDL_Rect(0, 0, w, h), sdl2.SDL_Rect(x + 20, y + (40 - h) // 2, w, h))
    sdl2.SDL_DestroyTexture(tex)
