// Chữ chạy trên màn hình chờ/khóa. Cấu hình: marquee.conf (ghi từ Cài đặt One All).
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
namespace clk {
const int kMqSpeed[5] = {50, 90, 140, 210, 300};           // px/giây
const int kMqColor[6] = {0xF0F0F0, 0xFFD25A, 0x5AE6C8, 0x6EB4FF, 0xFF82B4, 0x8CE66E};
const int kMqSize[3] = {30, 40, 50};
const int kMqAwake[4] = {15, 60, 300, 0};                  // giây sáng màn khi khóa; 0 = luôn sáng
struct Marquee {
  int on = 0, speed = 2, color = 1, size = 1, pos = 0, awake = 0, font = 0; std::string text;
  void load(const std::string& app) {
    *this = Marquee();
    FILE* f = std::fopen((app + "/marquee.conf").c_str(), "r"); if (!f) return;
    char l[1024];
    while (std::fgets(l, sizeof l, f)) {
      l[std::strcspn(l, "\r\n")] = 0;
      char* v = std::strchr(l, '='); if (!v) continue; *v++ = 0;
      auto num = [&](int max) { int n = std::atoi(v); return n < 0 ? 0 : n > max ? max : n; };
      if (!std::strcmp(l, "text")) text = v;
      else if (!std::strcmp(l, "on")) on = num(1);
      else if (!std::strcmp(l, "speed")) speed = num(4);
      else if (!std::strcmp(l, "color")) color = num(5);
      else if (!std::strcmp(l, "size")) size = num(2);
      else if (!std::strcmp(l, "pos")) pos = num(2);
      else if (!std::strcmp(l, "awake")) awake = num(3);
      else if (!std::strcmp(l, "font")) font = num(3);
    }
    std::fclose(f);
  }
  void save(const std::string& app) const {
    if (FILE* f = std::fopen((app + "/marquee.conf").c_str(), "w")) {
      std::fprintf(f, "on=%d\nspeed=%d\ncolor=%d\nsize=%d\npos=%d\nawake=%d\nfont=%d\ntext=%s\n", on, speed, color, size, pos, awake, font, text.c_str());
      std::fclose(f);
    }
  }
  bool active() const { return on && !text.empty(); }
};
// Tự khóa (lock.conf): idle = giây không bấm (0 = tắt), close = đóng app khi ngủ
struct LockConf {
  int idle = 10, close = 1;
  void load(const std::string& app) {
    idle = 10; close = 1;
    if (FILE* f = std::fopen((app + "/lock.conf").c_str(), "r")) { if (std::fscanf(f, "idle=%d close=%d", &idle, &close) < 1) idle = 10; std::fclose(f); }
  }
  void save(const std::string& app) const {
    if (FILE* f = std::fopen((app + "/lock.conf").c_str(), "w")) { std::fprintf(f, "idle=%d\nclose=%d\n", idle, close); std::fclose(f); }
  }
};
}  // namespace clk
