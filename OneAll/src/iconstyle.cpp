// Kiểu icon ứng dụng (v1.3.0). Xem iconstyle.hpp.
#include "iconstyle.hpp"
#include <algorithm>
#include <cmath>
#include <vector>
namespace oneall {
const char* const kIconStyleNames[kIconStyleCount] = {"Gốc", "iOS", "3D", "Kính", "Tròn", "iOS 26"};
namespace {
struct RGB { float r, g, b; };
struct Px { float r, g, b, a; };  // premultiplied (màu đã nhân alpha)

inline float clamp01(float v) { return v < 0.f ? 0.f : (v > 1.f ? 1.f : v); }
inline RGB mixc(RGB a, RGB b, float t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }

// Đặt màu thẳng c với độ phủ alpha lên canvas premultiplied.
inline void over(Px& d, RGB c, float alpha) {
  alpha = clamp01(alpha);
  if (alpha <= 0.f) return;
  const float ia = 1.f - alpha;
  d.r = c.r * alpha + d.r * ia;
  d.g = c.g * alpha + d.g * ia;
  d.b = c.b * alpha + d.b * ia;
  d.a = alpha + d.a * ia;
}
// Đặt lớp premultiplied s lên canvas.
inline void overPre(Px& d, const Px& s) {
  const float ia = 1.f - s.a;
  d.r = s.r + d.r * ia;
  d.g = s.g + d.g * ia;
  d.b = s.b + d.b * ia;
  d.a = s.a + d.a * ia;
}
// Khoảng cách có dấu tới hình chữ nhật bo góc (âm = bên trong).
float sdRoundRect(float px, float py, float cx, float cy, float hw, float hh, float r) {
  const float qx = std::fabs(px - cx) - (hw - r), qy = std::fabs(py - cy) - (hh - r);
  const float ox = std::max(qx, 0.f), oy = std::max(qy, 0.f);
  return std::sqrt(ox * ox + oy * oy) + std::min(std::max(qx, qy), 0.f) - r;
}
float sdCircle(float px, float py, float cx, float cy, float R) { return std::hypot(px - cx, py - cy) - R; }
// Độ phủ của một pixel theo khoảng cách có dấu: mép mịn rộng 1 px.
inline float coverOf(float sd) { return clamp01(0.5f - sd); }

// Lấy mẫu song tuyến (premultiplied) tại toạ độ pixel nguồn; tâm pixel nằm ở +0.5.
Px sampleSrc(const Image& s, float fx, float fy) {
  const float x = fx - 0.5f, y = fy - 0.5f;
  const int x0 = static_cast<int>(std::floor(x)), y0 = static_cast<int>(std::floor(y));
  const float tx = x - x0, ty = y - y0;
  Px acc{0, 0, 0, 0};
  for (int dy = 0; dy < 2; ++dy)
    for (int dx = 0; dx < 2; ++dx) {
      const int xi = std::clamp(x0 + dx, 0, s.w - 1), yi = std::clamp(y0 + dy, 0, s.h - 1);
      const float wgt = (dx ? tx : 1 - tx) * (dy ? ty : 1 - ty);
      const std::uint8_t* p = &s.rgba[(static_cast<size_t>(yi) * s.w + xi) * 4];
      const float a = p[3] / 255.f * wgt;
      acc.r += p[0] / 255.f * a;
      acc.g += p[1] / 255.f * a;
      acc.b += p[2] / 255.f * a;
      acc.a += a;
    }
  return acc;
}

// Màu trung bình (có trọng số alpha) của icon: dùng để nhuộm nhẹ nền ô.
RGB avgColor(const Image& s) {
  double r = 0, g = 0, b = 0, w = 0;
  for (size_t i = 0; i + 3 < s.rgba.size(); i += 4) {
    const double a = s.rgba[i + 3] / 255.0;
    r += s.rgba[i] * a;
    g += s.rgba[i + 1] * a;
    b += s.rgba[i + 2] * a;
    w += a;
  }
  if (w < 1e-3) return {0.5f, 0.5f, 0.55f};
  return {static_cast<float>(r / w / 255.0), static_cast<float>(g / w / 255.0), static_cast<float>(b / w / 255.0)};
}
}  // namespace

Image styleIcon(const Image& src, int style, int box) {
  if (style == 5 && box >= 8 && src.w > 0 && src.h > 0) {   // iOS 26: ô iOS + viền kính sáng, bóng loáng nửa trên
    Image im = styleIcon(src, 1, box);
    const Image base = im;
    const int r = box / 32 + 1;
    auto alpha = [&](int x, int y) { return x < 0 || y < 0 || x >= base.w || y >= base.h ? 0 : (int)base.rgba[(y * base.w + x) * 4 + 3]; };
    for (int y = 0; y < im.h; y++) for (int x = 0; x < im.w; x++) {
      if (!alpha(x, y)) continue;
      float k = y < im.h / 2 ? 0.22f * (1.f - 2.f * y / im.h) : 0.f;
      if (alpha(x - r, y) < 128 || alpha(x, y - r) < 128) k = 0.65f;
      else if (alpha(x + r, y) < 128 || alpha(x, y + r) < 128) k = 0.35f;
      for (int n = 0; n < 3; n++) { auto& v = im.rgba[(y * im.w + x) * 4 + n]; v = static_cast<unsigned char>(v + (255 - v) * k); }
    }
    return im;
  }
  if (style <= 0 || style >= kIconStyleCount || box < 8 || src.w <= 0 || src.h <= 0) return src;
  const int S = box;
  const bool isRound = style == 4, isGlass = style == 3, is3d = style == 2;
  const float m = S * 0.05f;                       // lề quanh ô
  const float x0 = m, x1 = S - m, y0 = m;
  const float y1 = is3d ? S - m - S * 0.08f : S - m;  // 3D chừa chỗ cho bóng đổ bên dưới
  const float cx = S * 0.5f, cy = (y0 + y1) * 0.5f;
  const float hw = (x1 - x0) * 0.5f, hh = (y1 - y0) * 0.5f;
  const float rad = isRound ? hw : 0.4474f * hw;   // bo góc kiểu iOS (~22% chiều rộng)
  const RGB white{1.f, 1.f, 1.f}, black{0.f, 0.f, 0.f};
  const RGB tint = mixc(avgColor(src), {0.35f, 0.38f, 0.46f}, 0.5f);
  const RGB dark = mixc({0.13f, 0.15f, 0.21f}, tint, 0.35f);    // nền tối ngả màu icon (iOS, 3D)
  const RGB light = mixc({0.93f, 0.95f, 0.98f}, tint, 0.25f);   // nền kính sáng
  const RGB ring = mixc({0.12f, 0.14f, 0.20f}, tint, 0.55f);    // nền tròn

  // Vùng nội dung: thu vừa (contain) trong ô, căn giữa.
  float cwid, chei;
  if (isRound) { cwid = chei = 2 * hw * 0.66f; }
  else { const float pad = 0.16f * (x1 - x0); cwid = (x1 - x0) - 2 * pad; chei = (y1 - y0) - 2 * pad; }
  const float sc = std::min(cwid / src.w, chei / src.h);
  const float dw = src.w * sc, dh = src.h * sc;
  const float ox = cx - dw * 0.5f, oy = cy - dh * 0.5f;

  std::vector<Px> cv(static_cast<size_t>(S) * S, Px{0, 0, 0, 0});
  for (int py = 0; py < S; ++py)
    for (int px = 0; px < S; ++px) {
      const float X = px + 0.5f, Y = py + 0.5f;
      Px& d = cv[static_cast<size_t>(py) * S + px];
      if (is3d) {  // bóng đổ: khung dịch xuống, mờ dần ra ngoài
        const float sd = sdRoundRect(X, Y, cx, cy + S * 0.06f, hw, hh, rad);
        over(d, black, clamp01(0.5f - sd / (S * 0.07f)) * 0.42f);
      }
      const float sd = isRound ? sdCircle(X, Y, cx, cy, hw) : sdRoundRect(X, Y, cx, cy, hw, hh, rad);
      const float tc = coverOf(sd);
      if (tc <= 0.f) continue;
      const float t = clamp01((Y - y0) / (y1 - y0));
      // Nền ô
      if (isGlass) over(d, light, 0.62f * tc);
      else if (isRound) {
        const float rr = clamp01(std::hypot(X - cx, Y - cy) / hw);
        over(d, mixc(mixc(ring, white, 0.20f), mixc(ring, black, 0.25f), rr), tc);
      } else {
        over(d, mixc(mixc(dark, white, 0.14f), mixc(dark, black, 0.12f), t), tc);
      }
      // Ánh sáng và phản chiếu
      if (!is3d) over(d, white, clamp01(1.f - (Y - y0) / ((y1 - y0) * 0.5f)) * (isGlass ? 0.10f : 0.16f) * tc);
      if (is3d) {
        over(d, white, clamp01(1.f - (Y - y0) / (S * 0.05f)) * 0.35f * tc);   // mép trên sáng
        over(d, black, clamp01(1.f - (y1 - Y) / (S * 0.06f)) * 0.30f * tc);   // mép dưới tối
      }
      if (isGlass) {  // vệt phản chiếu chéo góc trên-trái
        const float u = (X - x0) / (x1 - x0), v = (Y - y0) / (y1 - y0);
        over(d, white, clamp01(1.f - (u + v) * 0.9f) * 0.5f * tc);
      }
      // Nội dung (ảnh icon)
      if (X >= ox && X < ox + dw && Y >= oy && Y < oy + dh) overPre(d, sampleSrc(src, (X - ox) / sc, (Y - oy) / sc));
      // Viền mép khung
      const float band = clamp01(1.f - std::fabs(sd + 0.9f) / 0.9f);
      if (band > 0.f) {
        if (is3d) over(d, black, band * 0.35f);
        else over(d, white, band * (isGlass ? 0.70f : 0.35f));
      }
    }

  Image out;
  out.w = S;
  out.h = S;
  out.rgba.assign(static_cast<size_t>(S) * S * 4, 0);
  for (size_t i = 0; i < cv.size(); ++i) {
    const Px& p = cv[i];
    if (p.a <= 0.0005f) continue;
    const float inv = 1.f / p.a;
    std::uint8_t* o = &out.rgba[i * 4];
    o[0] = static_cast<std::uint8_t>(std::lround(clamp01(p.r * inv) * 255.f));
    o[1] = static_cast<std::uint8_t>(std::lround(clamp01(p.g * inv) * 255.f));
    o[2] = static_cast<std::uint8_t>(std::lround(clamp01(p.b * inv) * 255.f));
    o[3] = static_cast<std::uint8_t>(std::lround(clamp01(p.a) * 255.f));
  }
  return out;
}

Image makeIconImage(const Image& raw, int style, int box) {
  if (box <= 0 || raw.w <= 0 || raw.h <= 0) return Image{};
  if (style <= 0 || style >= kIconStyleCount) return fitBox(raw, box, box);
  const int c = std::max(8, static_cast<int>(std::lround(box * 0.62)));  // nội dung chiếm ~62% ô
  return styleIcon(fitBox(raw, c, c), style, box);
}
}  // namespace oneall
