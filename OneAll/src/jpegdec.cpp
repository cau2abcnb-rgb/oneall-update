// Bộ giải JPEG baseline cho ảnh nền (v1.3.0). Xem jpegdec.hpp.
#include "jpegdec.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>

namespace oneall {
namespace {

const int kZigzag[64] = {
    0,  1,  8,  16, 9,  2,  3,  10, 17, 24, 32, 25, 18, 11, 4,  5,  12, 19, 26, 33, 40, 48,
    41, 34, 27, 20, 13, 6,  7,  14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23,
    30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63};

struct Huff {
  bool ok = false;
  unsigned char vals[256];
  int maxcode[17];
  int valptr[17];
  int mincode[17];
};

struct Comp {
  int id = 0, h = 1, v = 1, tq = 0, td = 0, ta = 0;
  int cw = 0, ch = 0;      // kích thước hợp lệ của mặt phẳng (pixel)
  int stride = 0;          // số byte một hàng của mặt phẳng (đã làm tròn theo block)
  std::vector<std::uint8_t> plane;
  int pred = 0;            // bộ dự đoán DC
};

// Đọc bit từ dữ liệu entropy: bỏ byte đệm 00 sau FF, dừng ở marker.
struct Bits {
  const std::uint8_t* p = nullptr;
  const std::uint8_t* end = nullptr;
  std::uint32_t buf = 0;
  int n = 0;
  bool marker = false;

