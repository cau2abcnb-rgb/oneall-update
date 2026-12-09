// Chim "Tổng quản" – vẽ icon ở header (vị trí đánh dấu đỏ) và bong bóng lẩm bẩm.
#include "ui.hpp"
#include "theme.hpp"
#include <algorithm>
#include <cmath>

namespace oneall {
namespace {
const SDL_Color kBlue{110, 198, 245, 255};
const SDL_Color kBlueDark{70, 160, 220, 255};
const SDL_Color kPink{255, 150, 190, 255};
const SDL_Color kPinkSoft{255, 200, 220, 255};
const SDL_Color kYellow{255, 190, 60, 255};
const SDL_Color kWhite{255, 255, 255, 255};
const SDL_Color kInk{30, 40, 60, 255};
const SDL_Color kDrop{120, 200, 255, 255};

void fillEllipse(SDL_Renderer* r, int cx, int cy, int rx, int ry, SDL_Color c) {
  if (rx <= 0 || ry <= 0) return;
  SDL_SetRenderDrawColor(r, c.r, c.g, c.b, c.a);
  for (int y = -ry; y <= ry; y++) {
    const double k = std::sqrt(std::max(0.0, 1.0 - double(y) * y / (double(ry) * ry)));
    const int hw = static_cast<int>(std::lround(rx * k));
    SDL_Rect row{cx - hw, cy + y, hw * 2 + 1, 1};
    SDL_RenderFillRect(r, &row);
  }
}

void fillBox(SDL_Renderer* r, int x, int y, int w, int h, SDL_Color c) {
  SDL_SetRenderDrawColor(r, c.r, c.g, c.b, c.a);
  SDL_Rect rc{x, y, w, h};
  SDL_RenderFillRect(r, &rc);
}
}  // namespace

void UI::drawBird(int cx, int cy, const SystemSnapshot& s) {
  if (!renderer_) return;
  const Uint32 now = SDL_GetTicks();
  bird_.update(now, s.batteryPct, s.batteryStatus == "Charging");
  const oneall::BirdMood m = bird_.mood();
  SDL_Renderer* r = renderer_;

  // Cánh: buông xuống khi buồn, vỗ nhẹ khi vui
  const bool up = bird_.wingFrame(now) == 0;
  const int wing = m == oneall::BirdMood::Sad ? 6 : (up ? -7 : -2);

  fillEllipse(r, cx, cy + 12, 6, 4, kBlueDark);                 // đuôi
  fillEllipse(r, cx, cy + 2, 16, 15, kBlue);                    // thân
  fillEllipse(r, cx, cy + 8, 9, 6, kPink);                      // bụng
  fillEllipse(r, cx + 2, cy - 16, 4, 3, kBlue);                 // mào
  for (int side : {-1, 1}) {
    fillEllipse(r, cx + side * 20, cy + wing, 9, 5, kBlue);     // cánh
    fillEllipse(r, cx + side * 27, cy + wing, 4, 3, kPink);     // đầu cánh
  }

  // Mắt
  const bool closed = bird_.blinking(now);
  for (int side : {-1, 1}) {
    const int ex = cx + side * 7, ey = cy - 4;
    if (m == oneall::BirdMood::Bored) {            // mắt lim dim, mí sụp
      fillEllipse(r, ex, ey, 4, 5, kWhite);
      fillEllipse(r, ex, ey + 2, 2, 2, kInk);
      fillBox(r, ex - 4, ey - 5, 8, 3, kBlue);
    } else if (closed) {                           // chớp mắt
      fillBox(r, ex - 4, ey, 8, 2, kInk);
    } else {
      fillEllipse(r, ex, ey, 4, 5, kWhite);
      fillEllipse(r, ex, ey + 1, m == oneall::BirdMood::Worried ? 1 : 2,
                  m == oneall::BirdMood::Worried ? 1 : 2, kInk);
      if (m == oneall::BirdMood::Sad || m == oneall::BirdMood::Worried) {
        // lông mày chéo: đầu trong cao hơn
        const int innerX = side < 0 ? ex : ex - 4;
        const int outerX = side < 0 ? ex - 4 : ex;
        fillBox(r, innerX, ey - 8, 4, 2, kInk);
        fillBox(r, outerX, ey - 6, 4, 2, kInk);
      }
    }
  }

  fillEllipse(r, cx - 12, cy + 4, 3, 2, kPinkSoft);            // má hồng
  fillEllipse(r, cx + 12, cy + 4, 3, 2, kPinkSoft);
  fillEllipse(r, cx, cy + 2, 3, 2, kYellow);                   // mỏ
  fillBox(r, cx - 6, cy + 16, 2, 4, kYellow);                  // chân
  fillBox(r, cx + 4, cy + 16, 2, 4, kYellow);
  if (m == oneall::BirdMood::Worried) fillEllipse(r, cx + 19, cy - 10, 2, 3, kDrop);  // mồ hôi
  if (birdFocus_) {  // đang được chọn (lên đầu trang): khung vàng
    SDL_SetRenderDrawColor(r, TH.accent.r, TH.accent.g, TH.accent.b, 255);
    SDL_Rect ring{cx - 28, cy - 28, 56, 56};
    SDL_RenderDrawRect(r, &ring);
    SDL_Rect ring2{cx - 27, cy - 27, 54, 54};
    SDL_RenderDrawRect(r, &ring2);
  }
}

void UI::drawBirdBubble() {
  const Uint32 now = SDL_GetTicks();
  if (!renderer_ || !bird_.musingVisible(now)) return;
  const std::string& msg = bird_.musing();
  const int w = textWidth(msg, 17) + 28;
  const int x = std::max(42, std::min(590 - w / 2, 978 - w));
  SDL_Rect r{x, 100, w, 34};
  panel(r, 12, TH.toast);
  text(msg, r.x + 14, r.y + 8, TH.toastText, 17);
}

}  // namespace oneall
