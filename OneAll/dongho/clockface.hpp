// Vẽ mặt đồng hồ chờ, dùng chung cho One All và dongho (menu máy).
// Hình nền: 0 đen, 1 đêm sao, 2 hoàng hôn, 3+ ảnh trong <thẻ SD>/Pictures. Kiểu: 0 số to, 1 kim, 2 xếp dọc, 3 chấm LED.
#pragma once
#include "../src/imagefile.hpp"
#include "../src/third_party/stb_truetype.h"
#include "weathericon.hpp"
#include "marquee.hpp"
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
const int kStyles = 16;   // +14 iOS 26, +15 Android 17;   // 4 mặt số + 10 mặt cảnh động
struct Face {
  std::vector<std::string> pics;
  std::string loaded; oneall::Image img;
  uint32_t* px = nullptr; int W = 1024, H = 768;
  void addPictures(const std::string& dir) {
    const size_t first = pics.size();
    if (DIR* d = opendir(dir.c_str())) {
      while (dirent* e = readdir(d)) {
        std::string n = e->d_name; size_t k = n.rfind('.');
        if (n[0] == '.' || k == std::string::npos) continue;
        const char* x = n.c_str() + k;
        if (!strcasecmp(x, ".jpg") || !strcasecmp(x, ".jpeg") || !strcasecmp(x, ".png")) pics.push_back(dir + "/" + n);
      }
      closedir(d);
    }
    std::sort(pics.begin() + first, pics.end());
  }
  void scan(const std::string& sd) {   // ảnh của người dùng trước, rồi ảnh đi kèm One All
    pics.clear(); loaded.clear();
    if (FILE* f = std::fopen((app + "/lockbg.conf").c_str(), "r")) {   // ảnh khóa đã chọn trong Cài đặt: luôn là nền số 3
      char l[1024] = ""; if (std::fgets(l, sizeof l, f)) { l[std::strcspn(l, "\r\n")] = 0; struct stat st{}; if (*l && !stat(l, &st)) pics.push_back(l); }
      std::fclose(f);
    }
    addPictures(sd + "/Pictures");
    addPictures(app + "/assets/wallpapers");
  }
  int backgrounds() const { return 3 + static_cast<int>(pics.size()); }
  int defaultBg() const { return pics.empty() ? 0 : 3; }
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
  void write(const char* str, int cx, int base, float size, int gap, int top, int bot, int rgb = -1) {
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
          int py = base + oy + j + static_cast<int>(waveA * std::sin(x * 0.018 - waveT * 4.0)); if (py < 0 || py >= H) continue;
          double k = std::min(1.0, std::max(0.0, (py - (base - size * 0.6)) / (size * 0.6)));
          int v = static_cast<int>(top + (bot - top) * k);
          for (int i = 0; i < w; i++) {
            int qx = static_cast<int>(x) + ox + i, al = g[j * w + i]; if (!al || qx < clipL || qx >= W) continue;
            uint32_t& d = px[static_cast<size_t>(py) * W + qx];
            int r = (d >> 16 & 255), gg = (d >> 8 & 255), bb = d & 255;
            if (rgb >= 0) { d = 0xFF000000u | ((r + ((rgb >> 16 & 255) - r) * al / 255) << 16) | ((gg + ((rgb >> 8 & 255) - gg) * al / 255) << 8) | (bb + ((rgb & 255) - bb) * al / 255); continue; }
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
  Marquee mq;
  std::vector<unsigned char> mqTtf; stbtt_fontinfo mqInfo{}; bool mqHas = false; double waveA = 0, waveT = 0;
  int mqLoaded = 0;
  void loadMarqueeFont(const std::string& app) {   // chữ bay bướm; thiếu tệp thì dùng phông thường
    if (!mq.font) { mqHas = false; return; }
    if (mqHas && mqLoaded == mq.font) return;
    mqHas = false; mqLoaded = mq.font;
    static const char* const n[3] = {"DancingScript", "GreatVibes", "Pacifico"};
    FILE* f = std::fopen((app + "/assets/fonts/" + n[mq.font - 1] + ".ttf").c_str(), "rb"); if (!f) return;
    unsigned char b[65536]; size_t got; mqTtf.clear();
    while ((got = std::fread(b, 1, sizeof b, f)) > 0) mqTtf.insert(mqTtf.end(), b, b + got);
    std::fclose(f);
    mqHas = !mqTtf.empty() && stbtt_InitFont(&mqInfo, mqTtf.data(), 0);
  }
  int clipL = 0;   // chữ chạy không đè cột thời tiết bên trái
  std::string media; bool mediaPlaying = false;   // tên đang phát (rỗng = không có) -> hiện nút điều khiển khi khóa
  void controls(bool side) {   // side: thời tiết ở cột trái nên nút dồn sang phải
    const int x0 = side ? 262 : 32, step = side ? 186 : 244, bw = step - 16;
    fit(media, side ? 634 : W / 2, side ? 610 : 618, 30.f, side ? 720 : 940, 215);
    const char* label[4] = {"L1   ◄◄ Trước", mediaPlaying ? "A   ▌▌ Dừng" : "A   ► Phát", "R1   Sau ►►", "X   ■ Tắt"};
    for (int i = 0; i < 4; i++) { const int x = x0 + i * step; rect(x, 630, bw, 76, 0x2A3550); rect(x, 702, bw, 4, 0x5AC8B4); fit(label[i], x + bw / 2, 678, 30.f, bw - 18, 235); }
  }
  void marquee(const Icon& k, double t) {
    for (int i = 0; i < k.w * k.h; i++) { uint32_t& d = px[static_cast<size_t>(k.y + i / k.w) * W + k.x + i % k.w]; d = 0xFF000000u | ((d >> 2) & 0x3F3F3F); }
    const float size = static_cast<float>(kMqSize[mq.size]) * (mqHas ? 1.15f : 1.f);
    if (mqHas) { std::swap(font, mqInfo); waveA = size * 0.16; waveT = t; }
    float sc = stbtt_ScaleForPixelHeight(&font, size); double width = 0;
    for (const char* s = mq.text.c_str(); *s;) { int a, l; stbtt_GetCodepointHMetrics(&font, next(s), &a, &l); width += a * sc; }
    const double x = W - std::fmod(t * kMqSpeed[mq.speed], k.w + width);
    clipL = k.x;
    write(mq.text.c_str(), static_cast<int>(x + width / 2), k.y + static_cast<int>(size * 0.9), size, 0, 0, 0, kMqColor[mq.color]);
    clipL = 0;
    if (mqHas) { std::swap(font, mqInfo); waveA = 0; }
  }
  void animate(double t) {                 // t tính bằng giây; chỉ đổi các điểm ảnh trong ô (x,y,w,h) của từng icon
    for (const Icon& k : icons) {
      for (int j = 0; j < k.h; j++) std::memcpy(px + static_cast<size_t>(k.y + j) * W + k.x, &k.under[static_cast<size_t>(j) * k.w], static_cast<size_t>(k.w) * 4);
      if (k.code == -1) marquee(k, t);
      else wx::draw(px, W, H, k.code, k.night, k.left, k.top, k.size, t);
    }
  }
  static int minutes(const char* j, const char* key, int fallback) {   // "sunrise":["2026-12-30T06:34",...] -> phút trong ngày
    const char* p = std::strstr(j, "\"daily\":{"); if (p) p = std::strstr(p, key); if (p) p = std::strchr(p, 'T');
    int h, m; return p && std::sscanf(p + 1, "%d:%d", &h, &m) == 2 ? h * 60 + m : fallback;
  }
  static const char* describe(int c) {   // mã thời tiết WMO
    return c == 0 ? "Trời quang" : c == 1 ? "Ít mây" : c == 2 ? "Mây rải rác" : c == 3 ? "Nhiều mây" : (c == 45 || c == 48) ? "Sương mù"
         : (c >= 51 && c <= 57) ? "Mưa phùn" : (c == 61 || c == 80) ? "Mưa nhỏ" : (c == 63 || c == 81) ? "Mưa vừa" : (c == 65 || c == 82) ? "Mưa to"
         : (c == 66 || c == 67) ? "Mưa lạnh" : ((c >= 71 && c <= 77) || c == 85 || c == 86) ? "Có tuyết" : c >= 95 ? "Dông" : "Không rõ";
  }
  // như write() nhưng tự thu nhỏ chữ cho vừa bề ngang maxW
  void fit(const std::string& str, int cx, int base, float size, int maxW, int shade) {
    if (!hasFont) return;
    float sc = stbtt_ScaleForPixelHeight(&font, size); double width = 0;
    for (const char* s = str.c_str(); *s;) { int a, l; stbtt_GetCodepointHMetrics(&font, next(s), &a, &l); width += a * sc; }
    if (width > maxW) size = static_cast<float>(size * maxW / width);
    write(str.c_str(), cx, base, size, 0, shade, shade - 15);
  }
  static std::string clockText(int min) {
    char b[8]; std::snprintf(b, sizeof b, "%02u:%02u", static_cast<unsigned>(min / 60) % 24, static_cast<unsigned>(min % 60)); return b;
  }
  // Đầy đủ: địa điểm, mô tả, hiện tại, độ ẩm, gió, 3 ngày (nhãn, nhiệt độ, % mưa), mặt trời mọc/lặn.
  // side = cột bên trái (đồng hồ kim, xếp dọc), ngược lại là khối phía dưới.
  void weather(bool side, bool compact = false) {   // compact: một dòng, khi có nút điều khiển
    const std::string dir = app + "/dongho/"; struct stat st{};
    if (!stat((app + "/weather.off").c_str(), &st)) return;   // tắt trong Cài đặt
    time_t now = time(nullptr);
    tm a{}, b{}; localtime_r(&now, &a);
    const bool have = !stat((dir + "weather.json").c_str(), &st);
    if (have) localtime_r(&st.st_mtime, &b);
    char j[4096] = "";
    if (have && a.tm_yday == b.tm_yday) if (FILE* f = std::fopen((dir + "weather.json").c_str(), "r")) { j[std::fread(j, 1, sizeof j - 1, f)] = 0; std::fclose(f); }
    double t = 0, code = 0, day[3], hi[3], lo[3];
    bool ok = num(j, "\"current\":{", "\"temperature_2m\":", 0, t) && num(j, "\"current\":{", "\"weather_code\":", 0, code);
    for (int i = 0; ok && i < 3; i++)
      ok = num(j, "\"daily\":{", "\"weather_code\":", i, day[i]) && num(j, "\"daily\":{", "\"temperature_2m_max\":", i, hi[i]) &&
           num(j, "\"daily\":{", "\"temperature_2m_min\":", i, lo[i]);
    if (!ok) { fit("Đang chờ cập nhật thời tiết...", side ? 122 : W / 2, side ? 400 : compact ? 576 : 650, 26.f, side ? 225 : 600, 150); return; }
    std::string place;
    if (FILE* f = std::fopen((dir + "weather.place").c_str(), "r")) { char l[96] = ""; if (std::fgets(l, sizeof l, f)) { l[std::strcspn(l, "\r\n")] = 0; place = l; } std::fclose(f); }
    const int nowMin = a.tm_hour * 60 + a.tm_min;
    const int rise = minutes(j, "\"sunrise\":", 6 * 60), set = minutes(j, "\"sunset\":", 18 * 60);
    const bool night = nowMin < rise || nowMin >= set;
    std::string desc = describe(static_cast<int>(code));
    if (now - st.st_mtime > 3600) desc += " · lúc " + clockText(b.tm_hour * 60 + b.tm_min);   // số liệu cũ thì ghi giờ lấy
    double v;
    const std::string hum = num(j, "\"current\":{", "\"relative_humidity_2m\":", 0, v) ? "Độ ẩm " + std::to_string(std::lround(v)) + "%" : "Độ ẩm --";
    const std::string wind = num(j, "\"current\":{", "\"wind_speed_10m\":", 0, v) ? "Gió " + std::to_string(std::lround(v)) + " km/h" : "Gió --";
    static const char* names[3] = {"Hôm nay", "Ngày mai", "Ngày kia"};
    std::string range[3], rain[3];
    for (int i = 0; i < 3; i++) {
      range[i] = std::to_string(std::lround(lo[i])) + "–" + std::to_string(std::lround(hi[i])) + "°";
      rain[i] = num(j, "\"daily\":{", "\"precipitation_probability_max\":", i, v) ? "Mưa " + std::to_string(std::lround(v)) + "%" : "Mưa --";
    }
    char temp[16]; std::snprintf(temp, sizeof temp, "%ld°", std::lround(t));
    if (compact) {
      fit(place + "  ·  " + temp + "  ·  " + desc + "  ·  " + hum + "  ·  " + rain[0], W / 2, 576, 28.f, 960, 205);
      return;
    }
    if (side) {
      fit(place, 122, 80, 30.f, 225, 215);
      fit(desc, 122, 112, 24.f, 225, 180);
      icon(122, 175, 120, static_cast<int>(code), night);
      write(temp, 122, 300, 84.f, 0, 215, 190);
      fit(hum, 122, 334, 22.f, 225, 170);
      fit(wind, 122, 360, 22.f, 225, 170);
      rect(72, 376, 100, 2, 0x30363E);
      for (int i = 0; i < 3; i++) {
        const int y = 388 + i * 98;
        fit(names[i], 122, y + 22, 22.f, 225, 170);
        icon(55, y + 56, 56, static_cast<int>(day[i]), false);
        fit(range[i], 158, y + 58, 30.f, 130, i ? 160 : 215);
        fit(rain[i], 158, y + 82, 21.f, 130, 140);
      }
      fit("Mặt trời mọc " + clockText(rise), 122, 712, 22.f, 225, 170);
      fit("Mặt trời lặn " + clockText(set), 122, 740, 22.f, 225, 170);
      return;
    }
    fit(place + "  ·  " + desc, W / 2, 576, 30.f, 900, 205);
    icon(243, 652, 130, static_cast<int>(code), night);
    write(temp, 388, 682, 90.f, 0, 215, 190);
    rect(478, 596, 2, 118, 0x30363E);
    for (int i = 0; i < 3; i++) {
      const int x = 558 + i * 135;
      fit(names[i], x, 606, 22.f, 125, 170);
      icon(x, 644, 62, static_cast<int>(day[i]), false);
      fit(range[i], x, 698, 29.f, 125, i ? 160 : 215);
      fit(rain[i], x, 722, 21.f, 125, 140);
    }
    fit(hum + "  ·  " + wind + "  ·  Mặt trời mọc " + clockText(rise) + ", lặn " + clockText(set), W / 2, 748, 22.f, 960, 165);
  }
  void scene(int n) {   // 10 cảnh động vẽ bằng hình khối
    timespec ts{}; clock_gettime(CLOCK_MONOTONIC, &ts); const double t = ts.tv_sec + ts.tv_nsec / 1e9;
    static const uint32_t top[10] = {0x02030C,0x0B2A3A,0x020A18,0x10141C,0x1A2436,0x04243C,0x2A1038,0x04100A,0x000400,0x05020F};
    static const uint32_t low[10] = {0x1A0B2E,0x04121A,0x0A2030,0x232B38,0x44546C,0x021018,0xC2552E,0x0C2414,0x001806,0x1A1030};
    for (int y = 0; y < H; y += 4) { uint32_t c = 0; for (int s = 0; s <= 16; s += 8) { int a = (top[n] >> s) & 255, b = (low[n] >> s) & 255; c |= static_cast<uint32_t>(a + (b - a) * y / H) << s; } rect(0, y, W, 4, c); }
    auto h = [](unsigned i, unsigned m) { return static_cast<int>((i * 2654435761u >> 7) % m); };
    auto fall = [&](unsigned i, double v, int span) { return static_cast<int>(std::fmod(h(i + 7, span) + t * v, span)); };
    if (n == 0) {           // vũ trụ: sao trôi + hành tinh
      for (unsigned i = 0; i < 220; i++) { int s = 1 + i % 3; rect((h(i, W) + static_cast<int>(t * s * 6)) % W, h(i + 999, H), s, s, s == 3 ? 0xFFFFFF : 0x8890B0); }
      for (int y = -70; y <= 70; y += 2) { int w = static_cast<int>(std::sqrt(4900.0 - y * y)); rect(830 - w, 150 + y, 2 * w, 2, y < 0 ? 0xC88A5A : 0x8A5438); }
      line(720, 180, 940, 120, 4, 0xD8C090);
    } else if (n == 1) {    // thác nước
      rect(0, 0, 250, H, 0x14261C); rect(774, 0, 250, H, 0x14261C);
      for (unsigned i = 0; i < 320; i++) rect(260 + h(i, 500), fall(i, 320 + i % 5 * 60, H), 3, 18 + i % 4 * 8, i % 3 ? 0x6FB7D6 : 0xD8F2FF);
      for (unsigned i = 0; i < 160; i++) rect(240 + h(i + 50, 540), H - 70 + h(i + static_cast<unsigned>(t * 8), 60), 6, 4, 0xE8F8FF);
    } else if (n == 2 || n == 5) {   // cực quang / sóng biển
      for (int k = 0; k < 4; k++) for (int x = 0; x < W; x += 6) { int y = (n == 2 ? 90 + k * 55 : 500 + k * 65) + static_cast<int>(std::sin(x / (90.0 + k * 20) + t * (0.6 + k * 0.3)) * (n == 2 ? 55 : 22)); static const uint32_t a[4] = {0x2BD99A,0x1FA8A0,0x3C6FD0,0x7A4FC0}, o[4] = {0x2A7FA8,0x1C6690,0x124E74,0x0A3656}; rect(x, y, 6, n == 2 ? 34 : H - y, n == 2 ? a[k] / 2 & 0x7F7F7F : o[k]); }
    } else if (n == 3 || n == 4) {   // mưa / tuyết
      for (unsigned i = 0; i < 240; i++) if (n == 3) rect(h(i, W), fall(i, 520, H), 2, 16, 0x7F93B0); else { int s = 2 + i % 4; rect((h(i, W) + static_cast<int>(std::sin(t + i) * 14) + W) % W, fall(i, 30 + s * 12, H), s, s, 0xF4F8FF); }
    } else if (n == 6) {    // hoàng hôn trên núi
      for (int y = -90; y <= 90; y += 3) { int w = static_cast<int>(std::sqrt(8100.0 - y * y)); rect(512 - w, 520 + y + static_cast<int>(std::sin(t / 4) * 8), 2 * w, 3, 0xFFB34D); }
      for (int x = 0; x < W; x += 4) { int y = 560 + static_cast<int>(std::sin(x / 120.0) * 60 + std::sin(x / 47.0) * 22); rect(x, y, 4, H - y, 0x1B0C22); }
    } else if (n == 7) {    // đom đóm
      for (unsigned i = 0; i < 70; i++) { int s = std::sin(t * 2 + i) > 0 ? 6 : 3; rect(h(i, W - 80) + 40 + static_cast<int>(std::sin(t * 0.7 + i) * 40), h(i + 31, H - 80) + 40 + static_cast<int>(std::cos(t * 0.5 + i * 2) * 30), s, s, 0xE6F56A); }
    } else if (n == 8) {    // mưa ma trận
      for (unsigned i = 0; i < 46; i++) { int y = fall(i, 140 + h(i, 200), H + 300); for (int k = 0; k < 12; k++) rect(8 + i * 22, y - k * 22, 10, 16, static_cast<uint32_t>(230 - k * 18) << 8); }
    } else {                // pháo hoa
      static const uint32_t col[5] = {0xFF5A6E,0xFFD25A,0x5AE6C8,0x6EB4FF,0xD78CFF};
      for (int k = 0; k < 5; k++) { double p = std::fmod(t * 0.45 + k * 0.2, 1.0); int cx = 140 + k * 185, cy = 150 + (k * 137) % 230; for (int j = 0; j < 36; j++) { double a = j * 0.1745; rect(cx + static_cast<int>(std::cos(a) * p * 150), cy + static_cast<int>(std::sin(a) * p * 150 + p * p * 60), p < 0.7 ? 6 : 3, p < 0.7 ? 6 : 3, col[k]); } }
    }
  }
  // tấm kính mờ bo góc: pha màu tint lên nền, viền trên sáng nhẹ
  void glass(int x, int y, int w, int h, int r, uint32_t tint, int alpha) {
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
      const int dx = i < r ? r - i : i >= w - r ? i - (w - r - 1) : 0, dy = j < r ? r - j : j >= h - r ? j - (h - r - 1) : 0;
      if (dx * dx + dy * dy > r * r || x + i < 0 || x + i >= W || y + j < 0 || y + j >= H) continue;
      uint32_t& p = px[static_cast<size_t>(y + j) * W + x + i]; const int a = j < 2 ? alpha + 60 : alpha;
      uint32_t out = 0xFF000000u;
      for (int s = 0; s < 24; s += 8) out |= ((((p >> s) & 255) * (255 - a) + ((tint >> s) & 255) * a) / 255) << s;
      p = out;
    }
  }
  void draw(int bg, int style, bool locked, double hold) {     // vẽ phần tĩnh; gọi animate() sau đó để có icon thời tiết
    icons.clear();
    mq.load(app); loadMarqueeFont(app);
    for (int y = 0; y < H; y++)
      rect(0, y, W, 1, bg == 2 ? static_cast<uint32_t>((10 + y * 80 / H) << 16 | (8 + y * 26 / H) << 8 | (34 - y * 14 / H)) : 0u);
    if (bg == 1) for (unsigned i = 0; i < 90; i++) rect((i * 397 + 53) % W, (i * i * 71 + i * 131) % H, 2, 2, 0x505064);
    if (bg >= 3 && bg < backgrounds()) {
      const std::string& p = pics[bg - 3];
      if (p != loaded) { std::string err; img = oneall::Image(); oneall::loadBackgroundFile(p, W, H, img, err); loaded = p; }
      if (img.w == W && img.h == H)   // làm mờ còn 60%
        for (size_t i = 0; i < static_cast<size_t>(W) * H; i++) { const uint8_t* s = &img.rgba[i * 4]; px[i] = 0xFF000000u | (s[0] * 3 / 5) << 16 | (s[1] * 3 / 5) << 8 | (s[2] * 3 / 5); }
    }
    if (style >= 4 && style < 14) { scene(style - 4); style = 0; }
    if (locked) write("Giữ START 3 giây để mở khóa  ·  ◄ ► đổi hình nền", W / 2, 34, 22.f, 0, 150, 135);
    time_t t = time(nullptr); tm m{}; localtime_r(&t, &m);
    const uint32_t c = 0xAAB4BE, f = 0x78828C, red = 0xB0605A;
    int hm[4] = {m.tm_hour / 10, m.tm_hour % 10, m.tm_min / 10, m.tm_min % 10};
    int dx = (m.tm_min % 9 - 4) * 6, dy = (m.tm_min % 7 - 3) * 6, cx = W / 2 + dx, cy = H / 2 + dy - (style == 0 || style == 3 ? 72 : 0);
    int dateY = cy + 160;
    const int look = style;
    if (look >= 14) {
    } else if (style == 1) {                                    // đồng hồ kim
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
    const bool sideStyle = style == 1 || style == 2 || style == 15;
    int wdY = style == 1 ? cy - 312 : style == 2 ? cy - 318 : style == 3 ? cy - 190 : cy - 150;
    if (look < 14 && !(mq.active() && mq.pos == 0 && (style == 1 || style == 2))) write(wd[m.tm_wday % 7], cx, wdY, 44.f, 10, 200, 200);
    char d[48]; std::snprintf(d, sizeof d, "%d Tháng %d %d", m.tm_mday, m.tm_mon + 1, m.tm_year + 1900);
    if (locked && !media.empty() && (style == 1 || style == 2)) dateY = 712;   // nhường chỗ cho hàng nút
    if (look < 14) write(d, cx, dateY + 36, 44.f, 1, 190, 190);
    else if (hasFont) {
      char two[2][4], line2[96], hhmm[8];
      std::snprintf(two[0], 4, "%02u", static_cast<unsigned>(m.tm_hour) % 100); std::snprintf(two[1], 4, "%02u", static_cast<unsigned>(m.tm_min) % 100);
      std::snprintf(hhmm, sizeof hhmm, "%s:%s", two[0], two[1]);
      std::snprintf(line2, sizeof line2, "%s, %d tháng %d", wd[m.tm_wday % 7], m.tm_mday, m.tm_mon + 1);
      const int off = mq.active() && mq.pos == 0 ? 56 : 0;   // chữ chạy ở trên thì đẩy xuống
      if (look == 14) {          // iOS 26: ngày ở trên, giờ lớn trong khung kính
        glass(W / 2 - 350, 70 + off, 700, 360, 56, 0xFFFFFF, 30);
        write(line2, W / 2, 142 + off, 40.f, 1, 232, 222);
        write(hhmm, W / 2, 380 + off, 270.f, 0, 235, 195);
      } else {                   // Android 17: giờ trên phút dưới, màu pastel, ngày trong viên thuốc
        const int ax = W / 2 + 120;
        write(two[0], ax, 260 + off, 240.f, 0, 255, 255, 0xC9B6FF);
        write(two[1], ax, 460 + off, 240.f, 0, 255, 255, 0xFFD8A8);
        glass(ax - 250, 490 + off, 500, 70, 35, 0xC9B6FF, 70);
        write(line2, ax, 536 + off, 34.f, 0, 232, 232);
      }
    }
    const bool side = sideStyle, playing = locked && !media.empty();
    weather(side, playing && !side);
    if (playing) controls(side);
    if (locked) {
      int lx = W - 90, ly = 30;
      rect(lx + 10, ly, 40, 8, c); rect(lx + 10, ly, 8, 36, c); rect(lx + 42, ly, 8, 36, c); rect(lx, ly + 32, 60, 44, c);
      if (hold > 0) { rect(W / 2 - 150, H - 12, 300, 8, 0x30343A); rect(W / 2 - 150, H - 12, static_cast<int>(300 * std::min(hold, 1.0)), 8, c); }
    }
    if (mq.active() && hasFont) {
      const int h = mqHas ? kMqSize[mq.size] * 17 / 10 + 12 : kMqSize[mq.size] + 12, y = mq.pos == 0 ? 44 : mq.pos == 1 ? H / 2 - h / 2 : H - 14 - h;
      const int left = sideStyle ? 248 : 0;
      icons.push_back(Icon{left, y, 0, -1, false, left, y, W - left, h, {}});
    }
    for (Icon& k : icons) {   // giữ lại nền dưới icon để mỗi khung hình chỉ phải vẽ lại ô nhỏ này
      k.under.resize(static_cast<size_t>(k.w) * k.h);
      for (int j = 0; j < k.h; j++) std::memcpy(&k.under[static_cast<size_t>(j) * k.w], px + static_cast<size_t>(k.y + j) * W + k.x, static_cast<size_t>(k.w) * 4);
    }
  }
};
}  // namespace clk
