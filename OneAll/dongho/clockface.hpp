// Vẽ mặt đồng hồ chờ, dùng chung cho One All và dongho (menu máy).
// Hình nền: 0 đen, 1 đêm sao, 2 hoàng hôn, 3+ ảnh trong <thẻ SD>/Pictures. Kiểu: 0 số to, 1 kim, 2 xếp dọc, 3 chấm LED.
#pragma once
#include "../src/imagefile.hpp"
#include "../src/third_party/stb_truetype.h"
#include "weathericon.hpp"
#include <dirent.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sys/stat.h>
#include <ctime>
#include <string>
#include <strings.h>
#include <vector>
namespace clk {
const int kStyles = 4;
struct Face {
  std::vector<std::string> pics;
  std::string loaded; oneall::Image img;
  uint32_t* px = nullptr; int W = 1024, H = 768;
  void scan(const std::string& sd) {
    pics.clear(); loaded.clear();
    std::string dir = sd + "/Pictures";
    if (DIR* d = opendir(dir.c_str())) {
      while (dirent* e = readdir(d)) {
        std::string n = e->d_name; size_t k = n.rfind('.');
        if (n[0] == '.' || k == std::string::npos) continue;
        const char* x = n.c_str() + k;
        if (!strcasecmp(x, ".jpg") || !strcasecmp(x, ".jpeg") || !strcasecmp(x, ".png")) pics.push_back(dir + "/" + n);
      }
      closedir(d);
    }
    std::sort(pics.begin(), pics.end());
  }
  int backgrounds() const { return 3 + static_cast<int>(pics.size()); }
  std::vector<unsigned char> ttf; stbtt_fontinfo font{}; bool hasFont = false;
  void loadFont(const std::string& path) {
    if (hasFont) return;
    FILE* f = std::fopen(path.c_str(), "rb"); if (!f) return;
    unsigned char b[65536]; size_t n; ttf.clear();
    while ((n = std::fread(b, 1, sizeof b, f)) > 0) ttf.insert(ttf.end(), b, b + n);
    std::fclose(f);
    hasFont = !ttf.empty() && stbtt_InitFont(&font, ttf.data(), 0);
  }
  static int next(const char*& s) {                       // giải UTF-8
    unsigned char c = *s++; int n = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC0 ? 1 : 0, v = n ? c & (0x3F >> n) : c;
    while (n-- && *s) v = v << 6 | (*s++ & 0x3F);
    return v;
  }
  // Chữ căn giữa tại cx, chân chữ tại base, màu bạc chuyển sắc từ top xuống bot; gap = giãn chữ
  void write(const char* str, int cx, int base, float size, int gap, int top, int bot) {
    if (!hasFont) return;
    float sc = stbtt_ScaleForPixelHeight(&font, size);
    double width = -gap;
    for (const char* s = str; *s;) { int a, l; stbtt_GetCodepointHMetrics(&font, next(s), &a, &l); width += a * sc + gap; }
    double x = cx - width / 2;
    for (const char* s = str; *s;) {
      int cp = next(s), a, l, w, hh, ox, oy;
      stbtt_GetCodepointHMetrics(&font, cp, &a, &l);
      if (unsigned char* g = stbtt_GetCodepointBitmap(&font, sc, sc, cp, &w, &hh, &ox, &oy)) {
        for (int j = 0; j < hh; j++) {
          int py = base + oy + j; if (py < 0 || py >= H) continue;
          double k = std::min(1.0, std::max(0.0, (py - (base - size * 0.6)) / (size * 0.6)));
          int v = static_cast<int>(top + (bot - top) * k);
          for (int i = 0; i < w; i++) {
            int qx = static_cast<int>(x) + ox + i, al = g[j * w + i]; if (!al || qx < 0 || qx >= W) continue;
            uint32_t& d = px[static_cast<size_t>(py) * W + qx];
            int r = (d >> 16 & 255), gg = (d >> 8 & 255), bb = d & 255;
            d = 0xFF000000u | ((r + (v - r) * al / 255) << 16) | ((gg + (v - gg) * al / 255) << 8) | (bb + (v + 4 - bb) * al / 255);
          }
        }
        stbtt_FreeBitmap(g, nullptr);
      }
      x += a * sc + gap;
    }
  }
  void rect(int x, int y, int w, int h, uint32_t c) {
    for (int j = std::max(y, 0); j < y + h && j < H; j++)
      for (int i = std::max(x, 0); i < x + w && i < W; i++) px[static_cast<size_t>(j) * W + i] = 0xFF000000u | c;
  }
  void line(double x0, double y0, double x1, double y1, int t, uint32_t c) {
    int n = static_cast<int>(std::max(std::fabs(x1 - x0), std::fabs(y1 - y0))) + 1;
    for (int i = 0; i <= n; i++) rect(static_cast<int>(x0 + (x1 - x0) * i / n) - t / 2, static_cast<int>(y0 + (y1 - y0) * i / n) - t / 2, t, t, c);
  }
  void digit(int d, int x, int y, int w, int h, int t, uint32_t c) {   // 7 đoạn
    static const uint8_t seg[10] = {0x3F,0x06,0x5B,0x4F,0x66,0x6D,0x7D,0x07,0x7F,0x6F};
    int s = seg[d], m = y + h / 2;
    if (s & 1) rect(x + t, y, w - 2 * t, t, c);
    if (s & 2) rect(x + w - t, y + t, t, h / 2 - t, c);
    if (s & 4) rect(x + w - t, m, t, h / 2 - t, c);
    if (s & 8) rect(x + t, y + h - t, w - 2 * t, t, c);
    if (s & 16) rect(x, m, t, h / 2 - t, c);
    if (s & 32) rect(x, y + t, t, h / 2 - t, c);
    if (s & 64) rect(x + t, m - t / 2, w - 2 * t, t, c);
  }
  void dots(int d, int x, int y, int step, uint32_t c) {               // số chấm 5x7
    static const uint8_t f[10][7] = {{14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{31,2,4,2,1,17,14},{2,6,10,18,31,2,2},
      {31,16,30,1,1,17,14},{6,8,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},{14,17,17,15,1,2,12}};
    for (int r = 0; r < 7; r++) for (int k = 0; k < 5; k++) if (f[d][r] >> (4 - k) & 1) rect(x + k * step, y + r * step, step - 6, step - 6, c);
  }
  std::string app = "..";                 // thư mục One All
  static bool num(const char* j, const char* sec, const char* key, int idx, double& v) {
    const char* p = j ? std::strstr(j, sec) : nullptr; if (p) p = std::strstr(p, key); if (!p) return false;
    p += std::strlen(key); if (*p == '[') ++p;
    while (idx-- > 0) { p = std::strchr(p, ','); if (!p) return false; ++p; }
    char* end; v = std::strtod(p, &end); return end != p;
  }
  // Icon thời tiết động: draw() ghi chỗ đặt và giữ lại nền tĩnh, animate() vẽ từng khung hình lên đó.
  struct Icon { int left, top, size, code; bool night; int x, y, w, h; std::vector<uint32_t> under; };
  std::vector<Icon> icons;
  void icon(int cx, int cy, int size, int code, bool night) {
    Icon k{cx - size / 2, cy - size / 2, size, code, night, 0, 0, 0, 0, {}};
    k.x = std::max(k.left, 0); k.y = std::max(k.top, 0);
    k.w = std::min(k.left + size, W) - k.x; k.h = std::min(k.top + size, H) - k.y;
    if (k.w > 0 && k.h > 0) icons.push_back(k);
  }
  void animate(double t) {                 // t tính bằng giây; chỉ đổi các điểm ảnh trong ô (x,y,w,h) của từng icon
    for (const Icon& k : icons) {
      for (int j = 0; j < k.h; j++) std::memcpy(px + static_cast<size_t>(k.y + j) * W + k.x, &k.under[static_cast<size_t>(j) * k.w], static_cast<size_t>(k.w) * 4);
      wx::draw(px, W, H, k.code, k.night, k.left, k.top, k.size, t);
    }
  }
  static int minutes(const char* j, const char* key, int fallback) {   // "sunrise":["2026-12-30T06:34",...] -> phút trong ngày
    const char* p = std::strstr(j, "\"daily\":{"); if (p) p = std::strstr(p, key); if (p) p = std::strchr(p, 'T');
    int h, m; return p && std::sscanf(p + 1, "%d:%d", &h, &m) == 2 ? h * 60 + m : fallback;
  }
  // Chỉ icon động + số nhiệt độ. side = cột bên trái (đồng hồ kim, xếp dọc), ngược lại là hàng ngang phía dưới.
  void weather(bool side) {
    std::string path = app + "/dongho/weather.json"; struct stat st{};
    time_t now = time(nullptr);
    if (stat(path.c_str(), &st) || now - st.st_mtime > 6 * 3600) return;     // quá cũ thì không hiện
    tm a{}, b{}; localtime_r(&now, &a); localtime_r(&st.st_mtime, &b); if (a.tm_yday != b.tm_yday) return;
    char j[4096] = ""; FILE* f = std::fopen(path.c_str(), "r"); if (!f) return;
    j[std::fread(j, 1, sizeof j - 1, f)] = 0; std::fclose(f);
    double t, code, day[3], hi[3], lo[3];
    if (!num(j, "\"current\":{", "\"temperature_2m\":", 0, t) || !num(j, "\"current\":{", "\"weather_code\":", 0, code)) return;
    for (int i = 0; i < 3; i++)
      if (!num(j, "\"daily\":{", "\"weather_code\":", i, day[i]) || !num(j, "\"daily\":{", "\"temperature_2m_max\":", i, hi[i]) ||
          !num(j, "\"daily\":{", "\"temperature_2m_min\":", i, lo[i])) return;
    const int nowMin = a.tm_hour * 60 + a.tm_min;   // đêm thì trăng thay mặt trời (không có giờ mọc/lặn: coi 6h-18h là ngày)
    const bool night = nowMin < minutes(j, "\"sunrise\":", 6 * 60) || nowMin >= minutes(j, "\"sunset\":", 18 * 60);
    char temp[16], range[3][32];
    std::snprintf(temp, sizeof temp, "%ld°", std::lround(t));
    for (int i = 0; i < 3; i++) std::snprintf(range[i], sizeof range[i], "%ld–%ld°", std::lround(lo[i]), std::lround(hi[i]));
    if (side) {   // hiện tại ở trên; hôm nay, mai, mốt xếp từ trên xuống
      icon(125, 250, 150, static_cast<int>(code), night);
      write(temp, 125, 400, 90.f, 0, 215, 190);
      rect(75, 430, 100, 2, 0x30363E);
      for (int i = 0; i < 3; i++) {
        const int y = 475 + i * 66;
        icon(70, y, 62, static_cast<int>(day[i]), false);
        write(range[i], 162, y + 11, 30.f, 0, i ? 160 : 215, i ? 140 : 190);
      }
      return;
    }
    icon(243, 645, 140, static_cast<int>(code), night);   // hiện tại bên trái; hôm nay, mai, mốt từ trái sang phải
    write(temp, 388, 677, 90.f, 0, 215, 190);
    rect(478, 595, 2, 100, 0x30363E);
    for (int i = 0; i < 3; i++) {
      const int x = 553 + i * 125;
      icon(x, 625, 74, static_cast<int>(day[i]), false);
      write(range[i], x, 693, 30.f, 0, i ? 160 : 215, i ? 140 : 190);
    }
  }
  void draw(int bg, int style, bool locked, double hold) {     // vẽ phần tĩnh; gọi animate() sau đó để có icon thời tiết
    icons.clear();
    for (int y = 0; y < H; y++)
      rect(0, y, W, 1, bg == 2 ? static_cast<uint32_t>((10 + y * 80 / H) << 16 | (8 + y * 26 / H) << 8 | (34 - y * 14 / H)) : 0u);
    if (bg == 1) for (unsigned i = 0; i < 90; i++) rect((i * 397 + 53) % W, (i * i * 71 + i * 131) % H, 2, 2, 0x505064);
    if (bg >= 3 && bg < backgrounds()) {
      const std::string& p = pics[bg - 3];
      if (p != loaded) { std::string err; img = oneall::Image(); oneall::loadBackgroundFile(p, W, H, img, err); loaded = p; }
      if (img.w == W && img.h == H)   // làm mờ còn 40%
        for (size_t i = 0; i < static_cast<size_t>(W) * H; i++) { const uint8_t* s = &img.rgba[i * 4]; px[i] = 0xFF000000u | (s[0] * 2 / 5) << 16 | (s[1] * 2 / 5) << 8 | (s[2] * 2 / 5); }
    }
    time_t t = time(nullptr); tm m{}; localtime_r(&t, &m);
    const uint32_t c = 0xAAB4BE, f = 0x78828C, red = 0xB0605A;
    int hm[4] = {m.tm_hour / 10, m.tm_hour % 10, m.tm_min / 10, m.tm_min % 10};
    int dx = (m.tm_min % 9 - 4) * 6, dy = (m.tm_min % 7 - 3) * 6, cx = W / 2 + dx, cy = H / 2 + dy - (style == 0 || style == 3 ? 50 : 0);
    int dateY = cy + 160;
    if (style == 1) {                                    // đồng hồ kim
      const double pi = 3.14159265358979;
      auto ray = [&](double turn, double r0, double r1, int th, uint32_t col) {
        double a = turn * 2 * pi, sx = std::sin(a), sy = -std::cos(a);
        line(cx + sx * r0, cy - 30 + sy * r0, cx + sx * r1, cy - 30 + sy * r1, th, col);
      };
      for (int i = 0; i < 60; i++) ray(i / 60.0, i % 5 ? 232 : 214, 240, i % 5 ? 2 : 7, i % 5 ? f : c);
      ray((m.tm_hour % 12 + m.tm_min / 60.0) / 12, -20, 130, 14, c);
      ray(m.tm_min / 60.0, -26, 200, 8, c);
      rect(cx - 9, cy - 39, 18, 18, red);
      dateY = cy + 240;
    } else if (style == 2) {                             // giờ trên, phút dưới
      for (int i = 0; i < 4; i++) digit(hm[i], cx - 165 + (i % 2) * 180, cy - 290 + (i / 2) * 270, 150, 240, 34, i < 2 ? c : red);
      dateY = cy + 260;
    } else if (style == 3) {                             // chấm LED
      for (int i = 0; i < 4; i++) dots(hm[i], cx - 377 + i * 180 + (i > 1 ? 70 : 0), cy - 140, 30, c);
      rect(cx - 13, cy - 90, 26, 26, red); rect(cx - 13, cy - 26, 26, 26, red);
    } else if (hasFont) {                                // số to, chữ đậm
      char hhmm[8]; std::snprintf(hhmm, sizeof hhmm, "%02u:%02u", static_cast<unsigned>(m.tm_hour) % 100, static_cast<unsigned>(m.tm_min) % 100);
      write(hhmm, cx, cy + 95, 290.f, 0, 210, 140);
    } else {
      const int pos[4] = {0, 160, 390, 550};
      for (int i = 0; i < 4; i++) digit(hm[i], cx - 340 + pos[i], cy - 140, 130, 240, 24, c);
      rect(cx - 12, cy - 70, 24, 24, c); rect(cx - 12, cy + 10, 24, 24, c);
    }
    static const char* wd[] = {"CHỦ NHẬT", "THỨ HAI", "THỨ BA", "THỨ TƯ", "THỨ NĂM", "THỨ SÁU", "THỨ BẢY"};
    int wdY = style == 1 ? cy - 312 : style == 2 ? cy - 318 : style == 3 ? cy - 190 : cy - 150;
    write(wd[m.tm_wday % 7], cx, wdY, 44.f, 10, 200, 200);
    char d[48]; std::snprintf(d, sizeof d, "%d Tháng %d %d", m.tm_mday, m.tm_mon + 1, m.tm_year + 1900);
    write(d, cx, dateY + 36, 44.f, 1, 190, 190);
    weather(style == 1 || style == 2);
    if (locked) {
      int lx = W - 90, ly = 30;
      rect(lx + 10, ly, 40, 8, c); rect(lx + 10, ly, 8, 36, c); rect(lx + 42, ly, 8, 36, c); rect(lx, ly + 32, 60, 44, c);
      if (hold > 0) { rect(W / 2 - 150, H - 30, 300, 10, 0x30343A); rect(W / 2 - 150, H - 30, static_cast<int>(300 * std::min(hold, 1.0)), 10, c); }
    }
    for (Icon& k : icons) {   // giữ lại nền dưới icon để mỗi khung hình chỉ phải vẽ lại ô nhỏ này
      k.under.resize(static_cast<size_t>(k.w) * k.h);
      for (int j = 0; j < k.h; j++) std::memcpy(&k.under[static_cast<size_t>(j) * k.w], px + static_cast<size_t>(k.y + j) * W + k.x, static_cast<size_t>(k.w) * 4);
    }
  }
};
}  // namespace clk
