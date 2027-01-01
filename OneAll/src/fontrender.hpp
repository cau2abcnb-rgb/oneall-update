#pragma once
// Vẽ chữ UTF-8 bằng stb_truetype (public domain): không cần SDL2_ttf/freetype trên máy.
#include <SDL.h>
#include <string>
#include <vector>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <algorithm>
#ifdef __GNUC__
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#pragma GCC diagnostic ignored "-Wsign-compare"
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wmissing-field-initializers"
#pragma GCC diagnostic ignored "-Wpedantic"
#endif
#ifdef ONEALL_STB_IMPL
#define STB_TRUETYPE_IMPLEMENTATION
#endif
#include "third_party/stb_truetype.h"
#ifdef __GNUC__
#pragma GCC diagnostic pop
#endif
namespace oneall {
class FontFace {
 public:
  bool load(const std::string& path, float px) {
    std::FILE* f = std::fopen(path.c_str(), "rb"); if (!f) return false;
    std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::fseek(f, 0, SEEK_SET);
    if (n <= 0 || n > 32 * 1024 * 1024) { std::fclose(f); return false; }
    data_.resize((size_t)n);
    if (std::fread(data_.data(), 1, (size_t)n, f) != (size_t)n) { std::fclose(f); data_.clear(); return false; }
    std::fclose(f);
    if (!stbtt_InitFont(&info_, data_.data(), stbtt_GetFontOffsetForIndex(data_.data(), 0))) { data_.clear(); return false; }
    scale_ = stbtt_ScaleForMappingEmToPixels(&info_, px);
    int a, d, g; stbtt_GetFontVMetrics(&info_, &a, &d, &g);
    ascent_ = (int)std::lround(a * scale_); descent_ = (int)std::lround(d * scale_);
    return true;
  }
  bool ok() const { return !data_.empty(); }
  bool has(int cp) const { return ok() && stbtt_FindGlyphIndex(&info_, cp) != 0; }
  // px > 0: do/ve o dung co chu px (khong phu thuoc co chu luc nap); px = 0: co chu luc nap
  int width(const std::string& utf8, float px = 0) const { if (!ok()) return 0; float sc = scaleFor(px); float w = 0; for (int cp : decode(utf8)) w += advance(cp, sc); return (int)std::ceil(w); }
  void copyFrom(const FontFace& o, float px) { data_ = o.data_; if (!data_.empty()) { stbtt_InitFont(&info_, data_.data(), stbtt_GetFontOffsetForIndex(data_.data(), 0)); scale_ = stbtt_ScaleForMappingEmToPixels(&info_, px); int a,d,g; stbtt_GetFontVMetrics(&info_, &a,&d,&g); ascent_=(int)std::lround(a*scale_); descent_=(int)std::lround(d*scale_);} }
  // Trả về surface ARGB32 (caller SDL_FreeSurface) hoặc nullptr.
  SDL_Surface* render(const std::string& utf8, SDL_Color c, float px = 0) const {
    if (!ok() || utf8.empty()) return nullptr;
    const float scale_ = scaleFor(px);
    int ascent_ = 0, descent_ = 0; { int a, d, g; stbtt_GetFontVMetrics(&info_, &a, &d, &g); ascent_ = (int)std::lround(a * scale_); descent_ = (int)std::lround(d * scale_); }
    std::vector<int> cps = decode(utf8);
    float penX = 0; for (int cp : cps) penX += advance(cp, scale_);
    int w = (int)std::ceil(penX) + 4, h = ascent_ - descent_ + 4;
    if (w <= 0 || h <= 0 || w > 4096) return nullptr;
    std::vector<unsigned char> a((size_t)w * h, 0);
    float x = 1;
    for (size_t i = 0; i < cps.size(); ++i) {
      int cp = cps[i]; int gi = stbtt_FindGlyphIndex(&info_, cp);
      int x0, y0, x1, y1; float fx = x - std::floor(x);
      stbtt_GetGlyphBitmapBoxSubpixel(&info_, gi, scale_, scale_, fx, 0, &x0, &y0, &x1, &y1);
      int gw = x1 - x0, gh = y1 - y0;
      if (gw > 0 && gh > 0 && gw < 512 && gh < 512) {
        std::vector<unsigned char> bmp((size_t)gw * gh, 0);
        stbtt_MakeGlyphBitmapSubpixel(&info_, bmp.data(), gw, gh, gw, scale_, scale_, fx, 0, gi);
        int ox = (int)std::floor(x) + x0, oy = 2 + ascent_ + y0;
        for (int yy = 0; yy < gh; ++yy) for (int xx = 0; xx < gw; ++xx) {
          int px = ox + xx, py = oy + yy; if (px < 0 || py < 0 || px >= w || py >= h) continue;
          unsigned char& dst = a[(size_t)py * w + px]; dst = (unsigned char)std::min(255, dst + bmp[(size_t)yy * gw + xx]);
        }
      }
      x += advance(cp, scale_);
    }
    SDL_Surface* s = SDL_CreateRGBSurfaceWithFormat(0, w, h, 32, SDL_PIXELFORMAT_ARGB8888); if (!s) return nullptr;
    SDL_LockSurface(s);
    for (int yy = 0; yy < h; ++yy) {
      Uint32* row = (Uint32*)((Uint8*)s->pixels + yy * s->pitch);
      for (int xx = 0; xx < w; ++xx) { unsigned al = a[(size_t)yy * w + xx] * c.a / 255; row[xx] = (al << 24) | ((Uint32)c.r << 16) | ((Uint32)c.g << 8) | c.b; }
    }
    SDL_UnlockSurface(s);
    return s;
  }
 private:
  float scaleFor(float px) const { return px > 0 ? stbtt_ScaleForMappingEmToPixels(&info_, px) : scale_; }
  float advance(int cp, float sc) const { int adv = 0, lsb = 0; stbtt_GetCodepointHMetrics(&info_, cp, &adv, &lsb); return adv * sc; }
  static std::vector<int> decode(const std::string& s) {
    std::vector<int> out; size_t i = 0;
    while (i < s.size()) {
      unsigned char c = (unsigned char)s[i]; int cp = 0x3F, len = 1;
      if (c < 0x80) cp = c;
      else if ((c >> 5) == 6 && i + 1 < s.size()) { cp = ((c & 0x1F) << 6) | (s[i+1] & 0x3F); len = 2; }
      else if ((c >> 4) == 14 && i + 2 < s.size()) { cp = ((c & 0x0F) << 12) | ((s[i+1] & 0x3F) << 6) | (s[i+2] & 0x3F); len = 3; }
      else if ((c >> 3) == 30 && i + 3 < s.size()) { cp = ((c & 0x07) << 18) | ((s[i+1] & 0x3F) << 12) | ((s[i+2] & 0x3F) << 6) | (s[i+3] & 0x3F); len = 4; }
      if (cp >= 32) out.push_back(cp);
      i += len;
    }
    return out;
  }
  std::vector<unsigned char> data_; mutable stbtt_fontinfo info_{}; float scale_{1}; int ascent_{0}, descent_{0};
};
}
