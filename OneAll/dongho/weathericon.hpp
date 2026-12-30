// Icon thời tiết ĐỘNG theo mã WMO của Open-Meteo, vẽ thẳng vào bộ đệm ARGB (không cần file ảnh).
// Mỗi icon nằm gọn trong một ô vuông; t = thời gian (giây), gọi lại với t mới là ra khung hình kế.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace clk {
namespace wx {

enum Kind { kClear, kPartly, kCloudy, kFog, kDrizzle, kRain, kShower, kSnow, kStorm };
inline Kind kind(int c) {
  return c == 0 ? kClear : c <= 2 ? kPartly : c == 3 ? kCloudy : c <= 48 ? kFog : c <= 57 ? kDrizzle
    : c <= 67 ? kRain : c <= 77 ? kSnow : c <= 82 ? kShower : c <= 86 ? kSnow : kStorm;
}

// ---- khoảng cách tới hình (âm = bên trong)
inline float len(float x, float y) { return std::sqrt(x * x + y * y); }
inline float circle(float x, float y, float cx, float cy, float r) { return len(x - cx, y - cy) - r; }
inline float segment(float x, float y, float ax, float ay, float bx, float by) {
  const float vx = bx - ax, vy = by - ay, wx = x - ax, wy = y - ay;
  const float h = std::min(1.f, std::max(0.f, (wx * vx + wy * vy) / (vx * vx + vy * vy + 1e-6f)));
  return len(wx - vx * h, wy - vy * h);
}
struct Cloud {
  float x, y, w;   // tâm và bề ngang
  float dist(float px, float py) const {
    const float base = segment(px, py, x - .34f * w, y + .06f * w, x + .34f * w, y + .06f * w) - .16f * w;
    return std::min(base, std::min(circle(px, py, x - .17f * w, y - .08f * w, .19f * w),
                                   circle(px, py, x + .10f * w, y - .13f * w, .26f * w)));
  }
};

struct Pen {
  uint32_t* px; int W;
  int x0, y0, x1, y1;                       // chỉ vẽ trong ô của icon
  const Cloud* mask = nullptr; float gap = 0;   // mây đứng trước: chừa khe quanh mây
  // tô hình trong khung (l,t)-(r,b), mép làm mịn 1px
  template <class D> void fill(float l, float t, float r, float b, uint32_t c, float alpha, D dist) const {
    const int ax = std::max(x0, static_cast<int>(l) - 1), ay = std::max(y0, static_cast<int>(t) - 1);
    const int bx = std::min(x1, static_cast<int>(r) + 2), by = std::min(y1, static_cast<int>(b) + 2);
    for (int y = ay; y < by; y++)
      for (int x = ax; x < bx; x++) {
        const float fx = x + .5f, fy = y + .5f;
        float d = dist(fx, fy);
        if (d >= .5f) continue;
        if (mask) d = std::max(d, gap - mask->dist(fx, fy));
        const int k = static_cast<int>(std::min(1.f, .5f - d) * alpha * 256);
        if (k <= 0) continue;
        uint32_t& p = px[static_cast<size_t>(y) * W + x];
        int cr = p >> 16 & 255, cg = p >> 8 & 255, cb = p & 255;
        cr += (static_cast<int>(c >> 16 & 255) - cr) * k / 256;
        cg += (static_cast<int>(c >> 8 & 255) - cg) * k / 256;
        cb += (static_cast<int>(c & 255) - cb) * k / 256;
        p = 0xFF000000u | static_cast<uint32_t>(cr << 16 | cg << 8 | cb);
      }
  }
  void disc(float cx, float cy, float r, uint32_t c, float a = 1) const {
    fill(cx - r, cy - r, cx + r, cy + r, c, a, [=](float x, float y) { return circle(x, y, cx, cy, r); });
  }
  void stroke(float ax, float ay, float bx, float by, float r, uint32_t c, float a = 1) const {   // nét đầu tròn
    fill(std::min(ax, bx) - r, std::min(ay, by) - r, std::max(ax, bx) + r, std::max(ay, by) + r, c, a,
         [=](float x, float y) { return segment(x, y, ax, ay, bx, by) - r; });
  }
  void poly(const float (*v)[2], int n, uint32_t c, float a = 1) const {   // đa giác đặc
    float l = v[0][0], r = l, t = v[0][1], b = t;
    for (int i = 1; i < n; i++) { l = std::min(l, v[i][0]); r = std::max(r, v[i][0]); t = std::min(t, v[i][1]); b = std::max(b, v[i][1]); }
    fill(l, t, r, b, c, a, [=](float x, float y) {
      float d = 1e9f; bool inside = false;
      for (int i = 0, j = n - 1; i < n; j = i++) {
        d = std::min(d, segment(x, y, v[i][0], v[i][1], v[j][0], v[j][1]));
        if ((v[i][1] > y) != (v[j][1] > y) && x < v[i][0] + (y - v[i][1]) / (v[j][1] - v[i][1]) * (v[j][0] - v[i][0])) inside = !inside;
      }
      return inside ? -d : d;
    });
  }
  void cloud(const Cloud& k, uint32_t c) const {
    fill(k.x - .5f * k.w, k.y - .39f * k.w, k.x + .5f * k.w, k.y + .22f * k.w, c, 1, [&](float x, float y) { return k.dist(x, y); });
  }
};

inline float wave(double t, double speed, double phase = 0) { return static_cast<float>(std::sin(t * speed + phase)); }
inline float cycle(double t, double speed, double phase) { const double v = t * speed + phase; return static_cast<float>(v - std::floor(v)); }

inline void sun(const Pen& p, float x, float y, float r, double t) {
  const uint32_t c = 0xF4B63F;
  p.disc(x, y, r * (1 + .03f * wave(t, 2.4)), c);
  const float turn = static_cast<float>(std::fmod(t * 0.45, 6.283185307179586));
  for (int i = 0; i < 8; i++) {   // 8 tia xoay chậm, dài ngắn nhịp nhàng
    const float a = turn + i * .7853982f, dx = std::cos(a), dy = std::sin(a), end = r * (1.72f + .16f * wave(t, 3.0, i % 2 * 3.14));
    p.stroke(x + dx * r * 1.4f, y + dy * r * 1.4f, x + dx * end, y + dy * end, std::max(1.f, r * .12f), c);
  }
}
inline void moon(const Pen& p, float x, float y, float r, double t) {
  y += r * .07f * wave(t, 1.1);
  p.fill(x - r, y - r, x + r, y + r, 0xEBE2AE, 1, [=](float fx, float fy) {
    return std::max(circle(fx, fy, x, y, r), -circle(fx, fy, x + .5f * r, y - .36f * r, .86f * r));
  });
}
inline void stars(const Pen& p, float cx, float cy, float s, double t) {
  const float at[3][2] = {{.28f, -.24f}, {.22f, .12f}, {-.30f, -.32f}};
  for (int i = 0; i < 3; i++) {   // sao bốn cánh lấp lánh lệch pha
    const float x = cx + at[i][0] * s, y = cy + at[i][1] * s, k = .5f + .5f * wave(t, 2.2, i * 2.1);
    const float r = s * (.055f + .030f * k), q = r * .26f;
    const float v[8][2] = {{x, y - r}, {x + q, y - q}, {x + r, y}, {x + q, y + q}, {x, y + r}, {x - q, y + q}, {x - r, y}, {x - q, y - q}};
    p.poly(v, 8, 0xE3E9F4, .35f + .65f * k);
  }
}
// giọt mưa rơi lặp lại từ top xuống bot
inline void rain(const Pen& p, float cx, float s, float top, float bot, int n, double speed, float length, float radius, uint32_t c, double t,
                 bool apart = false) {       // apart: chừa giữa cho tia sét
  const float spread[5] = {-.22f, .04f, .26f, -.09f, .16f}, sides[3] = {-.27f, .27f, -.17f};
  const float* at = apart ? sides : spread;
  const double phase[5] = {0, .37, .71, .55, .18};
  for (int i = 0; i < n; i++) {
    const float f = cycle(t, speed, phase[i]), y = top + f * (bot - top - length), x = cx + at[i] * s - f * s * .05f;
    p.stroke(x, y, x - length * .3f, y + length, std::max(1.f, radius), c, std::min(1.f, std::min(f, 1 - f) * 8));
  }
}
inline void snow(const Pen& p, float cx, float s, float top, float bot, double t) {
  const float at[4] = {-.23f, -.04f, .13f, .28f};
  const double phase[4] = {0, .55, .2, .78};
  for (int i = 0; i < 4; i++) {
    const float f = cycle(t, .32, phase[i]), y = top + f * (bot - top), x = cx + at[i] * s + .035f * s * wave(t, 2.0, i * 1.7);
    const float r = s * .045f, a = std::min(1.f, std::min(f, 1 - f) * 7);
    for (int k = 0; k < 3; k++) {
      const float dx = std::cos(k * 1.0472f) * r, dy = std::sin(k * 1.0472f) * r;
      p.stroke(x - dx, y - dy, x + dx, y + dy, std::max(.8f, s * .011f), 0xE4EDF7, a);
    }
  }
}
inline void bolt(const Pen& p, float cx, float cy, float s, float alpha) {
  float v[7][2] = {{.02f, .02f}, {-.13f, .25f}, {-.01f, .25f}, {-.08f, .48f}, {.15f, .16f}, {.02f, .16f}, {.10f, .02f}};
  for (auto& q : v) { q[0] = cx + q[0] * s; q[1] = cy + q[1] * s; }
  p.poly(v, 7, 0xFFD64D, alpha);
}

// Vẽ một icon vào ô (left, top) cạnh size. night: trời tối -> trăng sao thay mặt trời.
inline void draw(uint32_t* px, int W, int H, int code, bool night, int left, int top, int size, double t) {
  Pen p{px, W, std::max(left, 0), std::max(top, 0), std::min(left + size, W), std::min(top + size, H)};
  const float s = static_cast<float>(size), cx = left + s / 2, cy = top + s / 2;
  const uint32_t white = 0xC6CFD9, grey = 0x75808E, dark = 0x606A78, blue = 0x58A6E8;
  auto sky = [&](float x, float y, float r, const Cloud& front) {   // mặt trời/trăng ló sau mây
    p.mask = &front; p.gap = s * .035f;
    if (night) moon(p, x - .02f * s, y - .03f * s, r * 1.35f, t); else sun(p, x, y, r, t);
    p.mask = nullptr;
  };
  switch (kind(code)) {
    case kClear:
      if (night) { stars(p, cx, cy, s, t); moon(p, cx - .05f * s, cy + .03f * s, .30f * s, t); }
      else sun(p, cx, cy, .23f * s, t);
      break;
    case kPartly: {
      const Cloud k{cx - .07f * s + .05f * s * wave(t, .9), cy + .15f * s, .70f * s};
      sky(cx + .15f * s, cy - .15f * s, .16f * s, k);
      p.cloud(k, white);
      break;
    }
    case kCloudy: {
      const Cloud back{cx + .11f * s - .035f * s * wave(t, .7, 1.0), cy - .11f * s, .62f * s};
      const Cloud front{cx - .06f * s + .045f * s * wave(t, .9), cy + .13f * s, .74f * s};
      p.mask = &front; p.gap = s * .035f; p.cloud(back, grey); p.mask = nullptr;
      p.cloud(front, white);
      break;
    }
    case kFog: {
      p.cloud(Cloud{cx + .03f * s * wave(t, .6), cy - .10f * s, .68f * s}, grey);
      for (int i = 0; i < 3; i++) {
        const float x = cx + .08f * s * wave(t, 1.3, i * 2.2), y = cy + (.14f + .13f * i) * s;
        p.stroke(x - .28f * s, y, x + .28f * s, y, std::max(1.f, .034f * s), 0xA7B1BD, 1 - .2f * i);
      }
      break;
    }
    case kDrizzle: {
      const Cloud k{cx + .025f * s * wave(t, .8), cy - .10f * s, .80f * s};
      rain(p, cx, s, cy + .11f * s, cy + .46f * s, 5, .75, .035f * s, .024f * s, 0x86C0EE, t);
      p.cloud(k, white);
      break;
    }
    case kRain: {
      const Cloud k{cx + .025f * s * wave(t, .8), cy - .10f * s, .80f * s};
      rain(p, cx, s, cy + .11f * s, cy + .45f * s, 4, 1.15, .11f * s, .028f * s, blue, t);
      p.cloud(k, white);
      break;
    }
    case kShower: {
      const Cloud k{cx - .09f * s + .025f * s * wave(t, .8), cy, .72f * s};
      sky(cx + .21f * s, cy - .21f * s, .13f * s, k);
      rain(p, cx - .04f * s, s, cy + .18f * s, cy + .45f * s, 3, 1.5, .11f * s, .028f * s, blue, t);
      p.cloud(k, white);
      break;
    }
    case kSnow: {
      const Cloud k{cx + .025f * s * wave(t, .8), cy - .10f * s, .80f * s};
      snow(p, cx, s, cy + .15f * s, cy + .43f * s, t);
      p.cloud(k, white);
      break;
    }
    case kStorm: {
      const float f = cycle(t, 1 / 2.4, 0);                       // chớp kép mỗi 2,4 giây
      const bool flash = f < .06f || (f > .11f && f < .19f);
      const Cloud k{cx + .02f * s * wave(t, .8), cy - .13f * s, .82f * s};
      rain(p, cx, s, cy + .08f * s, cy + .45f * s, 3, 1.6, .10f * s, .024f * s, blue, t, true);
      bolt(p, cx, cy, s, flash ? 1.f : .85f);
      p.cloud(k, flash ? grey : dark);
      break;
    }
  }
}

}  // namespace wx
}  // namespace clk
