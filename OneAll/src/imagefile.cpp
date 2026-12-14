// Nạp ảnh nền (v1.3.0). Xem imagefile.hpp.
#include "imagefile.hpp"
#include "jpegdec.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
namespace oneall {
namespace {
bool readWhole(const std::string& path, std::vector<std::uint8_t>& buf, size_t maxBytes, std::string& err) {
  std::FILE* f = std::fopen(path.c_str(), "rb");
  if (!f) { err = "không mở được file"; return false; }
  std::fseek(f, 0, SEEK_END);
  long n = std::ftell(f);
  std::fseek(f, 0, SEEK_SET);
  if (n <= 0) { std::fclose(f); err = "file rỗng"; return false; }
  if (static_cast<size_t>(n) > maxBytes) { std::fclose(f); err = "file quá lớn (tối đa 16 MB)"; return false; }
  buf.resize(static_cast<size_t>(n));
  size_t got = std::fread(buf.data(), 1, buf.size(), f);
  std::fclose(f);
  if (got != buf.size()) { err = "đọc file bị lỗi"; return false; }
  return true;
}
}  // namespace

Image coverBox(const Image& src, int outW, int outH) {
  Image out;
  out.w = outW;
  out.h = outH;
  out.rgba.assign(static_cast<size_t>(outW) * outH * 4, 0);
  if (src.w <= 0 || src.h <= 0 || outW <= 0 || outH <= 0) return out;
  const double s = std::max(static_cast<double>(outW) / src.w, static_cast<double>(outH) / src.h);
  const double offX = (src.w * s - outW) / 2.0, offY = (src.h * s - outH) / 2.0;
  for (int j = 0; j < outH; ++j) {
    const double y0 = (offY + j) / s, y1 = (offY + j + 1) / s;
    int iy0 = std::clamp(static_cast<int>(std::floor(y0)), 0, src.h - 1);
    int iy1 = std::clamp(std::max(static_cast<int>(std::ceil(y1)), iy0 + 1), iy0 + 1, src.h);
    for (int i = 0; i < outW; ++i) {
      const double x0 = (offX + i) / s, x1 = (offX + i + 1) / s;
      int ix0 = std::clamp(static_cast<int>(std::floor(x0)), 0, src.w - 1);
      int ix1 = std::clamp(std::max(static_cast<int>(std::ceil(x1)), ix0 + 1), ix0 + 1, src.w);
      double r = 0, g = 0, b = 0;
      for (int y = iy0; y < iy1; ++y)
        for (int x = ix0; x < ix1; ++x) {
          const std::uint8_t* p = &src.rgba[(static_cast<size_t>(y) * src.w + x) * 4];
          const double a = p[3] / 255.0;  // premultiplied: pixel trong suốt thành đen
          r += p[0] * a; g += p[1] * a; b += p[2] * a;
        }
      const double cnt = static_cast<double>((ix1 - ix0) * (iy1 - iy0));
      std::uint8_t* o = &out.rgba[(static_cast<size_t>(j) * outW + i) * 4];
      o[0] = static_cast<std::uint8_t>(std::clamp(std::lround(r / cnt), 0L, 255L));
      o[1] = static_cast<std::uint8_t>(std::clamp(std::lround(g / cnt), 0L, 255L));
      o[2] = static_cast<std::uint8_t>(std::clamp(std::lround(b / cnt), 0L, 255L));
      o[3] = 255;
    }
  }
  return out;
}

bool loadBackgroundFile(const std::string& path, int outW, int outH, Image& out, std::string& err) {
  std::vector<std::uint8_t> data;
  if (!readWhole(path, data, 16u * 1024u * 1024u, err)) return false;
  if (data.size() >= 8 && data[0] == 0x89 && data[1] == 'P' && data[2] == 'N' && data[3] == 'G') {
    Image im;
    if (!decodePng(data, im, err, 2048)) return false;  // PNG nền tối đa 2048 px (tiết kiệm RAM máy 1 GB)
    out = coverBox(im, outW, outH);
    return true;
  }
  if (data.size() >= 3 && data[0] == 0xFF && data[1] == 0xD8) return decodeJpegCover(data, outW, outH, out, err);
  err = "chỉ hỗ trợ JPG/JPEG (baseline) và PNG";
  return false;
}
}  // namespace oneall