  void fill() {
    std::uint8_t b = 0;
    while (!marker && p < end) {
      std::uint8_t c = *p;
      if (c != 0xFF) { b = c; ++p; break; }
      std::uint8_t d = (p + 1 < end) ? p[1] : 0;
      if (d == 0x00) { b = 0xFF; p += 2; break; }   // FF 00 = byte dữ liệu FF
      if (d == 0xFF) { ++p; continue; }              // byte đệm FF
      marker = true;                                 // gặp marker (RSTn, EOI...): không đọc tiếp
      break;
    }
    buf = (buf << 8) | b;
    n += 8;
  }
  std::uint32_t bits(int k) {
    if (k <= 0) return 0;
    while (n < k) fill();
    n -= k;
    return (buf >> n) & ((1u << k) - 1u);
  }
  // Sau restart interval: bỏ bit còn lại trong byte, tìm marker RSTn rồi bỏ qua nó.
  void restart() {
    n = 0;
    buf = 0;
    marker = false;
    while (p + 1 < end) {
      if (p[0] != 0xFF) { ++p; continue; }
      std::uint8_t d = p[1];
      if (d == 0xFF) { ++p; continue; }
      if (d == 0x00) { p += 2; continue; }
      if (d >= 0xD0 && d <= 0xD7) { p += 2; return; }
      return;  // marker khác: để nguyên, không tiêu thụ
    }
  }
};

int huffDecode(Bits& br, const Huff& h) {
  int code = 0;
  for (int l = 1; l <= 16; ++l) {
    code = (code << 1) | static_cast<int>(br.bits(1));
    if (h.maxcode[l] >= 0 && code <= h.maxcode[l]) {
      int idx = h.valptr[l] + code - h.mincode[l];
      if (idx < 0 || idx > 255) return 0;
      return h.vals[idx];
    }
  }
  return 0;  // mã không hợp lệ: coi như 0 (ảnh hỏng sẽ hiện nhiễu nhẹ, không crash)
}

inline int extendSign(int v, int t) {
  if (t == 0) return 0;
  return v < (1 << (t - 1)) ? v - (1 << t) + 1 : v;
}

// Bảng cos cho IDCT 8x8: C[x][u] = c(u)/2 * cos((2x+1) u pi / 16), c(0)=1/sqrt2
struct IdctTable {
  float C[8][8];
  IdctTable() {
    const double pi = 3.14159265358979323846;
    for (int x = 0; x < 8; ++x)
      for (int u = 0; u < 8; ++u) {
        double cu = u == 0 ? 1.0 / std::sqrt(2.0) : 1.0;
        C[x][u] = static_cast<float>(0.5 * cu * std::cos((2 * x + 1) * u * pi / 16.0));
      }
  }
};
const IdctTable& idctTable() {
  static const IdctTable t;
  return t;
}

// IDCT tách đôi (hàng rồi cột). in: 64 hệ số theo thứ tự tự nhiên (hàng v, cột u).
void idct8x8(const float* in, std::uint8_t* out, int stride) {
  const float(*C)[8] = idctTable().C;
  float t[64];
  for (int v = 0; v < 8; ++v)
    for (int x = 0; x < 8; ++x) {
      float s = 0.f;
      for (int u = 0; u < 8; ++u) s += C[x][u] * in[v * 8 + u];
      t[v * 8 + x] = s;
    }
  for (int x = 0; x < 8; ++x)
    for (int y = 0; y < 8; ++y) {
      float s = 0.f;
      for (int v = 0; v < 8; ++v) s += C[y][v] * t[v * 8 + x];
      long val = std::lround(s + 128.f);
      out[y * stride + x] = static_cast<std::uint8_t>(val < 0 ? 0 : (val > 255 ? 255 : val));
    }
}

// Lấy mẫu một kênh cho vùng (x0..x1, y0..y1) của ảnh đầy đủ.
// - Vùng lớn hơn pixel của kênh (ảnh thu nhỏ, hoặc kênh Y): trung bình hộp.
// - Vùng nhỏ hơn pixel của kênh chroma (4:2:0 khi phóng to; linearOk=true): nội suy song tuyến tại tâm,
//   giống cách libjpeg "fancy upsampling", để mép màu không bị vuông.
float sampleComp(const Comp& c, int W, int H, double x0, double x1, double y0, double y1, bool linearOk) {
  const double fx = static_cast<double>(c.cw) / W, fy = static_cast<double>(c.ch) / H;
  const double bx = (x1 - x0) * fx, by = (y1 - y0) * fy;
  if (linearOk && (bx < 1.0 || by < 1.0)) {
    const double px = (x0 + x1) * 0.5 * fx - 0.5, py = (y0 + y1) * 0.5 * fy - 0.5;
    const int xa = std::clamp(static_cast<int>(std::floor(px)), 0, c.cw - 1);
    const int ya = std::clamp(static_cast<int>(std::floor(py)), 0, c.ch - 1);
    const int xb = std::min(xa + 1, c.cw - 1), yb = std::min(ya + 1, c.ch - 1);
    const float tx = static_cast<float>(std::clamp(px - xa, 0.0, 1.0));
    const float ty = static_cast<float>(std::clamp(py - ya, 0.0, 1.0));
    auto at = [&](int x, int y) { return static_cast<float>(c.plane[static_cast<size_t>(y) * c.stride + x]); };
    const float top = at(xa, ya) + (at(xb, ya) - at(xa, ya)) * tx;
    const float bot = at(xa, yb) + (at(xb, yb) - at(xa, yb)) * tx;
    return top + (bot - top) * ty;
  }
  int ix0 = static_cast<int>(std::floor(x0 * fx)), ix1 = static_cast<int>(std::ceil(x1 * fx));
  int iy0 = static_cast<int>(std::floor(y0 * fy)), iy1 = static_cast<int>(std::ceil(y1 * fy));
  ix0 = std::clamp(ix0, 0, c.cw - 1);
  iy0 = std::clamp(iy0, 0, c.ch - 1);
  ix1 = std::clamp(std::max(ix1, ix0 + 1), ix0 + 1, c.cw);
  iy1 = std::clamp(std::max(iy1, iy0 + 1), iy0 + 1, c.ch);
  std::uint64_t sum = 0;
  for (int y = iy0; y < iy1; ++y) {
    const std::uint8_t* row = &c.plane[static_cast<size_t>(y) * c.stride];
    for (int x = ix0; x < ix1; ++x) sum += row[x];
  }
  return static_cast<float>(sum) / static_cast<float>((ix1 - ix0) * (iy1 - iy0));
}

}  // namespace

bool decodeJpegCover(const std::vector<std::uint8_t>& d, int outW, int outH, Image& out, std::string& err) {
  if (outW <= 0 || outH <= 0 || outW > 4096 || outH > 4096) { err = "kích thước đích không hợp lệ"; return false; }
  const size_t N = d.size();
  if (N < 4 || d[0] != 0xFF || d[1] != 0xD8) { err = "không phải file JPEG"; return false; }

  std::uint16_t qt[4][64];
  bool qok[4] = {false, false, false, false};
  Huff dc[4], ac[4];
  int W = 0, H = 0, ncomp = 0, hmax = 1, vmax = 1, restartInt = 0;
  bool frame = false;
  Comp comp[3];
  auto be16 = [&](size_t i) -> unsigned { return (static_cast<unsigned>(d[i]) << 8) | d[i + 1]; };

  size_t pos = 2;
  bool scanned = false;
  while (pos + 1 < N && !scanned) {
    if (d[pos] != 0xFF) { ++pos; continue; }
    std::uint8_t m = d[pos + 1];
    if (m == 0xFF) { ++pos; continue; }
    pos += 2;
    if (m == 0x01 || (m >= 0xD0 && m <= 0xD7)) continue;  // marker không có độ dài
    if (m == 0xD9) break;                                  // EOI
    if (pos + 2 > N) { err = "JPEG bị cắt cụt"; return false; }
    size_t len = be16(pos);
    if (len < 2 || pos + len > N) { err = "JPEG: đoạn marker hỏng"; return false; }
    const size_t seg = pos + 2, segEnd = pos + len;

    switch (m) {
      case 0xDB: {  // DQT
        size_t p = seg;
        while (p < segEnd) {
          int pq = d[p] >> 4, tq = d[p] & 15;
          ++p;
          if (tq > 3) { err = "JPEG: bảng lượng tử sai"; return false; }
          const size_t need = pq ? 128 : 64;
          if (p + need > segEnd) { err = "JPEG: DQT bị cắt cụt"; return false; }
          for (int k = 0; k < 64; ++k) {
            if (pq) { qt[tq][k] = static_cast<std::uint16_t>(be16(p)); p += 2; }
            else { qt[tq][k] = d[p]; p += 1; }
          }
          qok[tq] = true;
        }
        break;
      }
      case 0xC4: {  // DHT
        size_t p = seg;
        while (p < segEnd) {
          int tc = d[p] >> 4, th = d[p] & 3;
          ++p;
          if (p + 16 > segEnd) { err = "JPEG: DHT bị cắt cụt"; return false; }
          int cnt[17];
          int total = 0;
          for (int l = 1; l <= 16; ++l) { cnt[l] = d[p + l - 1]; total += cnt[l]; }
          p += 16;
          if (total > 256 || p + static_cast<size_t>(total) > segEnd) { err = "JPEG: DHT sai"; return false; }
          Huff& h = tc ? ac[th] : dc[th];
          int code = 0, k = 0;
          for (int l = 1; l <= 16; ++l) {
            h.valptr[l] = k;
            h.mincode[l] = code;
            code += cnt[l];
            k += cnt[l];
            h.maxcode[l] = cnt[l] ? code - 1 : -1;
            code <<= 1;
          }
          for (int i = 0; i < total; ++i) h.vals[i] = d[p + i];
          p += total;
          h.ok = true;
        }
        break;
      }
      case 0xC0:
      case 0xC1: {  // SOF baseline / extended huffman
        if (frame) { err = "JPEG: nhiều khung ảnh"; return false; }
        if (segEnd - seg < 6) { err = "JPEG: SOF bị cắt cụt"; return false; }
        if (d[seg] != 8) { err = "JPEG: chỉ hỗ trợ 8-bit"; return false; }
        H = static_cast<int>(be16(seg + 1));
        W = static_cast<int>(be16(seg + 3));
        ncomp = d[seg + 5];
        if (W <= 0 || H <= 0 || static_cast<long>(W) * H > 25000000L) { err = "JPEG: kích thước ảnh không hợp lệ hoặc quá lớn"; return false; }
        if (ncomp != 1 && ncomp != 3) { err = "JPEG: chỉ hỗ trợ ảnh xám hoặc YCbCr (không CMYK)"; return false; }
        if (segEnd - seg < static_cast<size_t>(6 + ncomp * 3)) { err = "JPEG: SOF bị cắt cụt"; return false; }
        for (int i = 0; i < ncomp; ++i) {
          comp[i].id = d[seg + 6 + i * 3];
          comp[i].h = d[seg + 7 + i * 3] >> 4;
          comp[i].v = d[seg + 7 + i * 3] & 15;
          comp[i].tq = d[seg + 8 + i * 3] & 3;
          if (comp[i].h < 1 || comp[i].h > 4 || comp[i].v < 1 || comp[i].v > 4) { err = "JPEG: hệ số lấy mẫu sai"; return false; }
          hmax = std::max(hmax, comp[i].h);
          vmax = std::max(vmax, comp[i].v);
        }
        if (ncomp == 1) { comp[0].h = comp[0].v = 1; hmax = vmax = 1; }  // ảnh xám: luôn 1x1
        const int mcusX = (W + 8 * hmax - 1) / (8 * hmax), mcusY = (H + 8 * vmax - 1) / (8 * vmax);
        for (int i = 0; i < ncomp; ++i) {
          Comp& c = comp[i];
          c.cw = (W * c.h + hmax - 1) / hmax;
          c.ch = (H * c.v + vmax - 1) / vmax;
          const int bw = std::max(mcusX * c.h, (c.cw + 7) / 8), bh = std::max(mcusY * c.v, (c.ch + 7) / 8);
          c.stride = bw * 8;
          c.plane.assign(static_cast<size_t>(bw) * 8 * bh * 8, 0);
        }
        frame = true;
        break;
      }
      case 0xC2: case 0xC3: case 0xC5: case 0xC6: case 0xC7:
      case 0xC9: case 0xCA: case 0xCB: case 0xCD: case 0xCE: case 0xCF:
        err = (m == 0xC2) ? "JPEG progressive chưa được hỗ trợ (hãy lưu lại dạng baseline)" : "JPEG kiểu mã hóa này chưa được hỗ trợ";
        return false;
      case 0xDD:  // DRI
        if (segEnd - seg >= 2) restartInt = static_cast<int>(be16(seg));
        break;
      case 0xDA: {  // SOS: dữ liệu ảnh nằm ngay sau header
        if (!frame) { err = "JPEG: SOS trước SOF"; return false; }
        const int ns = d[seg];
        if (ns < 1 || ns > 3 || segEnd - seg < static_cast<size_t>(1 + ns * 2 + 3)) { err = "JPEG: SOS sai"; return false; }
        Comp* sc[3] = {nullptr, nullptr, nullptr};
        for (int i = 0; i < ns; ++i) {
          int cid = d[seg + 1 + i * 2], tdta = d[seg + 2 + i * 2];
          for (int k = 0; k < ncomp; ++k)
            if (comp[k].id == cid) { sc[i] = &comp[k]; comp[k].td = (tdta >> 4) & 3; comp[k].ta = tdta & 3; }
          if (!sc[i]) { err = "JPEG: SOS tham chiếu kênh không tồn tại"; return false; }
          if (!dc[sc[i]->td].ok || !ac[sc[i]->ta].ok || !qok[sc[i]->tq]) { err = "JPEG: thiếu bảng Huffman/lượng tử"; return false; }
        }
        // ---- giải mã dữ liệu entropy ----
        Bits br;
        br.p = d.data() + segEnd;
        br.end = d.data() + N;
        const int mcusX = ns == 1 ? (sc[0]->cw + 7) / 8 : (W + 8 * hmax - 1) / (8 * hmax);
        const int mcusY = ns == 1 ? (sc[0]->ch + 7) / 8 : (H + 8 * vmax - 1) / (8 * vmax);
        const int total = mcusX * mcusY;
        auto decodeBlock = [&](Comp& c, int bx, int by) {
          float coef[64];
          std::memset(coef, 0, sizeof(coef));
          const std::uint16_t* q = qt[c.tq];
          int t = huffDecode(br, dc[c.td]);
          int diff = t ? extendSign(static_cast<int>(br.bits(t)), t) : 0;
          c.pred += diff;
          coef[0] = static_cast<float>(c.pred) * q[0];
          for (int k = 1; k < 64;) {
            int rs = huffDecode(br, ac[c.ta]);
            int r = rs >> 4, s = rs & 15;
            if (s == 0) {
              if (r == 15) { k += 16; continue; }
              break;
            }
            k += r;
            if (k > 63) break;
            coef[kZigzag[k]] = static_cast<float>(extendSign(static_cast<int>(br.bits(s)), s)) * q[k];
            ++k;
          }
          idct8x8(coef, &c.plane[static_cast<size_t>(by) * 8 * c.stride + static_cast<size_t>(bx) * 8], c.stride);
        };
        for (int m2 = 0; m2 < total; ++m2) {
          if (restartInt > 0 && m2 > 0 && m2 % restartInt == 0) {
            br.restart();
            for (int i = 0; i < ncomp; ++i) comp[i].pred = 0;
          }
          const int mx = m2 % mcusX, my = m2 / mcusX;
          if (ns == 1) {
            decodeBlock(*sc[0], mx, my);
          } else {
            for (int s = 0; s < ns; ++s) {
              Comp& c = *sc[s];
              for (int v = 0; v < c.v; ++v)
                for (int h = 0; h < c.h; ++h) decodeBlock(c, mx * c.h + h, my * c.v + v);
            }
          }
        }
        scanned = true;
        break;
      }
      default:
        break;  // APPn, COM, DNL...: bỏ qua
    }
    if (!scanned) pos = segEnd;
  }
  if (!frame || !scanned) { err = "JPEG: không có dữ liệu ảnh"; return false; }

  // ---- phủ kín outW x outH rồi cắt giữa, đổi YCbCr -> RGB ----
  out.w = outW;
  out.h = outH;
  out.rgba.assign(static_cast<size_t>(outW) * outH * 4, 255);
  const double s = std::max(static_cast<double>(outW) / W, static_cast<double>(outH) / H);
  const double offX = (W * s - outW) / 2.0, offY = (H * s - outH) / 2.0;
  for (int j = 0; j < outH; ++j) {
    const double y0 = (offY + j) / s, y1 = (offY + j + 1) / s;
    for (int i = 0; i < outW; ++i) {
      const double x0 = (offX + i) / s, x1 = (offX + i + 1) / s;
      std::uint8_t* o = &out.rgba[(static_cast<size_t>(j) * outW + i) * 4];
      if (ncomp == 1) {
        float Y = sampleComp(comp[0], W, H, x0, x1, y0, y1, false);
        std::uint8_t g = static_cast<std::uint8_t>(std::clamp(std::lround(Y), 0L, 255L));
        o[0] = o[1] = o[2] = g;
      } else {
        float Y = sampleComp(comp[0], W, H, x0, x1, y0, y1, false);
        float cb = sampleComp(comp[1], W, H, x0, x1, y0, y1, true) - 128.f;
        float cr = sampleComp(comp[2], W, H, x0, x1, y0, y1, true) - 128.f;
        float r = Y + 1.402f * cr;
        float g = Y - 0.344136f * cb - 0.714136f * cr;
        float b = Y + 1.772f * cb;
        o[0] = static_cast<std::uint8_t>(std::clamp(std::lround(r), 0L, 255L));
        o[1] = static_cast<std::uint8_t>(std::clamp(std::lround(g), 0L, 255L));
        o[2] = static_cast<std::uint8_t>(std::clamp(std::lround(b), 0L, 255L));
      }
    }
  }
  return true;
}

}  // namespace oneall
