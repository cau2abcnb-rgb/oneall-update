#include "frame_fx.hpp"
#include <algorithm>
#include <cmath>

namespace oneall::fx {
namespace {
constexpr int kStep = 6;    // khoảng cách lấy mẫu dọc viền (px)
constexpr int kLayers = 10; // số lớp ra ngoài khung (px)
constexpr float kPi = 3.14159265f;

// HSV (h độ, s, v 0..1) -> RGBA
SDL_Color hsv(float h, float s, float v, Uint8 a) {
  h = std::fmod(h, 360.f);
  if (h < 0) h += 360.f;
  float c = v * s;
  float x = c * (1.f - std::fabs(std::fmod(h / 60.f, 2.f) - 1.f));
  float m = v - c;
  float r = 0, g = 0, b = 0;
  if (h < 60)      { r = c; g = x; }
  else if (h < 120){ r = x; g = c; }
  else if (h < 180){ g = c; b = x; }
  else if (h < 240){ g = x; b = c; }
  else if (h < 300){ r = x; b = c; }
  else             { r = c; b = x; }
  return SDL_Color{(Uint8)((r + m) * 255), (Uint8)((g + m) * 255), (Uint8)((b + m) * 255), a};
}

// Nhiễu một chiều đơn giản, cho ngọn lửa và sóng nước dao động tự nhiên.
float hash(float n) {
  float s = std::sin(n * 127.1f) * 43758.5453f;
  return s - std::floor(s);
}
float noise1(float x) {
  float i = std::floor(x), f = x - i;
  float u = f * f * (3.f - 2.f * f);
  return hash(i) * (1.f - u) + hash(i + 1.f) * u;
}

void dot(SDL_Renderer* r, int x, int y, SDL_Color c) {
  SDL_SetRenderDrawColor(r, c.r, c.g, c.b, c.a);
  SDL_Rect q{x - 3, y - 3, 6, 6};
  SDL_RenderFillRect(r, &q);
}
}  // namespace

void drawFrameFx(SDL_Renderer* r, SDL_Rect f, int mode, uint32_t ticks, SDL_Color acc) {
  if (!r || mode <= 0 || mode >= kFrameFxCount || f.w <= 0 || f.h <= 0) return;
  SDL_SetRenderDrawBlendMode(r, SDL_BLENDMODE_BLEND);
  float tt = ticks * 0.001f;
  float per = 2.f * (f.w + f.h);
  const float kTail = 180.f;                 // độ dài vệt sáng đuổi theo (px)
  float head = std::fmod(tt * per * 0.15f, per);

  // Đi quanh khung: trên (trái→phải), phải (trên→dưới), dưới (phải→trái), trái (dưới→trên).
  for (float s = 0; s < per; s += kStep) {
    float x, y, nx, ny;
    float u = s;
    if (u < f.w)                 { x = f.x + u;             y = (float)f.y;           nx = 0;  ny = -1; }
    else if ((u -= f.w) < f.h)   { x = (float)(f.x + f.w);  y = f.y + u;              nx = 1;  ny = 0; }
    else if ((u -= f.h) < f.w)   { x = f.x + f.w - u;       y = (float)(f.y + f.h);   nx = 0;  ny = 1; }
    else                         { u -= f.w;                x = (float)f.x;           y = f.y + f.h - u; nx = -1; ny = 0; }
    float pos = s / per;

    // Chiều dài hiệu ứng tại vị trí này (số lớp được vẽ).
    float ext = (float)kLayers;
    if (mode == 2)      ext = 2.f + kLayers * (0.35f + 0.65f * noise1(s * 0.08f - tt * 2.5f));   // lửa
    else if (mode == 4) ext = kLayers * (0.45f + 0.35f * std::sin(s * 0.07f + tt * 3.f));       // nước
    else if (mode == 5) ext = (std::fmod(tt, 1.f) < 0.5f) ? kLayers : 0.f;                    // nhấp nháy: bật/tắt 2 lần/giây
    else if (mode == 6) { float dist = std::fmod(head - s + per, per); if (dist >= kTail) ext = 0.f; }  // đuổi theo: chỉ sáng quanh đầu
    else if (mode == 7) ext = kLayers * (0.3f + 0.7f * (0.5f + 0.5f * std::sin(tt * 2.f)));  // thở: dày lên rồi mỏng đi
    else if (mode == 8) {                                                                       // tia điện: tia ngẫu nhiên đổi theo thời gian
      float bucket = std::floor(tt * 20.f);
      float h = hash(s * 0.37f + bucket * 13.1f);
      ext = h > 0.93f ? 3.f + 6.f * hash(bucket + s) : 0.f;
    }

    for (int k = 1; k <= kLayers; ++k) {
      float d = (float)k;
      if (d > ext) break;
      float px = x + nx * d, py = y + ny * d;
      float fade = 1.f - d / kLayers;
      SDL_Color c;
      if (mode == 1) {            // Vòng sáng: nhịp sáng chạy quanh khung
        float pulse = 0.55f + 0.45f * std::sin(s * 0.02f - tt * 4.f);
        c = SDL_Color{acc.r, acc.g, acc.b, (Uint8)(255.f * fade * pulse)};
      } else if (mode == 2) {     // Lửa: lõi vàng, ngoài đỏ, nhấp nháy
        float h = 55.f * (1.f - d / kLayers);
        float flick = 0.6f + 0.4f * noise1(s * 0.2f + tt * 6.f);
        c = hsv(h, 1.f, 1.f, (Uint8)(255.f * fade * flick));
      } else if (mode == 3) {     // Băng: dải cầu vồng chạy vòng quanh
        float h = pos * 720.f - tt * 120.f;
        c = hsv(h, 0.9f, 1.f, (Uint8)(230.f * fade));
      } else if (mode == 5) {     // Nhấp nháy: màu nhấn, sáng rõ
        c = SDL_Color{acc.r, acc.g, acc.b, (Uint8)(255.f * fade)};
      } else if (mode == 6) {     // Đuổi theo: vệt sáng mờ dần về phía sau
        float dist = std::fmod(head - s + per, per);
        float inten = 1.f - dist / kTail;
        c = SDL_Color{acc.r, acc.g, acc.b, (Uint8)(255.f * fade * inten)};
      } else if (mode == 7) {     // Thở: độ sáng lên xuống nhẹ nhàng
        float b = 0.5f + 0.5f * std::sin(tt * 2.f);
        c = SDL_Color{acc.r, acc.g, acc.b, (Uint8)(255.f * fade * (0.4f + 0.6f * b))};
      } else if (mode == 8) {     // Tia điện: xanh trắng
        c = hsv(200.f, 0.35f, 1.f, (Uint8)(255.f * fade));
      } else {                    // Nước: xanh lam, mép sóng sáng
        float edge = std::fabs(d - ext) < 1.5f ? 255.f : 0.f;
        c = hsv(195.f, 0.8f, 0.9f - 0.3f * (d / kLayers), (Uint8)std::min(255.f, 180.f * fade + edge));
      }
      dot(r, (int)px, (int)py, c);
    }
  }
  (void)kPi;
}
}  // namespace oneall::fx
