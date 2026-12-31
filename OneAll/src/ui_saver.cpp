// Màn hình chờ đồng hồ (v2.8.8): 10 giây không bấm -> hạ đèn nền, hiện đồng hồ mờ.
// Trái/Phải đổi hình nền (nhớ trong clock.cfg); nút khác để thoát.
#include "ui.hpp"
#include "../dongho/clockface.hpp"
#include "../dongho/sleep.hpp"
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <cstdio>
#include <ctime>
#include <fstream>

namespace oneall {
namespace {
const Uint32 kIdleMs = 10000;
const int kDimLevel = 8;                       // đèn nền lúc chờ (0..255)
const unsigned long kSetBr = 0x102, kGetBr = 0x103;  // ioctl /dev/disp của chip Allwinner
int dispCall(unsigned long cmd, int value) {
  int fd = ::open("/dev/disp", O_RDWR);
  if (fd < 0) return -1;
  unsigned long a[4] = {0, static_cast<unsigned long>(value), 0, 0};
  int r = ::ioctl(fd, cmd, a);
  ::close(fd);
  return r;
}
std::string cfgPath() { return appHome() + "/clock.cfg"; }
clk::Face face;
std::vector<uint32_t> canvas(1024 * 768);
SDL_Texture* tex = nullptr;                    // giữ giữa các khung hình
Uint32 staticAt = 0;                           // lúc vẽ phần tĩnh gần nhất; 0 = phải vẽ lại
Uint32 touchAt = 0, tickAt = 0;                // lần bấm cuối ở màn hình chờ, khung hình cuối
bool screenOff = false;
void screenOn() { screenOff = false; dispCall(kSetBr, kDimLevel); staticAt = 0; }
}  // namespace

void UI::saverStart() {
  saver_ = true;
  screenOff = false;
  touchAt = tickAt = SDL_GetTicks();
  staticAt = 0;
  heldDir_ = 0;
  const char* sd = std::getenv("ONEALL_SD");
  face.loadFont(appHome() + "/assets/DejaVuSans-Bold.ttf");
  face.app = appHome();
  face.scan(sd && *sd ? sd : "/mnt/SDCARD");
  std::ifstream f(cfgPath());
  if (!(f >> saverBg_)) saverBg_ = face.defaultBg();
  if (saverBg_ < 0 || saverBg_ >= face.backgrounds()) saverBg_ = 0;
  if (!(f >> saverStyle_) || saverStyle_ < 0 || saverStyle_ >= clk::kStyles) saverStyle_ = 0;
  saverBright_ = dispCall(kGetBr, 0);
  if (saverBright_ > kDimLevel) dispCall(kSetBr, kDimLevel);
}

void UI::saverStop() {
  if (!saver_) return;
  saver_ = false;
  if (tex) { SDL_DestroyTexture(tex); tex = nullptr; }
  if (saverBright_ >= 0) dispCall(kSetBr, saverBright_);
  lastInputAt_ = SDL_GetTicks();
}

void UI::saverAction(int action) {
  touchAt = SDL_GetTicks();
  if (screenOff) { screenOn(); return; }     // nút đầu tiên chỉ bật lại màn hình
  if (action >= 1 && action <= 4) {
    if (action <= 2) saverStyle_ = (saverStyle_ + (action == 2 ? 1 : clk::kStyles - 1)) % clk::kStyles;
    else saverBg_ = (saverBg_ + (action == 4 ? 1 : face.backgrounds() - 1)) % face.backgrounds();
    std::ofstream(cfgPath()) << saverBg_ << ' ' << saverStyle_;
    staticAt = 0;
    return;
  }
  saverStop();
  saverWokeAt_ = SDL_GetTicks();
}

// true = đang chờ, không vẽ giao diện thường
bool UI::saverIdle() {
  Uint32 now = SDL_GetTicks();
  clk::LockConf lc; lc.load(appHome());
  if (!saver_ && lc.idle > 0 && access((appHome() + "/dongho/off").c_str(), F_OK) != 0) return false;   // khóa màn hình do dongho lo
  bool busy = confirm_ || detail_ || chatOn_ || oskOn_ || bgPick_ || (otaModal_ && !otaDone_) || toolPid_ > 0 || swapPid_ > 0;
  if (busy || !lastInputAt_) lastInputAt_ = now;
  if (!saver_ && now - lastInputAt_ >= kIdleMs) saverStart();
  return saver_;
}

void UI::drawSaver(const SystemSnapshot& s) {
  // khung hình cách nhau quá lâu = vừa bị khóa (dongho tạm dừng) hoặc vừa ngủ dậy: đếm lại
  if (SDL_GetTicks() - tickAt > 2000) { touchAt = SDL_GetTicks(); if (screenOff) screenOn(); }
  const int awake = clk::kMqAwake[face.mq.active() ? face.mq.awake : 0];
  if (awake > 0 && SDL_GetTicks() - touchAt >= static_cast<Uint32>(awake * 1000)) {
    dispCall(kSetBr, 0);
    screenOff = true;
    if (!music_running(appHome()) && suspend_device()) screenOn();
    touchAt = SDL_GetTicks();
  }
  tickAt = SDL_GetTicks();
  if (screenOff) { SDL_Delay(100); return; }
  face.px = canvas.data();
  if (!tex) { tex = SDL_CreateTexture(renderer_, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STATIC, 1024, 768); staticAt = 0; }
  const Uint32 now = SDL_GetTicks();
  const bool full = !staticAt || now - staticAt >= 1000;   // phần tĩnh vẽ lại mỗi giây, icon thời tiết vẽ mỗi khung hình
  if (full) { staticAt = now ? now : 1; face.draw(saverBg_, saverStyle_, false, 0); }
  face.animate(now / 1000.0);
  SDL_SetRenderDrawColor(renderer_, 0, 0, 0, 255);
  SDL_RenderClear(renderer_);
  if (tex) {
    if (full) SDL_UpdateTexture(tex, nullptr, canvas.data(), 1024 * 4);
    else for (const auto& k : face.icons) {
      SDL_Rect r{k.x, k.y, k.w, k.h};
      SDL_UpdateTexture(tex, &r, canvas.data() + k.y * 1024 + k.x, 1024 * 4);
    }
    SDL_RenderCopy(renderer_, tex, nullptr, nullptr);
  }
  SDL_Color faint{125, 133, 143, 255};
  if (s.batteryPct >= 0) text("Pin " + std::to_string(s.batteryPct) + "%", 30, 24, faint, 21);
  if (SDL_GetTicks() - lastInputAt_ < kIdleMs + 5000) {
    std::string h = "Lên/Xuống: kiểu đồng hồ     Trái/Phải: hình nền     Nút khác: quay lại";
    text(h, 512 - textWidth(h, 16) / 2, 6, faint, 16);
  }
  SDL_RenderPresent(renderer_);
  SDL_Delay(face.mq.active() ? 25 : 80);   // ~12 khung/giây cho icon động
}
}  // namespace oneall
