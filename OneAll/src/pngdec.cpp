#include "pngdec.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace oneall {
namespace {

// ---------------------------------------------------------------- inflate (RFC 1951)
struct BitReader {
  const std::uint8_t* p;
  std::size_t n, pos{0};
  std::uint32_t buf{0};
  int cnt{0};
  bool err{false};
  BitReader(const std::uint8_t* d, std::size_t len) : p(d), n(len) {}
  int bits(int need) {
    if (need == 0) return 0;
    while (cnt < need) {
      if (pos >= n) { err = true; return 0; }
      buf |= static_cast<std::uint32_t>(p[pos++]) << cnt;
      cnt += 8;
    }
    int v = static_cast<int>(buf & ((1u << need) - 1u));
    buf >>= need;
    cnt -= need;
    return v;
  }
};

struct Huff {
  std::uint16_t count[16];
  std::uint16_t symbol[320];
};

bool buildHuff(Huff& h, const std::uint8_t* len, int n) {
  std::memset(h.count, 0, sizeof(h.count));
  for (int i = 0; i < n; i++) h.count[len[i]]++;
  if (h.count[0] == n) return true;  // không có mã nào: hợp lệ (vd. bảng khoảng cách rỗng)
  int left = 1;
  for (int l = 1; l <= 15; l++) {
    left <<= 1;
    left -= h.count[l];
    if (left < 0) return false;  // mã bị đăng ký quá mức
  }
  std::uint16_t offs[16];
  offs[1] = 0;
  for (int l = 1; l < 15; l++) offs[l + 1] = static_cast<std::uint16_t>(offs[l] + h.count[l]);
  for (int s = 0; s < n; s++)
    if (len[s] != 0) h.symbol[offs[len[s]]++] = static_cast<std::uint16_t>(s);
  return true;  // mã chưa đầy đủ vẫn chấp nhận; decode sẽ báo lỗi nếu gặp mã không có
}

int decodeSym(BitReader& br, const Huff& h) {
  int code = 0, first = 0, index = 0;
  for (int len = 1; len <= 15; len++) {
    code |= br.bits(1);
    if (br.err) return -1;
    int count = h.count[len];
    if (code - count < first) return h.symbol[index + (code - first)];
    index += count;
    first += count;
    first <<= 1;
    code <<= 1;
  }
  return -1;
}

const std::uint16_t kLBase[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
const std::uint16_t kLExt[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0};
const std::uint16_t kDBase[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577};
const std::uint16_t kDExt[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};

bool inflateCodes(BitReader& br, std::vector<std::uint8_t>& out, std::size_t cap, const Huff& lit, const Huff& dist) {
  for (;;) {
    int sym = decodeSym(br, lit);
    if (sym < 0 || br.err) return false;
    if (sym < 256) {
      if (out.size() >= cap) return false;
      out.push_back(static_cast<std::uint8_t>(sym));
    } else if (sym == 256) {
      return true;
    } else {
      sym -= 257;
      if (sym >= 29) return false;
      int len = kLBase[sym] + br.bits(kLExt[sym]);
      int ds = decodeSym(br, dist);
      if (ds < 0 || ds >= 30 || br.err) return false;
      std::size_t d = static_cast<std::size_t>(kDBase[ds]) + static_cast<std::size_t>(br.bits(kDExt[ds]));
      if (br.err || d > out.size() || out.size() + static_cast<std::size_t>(len) > cap) return false;
      std::size_t from = out.size() - d;
      for (int i = 0; i < len; i++) out.push_back(out[from + static_cast<std::size_t>(i)]);
    }
  }
}

bool inflateRaw(const std::uint8_t* data, std::size_t n, std::vector<std::uint8_t>& out, std::size_t cap) {
  BitReader br(data, n);
  int last;
  do {
    last = br.bits(1);
    int type = br.bits(2);
    if (br.err) return false;
    if (type == 0) {
      br.buf = 0;
      br.cnt = 0;  // bỏ các bit lẻ, về ranh giới byte
      if (br.pos + 4 > n) return false;
      unsigned len = data[br.pos] | (data[br.pos + 1] << 8);
      unsigned nlen = data[br.pos + 2] | (data[br.pos + 3] << 8);
      br.pos += 4;
      if (len != (~nlen & 0xFFFFu)) return false;
      if (br.pos + len > n || out.size() + len > cap) return false;
      out.insert(out.end(), data + br.pos, data + br.pos + len);
      br.pos += len;
    } else if (type == 1) {
      static Huff fl, fd;
      static bool ready = false;
      if (!ready) {
        std::uint8_t l[288];
        int i = 0;
        for (; i < 144; i++) l[i] = 8;
        for (; i < 256; i++) l[i] = 9;
        for (; i < 280; i++) l[i] = 7;
        for (; i < 288; i++) l[i] = 8;
        buildHuff(fl, l, 288);
        std::uint8_t dl[30];
        for (int k = 0; k < 30; k++) dl[k] = 5;
        buildHuff(fd, dl, 30);
        ready = true;
      }
      if (!inflateCodes(br, out, cap, fl, fd)) return false;
    } else if (type == 2) {
      int nlen = br.bits(5) + 257, ndist = br.bits(5) + 1, ncode = br.bits(4) + 4;
      if (br.err || nlen > 286 || ndist > 30) return false;
      static const std::uint8_t order[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
      std::uint8_t lengths[320];
      std::memset(lengths, 0, sizeof(lengths));
      for (int i = 0; i < ncode; i++) lengths[order[i]] = static_cast<std::uint8_t>(br.bits(3));
      if (br.err) return false;
      Huff lc;
      if (!buildHuff(lc, lengths, 19)) return false;
      int idx = 0;
      std::memset(lengths, 0, sizeof(lengths));
      while (idx < nlen + ndist) {
        int sym = decodeSym(br, lc);
        if (sym < 0 || br.err) return false;
        if (sym < 16) {
          lengths[idx++] = static_cast<std::uint8_t>(sym);
        } else {
          int rep, val = 0;
          if (sym == 16) {
            if (idx == 0) return false;
            val = lengths[idx - 1];
            rep = 3 + br.bits(2);
          } else if (sym == 17) {
            rep = 3 + br.bits(3);
          } else {
            rep = 11 + br.bits(7);
          }
          if (br.err || idx + rep > nlen + ndist) return false;
          while (rep--) lengths[idx++] = static_cast<std::uint8_t>(val);
        }
      }
      if (lengths[256] == 0) return false;  // thiếu mã kết thúc khối
      Huff lit, dist;
      if (!buildHuff(lit, lengths, nlen)) return false;
      if (!buildHuff(dist, lengths + nlen, ndist)) return false;
      if (!inflateCodes(br, out, cap, lit, dist)) return false;
    } else {
      return false;
    }
  } while (!last);
  return true;
}

// ---------------------------------------------------------------- PNG
inline std::uint32_t be32(const std::uint8_t* p) {
  return (static_cast<std::uint32_t>(p[0]) << 24) | (static_cast<std::uint32_t>(p[1]) << 16) | (static_cast<std::uint32_t>(p[2]) << 8) | p[3];
}

int paeth(int a, int b, int c) {
  int p = a + b - c, pa = std::abs(p - a), pb = std::abs(p - b), pc = std::abs(p - c);
  if (pa <= pb && pa <= pc) return a;
  if (pb <= pc) return b;
  return c;
}

struct Pass { int xs, ys, dx, dy; };

}  // namespace

bool decodePng(const std::vector<std::uint8_t>& data, Image& out, std::string& err, int maxDim) {
  out = Image{};
  static const std::uint8_t sig[8] = {0x89, 'P', 'N', 'G', 0x0D, 0x0A, 0x1A, 0x0A};
  if (data.size() < 8 + 25 || std::memcmp(data.data(), sig, 8) != 0) { err = "không phải PNG"; return false; }
  std::size_t pos = 8;
  std::uint32_t W = 0, H = 0;
  int depth = 0, ctype = -1, interlace = 0;
  bool haveHdr = false, haveEnd = false;
  std::vector<std::uint8_t> idat, plte, trns;
  while (pos + 12 <= data.size()) {
    std::uint32_t len = be32(&data[pos]);
    const std::uint8_t* t = &data[pos + 4];
    if (len > data.size() || pos + 12 + len > data.size()) { err = "chunk bị cắt"; return false; }
    const std::uint8_t* d = &data[pos + 8];
    if (std::memcmp(t, "IHDR", 4) == 0) {
      if (len != 13) { err = "IHDR sai"; return false; }
      W = be32(d); H = be32(d + 4);
      depth = d[8]; ctype = d[9];
      if (d[10] != 0 || d[11] != 0 || d[12] > 1) { err = "PNG không chuẩn"; return false; }
      interlace = d[12];
      haveHdr = true;
    } else if (std::memcmp(t, "PLTE", 4) == 0) {
      plte.assign(d, d + len);
    } else if (std::memcmp(t, "tRNS", 4) == 0) {
      trns.assign(d, d + len);
    } else if (std::memcmp(t, "IDAT", 4) == 0) {
      if (idat.size() + len > 3u * 1024u * 1024u) { err = "dữ liệu ảnh quá lớn"; return false; }
      idat.insert(idat.end(), d, d + len);
    } else if (std::memcmp(t, "IEND", 4) == 0) {
      haveEnd = true;
      break;
    }
    pos += 12 + len;
  }
  if (!haveHdr) { err = "thiếu IHDR"; return false; }
  if (idat.empty()) { err = "thiếu IDAT"; return false; }
  (void)haveEnd;  // một số file bị cắt IEND vẫn đọc được phần ảnh
  if (W == 0 || H == 0 || W > static_cast<std::uint32_t>(maxDim) || H > static_cast<std::uint32_t>(maxDim)) { err = "kích thước ảnh không hợp lệ/quá lớn"; return false; }
  int channels;
  switch (ctype) {
    case 0: channels = 1; if (depth != 1 && depth != 2 && depth != 4 && depth != 8 && depth != 16) { err = "độ sâu bit sai"; return false; } break;
    case 2: channels = 3; if (depth != 8 && depth != 16) { err = "độ sâu bit sai"; return false; } break;
    case 3: channels = 1; if (depth != 1 && depth != 2 && depth != 4 && depth != 8) { err = "độ sâu bit sai"; return false; } break;
    case 4: channels = 2; if (depth != 8 && depth != 16) { err = "độ sâu bit sai"; return false; } break;
    case 6: channels = 4; if (depth != 8 && depth != 16) { err = "độ sâu bit sai"; return false; } break;
    default: err = "kiểu màu không hỗ trợ"; return false;
  }
  if (ctype == 3 && (plte.size() < 3 || plte.size() % 3 != 0 || plte.size() > 768)) { err = "thiếu/sai bảng màu"; return false; }

  const int w = static_cast<int>(W), h = static_cast<int>(H);
  const int bitsPP = channels * depth;
  const int bpp = std::max(1, bitsPP / 8);

  static const Pass kPlain[1] = {{0, 0, 1, 1}};
  static const Pass kAdam[7] = {{0, 0, 8, 8}, {4, 0, 8, 8}, {0, 4, 4, 8}, {2, 0, 4, 4}, {0, 2, 2, 4}, {1, 0, 2, 2}, {0, 1, 1, 2}};
  const Pass* passes = interlace ? kAdam : kPlain;
  const int nPass = interlace ? 7 : 1;

  std::size_t expected = 0;
  for (int p = 0; p < nPass; p++) {
    int pw = (w - passes[p].xs + passes[p].dx - 1) / passes[p].dx;
    int ph = (h - passes[p].ys + passes[p].dy - 1) / passes[p].dy;
    if (pw <= 0 || ph <= 0) continue;
    expected += static_cast<std::size_t>(ph) * (1 + (static_cast<std::size_t>(pw) * bitsPP + 7) / 8);
  }

  // zlib: 2 byte header, bỏ 4 byte adler ở cuối (không kiểm tra)
  if (idat.size() < 7 || (idat[0] & 0x0F) != 8 || ((idat[0] << 8) | idat[1]) % 31 != 0 || (idat[1] & 0x20)) { err = "zlib không hợp lệ"; return false; }
  std::vector<std::uint8_t> raw;
  raw.reserve(expected);
  if (!inflateRaw(idat.data() + 2, idat.size() - 2, raw, expected)) { err = "giải nén thất bại"; return false; }
  if (raw.size() < expected) { err = "thiếu dữ liệu điểm ảnh"; return false; }

  out.w = w;
  out.h = h;
  out.rgba.assign(static_cast<std::size_t>(w) * h * 4, 0);

  // khóa trong suốt (tRNS) cho xám/RGB; bảng alpha cho bảng màu
  int keyG = -1, keyR = -1, keyGg = -1, keyB = -1;
  if (ctype == 0 && trns.size() >= 2) keyG = (trns[0] << 8) | trns[1];
  if (ctype == 2 && trns.size() >= 6) { keyR = (trns[0] << 8) | trns[1]; keyGg = (trns[2] << 8) | trns[3]; keyB = (trns[4] << 8) | trns[5]; }

  auto sample = [&](const std::uint8_t* row, int idx) -> int {
    if (depth == 8) return row[idx];
    if (depth == 16) return (row[idx * 2] << 8) | row[idx * 2 + 1];
    int perByte = 8 / depth, shift = 8 - depth * (idx % perByte + 1);
    return (row[idx / perByte] >> shift) & ((1 << depth) - 1);
  };
  const int maxv = (1 << depth) - 1;
  auto to8 = [&](int v) -> std::uint8_t {
    if (depth == 8) return static_cast<std::uint8_t>(v);
    if (depth == 16) return static_cast<std::uint8_t>(v >> 8);
    return static_cast<std::uint8_t>(v * 255 / maxv);
  };

  std::size_t off = 0;
  std::vector<std::uint8_t> prev, cur;
  for (int p = 0; p < nPass; p++) {
    const Pass& ps = passes[p];
    int pw = (w - ps.xs + ps.dx - 1) / ps.dx;
    int ph = (h - ps.ys + ps.dy - 1) / ps.dy;
    if (pw <= 0 || ph <= 0) continue;
    std::size_t rowBytes = (static_cast<std::size_t>(pw) * bitsPP + 7) / 8;
    prev.assign(rowBytes, 0);
    cur.assign(rowBytes, 0);
    for (int y = 0; y < ph; y++) {
      int ft = raw[off++];
      std::memcpy(cur.data(), &raw[off], rowBytes);
      off += rowBytes;
      switch (ft) {
        case 0: break;
        case 1: for (std::size_t i = bpp; i < rowBytes; i++) cur[i] = static_cast<std::uint8_t>(cur[i] + cur[i - bpp]); break;
        case 2: for (std::size_t i = 0; i < rowBytes; i++) cur[i] = static_cast<std::uint8_t>(cur[i] + prev[i]); break;
        case 3:
          for (std::size_t i = 0; i < rowBytes; i++) {
            int a = i >= static_cast<std::size_t>(bpp) ? cur[i - bpp] : 0;
            cur[i] = static_cast<std::uint8_t>(cur[i] + ((a + prev[i]) >> 1));
          }
          break;
        case 4:
          for (std::size_t i = 0; i < rowBytes; i++) {
            int a = i >= static_cast<std::size_t>(bpp) ? cur[i - bpp] : 0;
            int c = i >= static_cast<std::size_t>(bpp) ? prev[i - bpp] : 0;
            cur[i] = static_cast<std::uint8_t>(cur[i] + paeth(a, prev[i], c));
          }
          break;
        default: err = "bộ lọc dòng không hợp lệ"; out = Image{}; return false;
      }
      int oy = ps.ys + y * ps.dy;
      for (int x = 0; x < pw; x++) {
        int ox = ps.xs + x * ps.dx;
        std::uint8_t* px = &out.rgba[(static_cast<std::size_t>(oy) * w + ox) * 4];
        std::uint8_t r = 0, g = 0, b = 0, a = 255;
        if (ctype == 0) {
          int v = sample(cur.data(), x);
          r = g = b = to8(v);
          if (keyG >= 0 && v == keyG) a = 0;
        } else if (ctype == 2) {
          int vr = sample(cur.data(), x * 3), vg = sample(cur.data(), x * 3 + 1), vb = sample(cur.data(), x * 3 + 2);
          r = to8(vr); g = to8(vg); b = to8(vb);
          if (keyR >= 0 && vr == keyR && vg == keyGg && vb == keyB) a = 0;
        } else if (ctype == 3) {
          std::size_t i = static_cast<std::size_t>(sample(cur.data(), x));
          if (i * 3 + 2 < plte.size()) { r = plte[i * 3]; g = plte[i * 3 + 1]; b = plte[i * 3 + 2]; }
          if (i < trns.size()) a = trns[i];
        } else if (ctype == 4) {
          r = g = b = to8(sample(cur.data(), x * 2));
          a = to8(sample(cur.data(), x * 2 + 1));
        } else {
          r = to8(sample(cur.data(), x * 4));
          g = to8(sample(cur.data(), x * 4 + 1));
          b = to8(sample(cur.data(), x * 4 + 2));
          a = to8(sample(cur.data(), x * 4 + 3));
        }
        px[0] = r; px[1] = g; px[2] = b; px[3] = a;
      }
      prev.swap(cur);
    }
  }
  return true;
}

bool loadPngFile(const std::string& path, Image& out, std::string& err, std::size_t maxBytes) {
  out = Image{};
  std::FILE* f = std::fopen(path.c_str(), "rb");
  if (!f) { err = "không mở được file"; return false; }
  std::fseek(f, 0, SEEK_END);
  long n = std::ftell(f);
  std::fseek(f, 0, SEEK_SET);
  if (n <= 0 || static_cast<std::size_t>(n) > maxBytes) { std::fclose(f); err = "file rỗng hoặc quá lớn"; return false; }
  std::vector<std::uint8_t> buf(static_cast<std::size_t>(n));
  std::size_t got = std::fread(buf.data(), 1, buf.size(), f);
  std::fclose(f);
  if (got != buf.size()) { err = "đọc file lỗi"; return false; }
  return decodePng(buf, out, err);
}

Image fitBox(const Image& src, int maxW, int maxH) {
  if (src.w <= 0 || src.h <= 0 || maxW <= 0 || maxH <= 0) return Image{};
  double sc = std::min(static_cast<double>(maxW) / src.w, static_cast<double>(maxH) / src.h);
  if (sc >= 1.0) return src;
  Image o;
  o.w = std::max(1, static_cast<int>(src.w * sc + 0.5));
  o.h = std::max(1, static_cast<int>(src.h * sc + 0.5));
  o.rgba.assign(static_cast<std::size_t>(o.w) * o.h * 4, 0);
  for (int y = 0; y < o.h; y++) {
    int y0 = static_cast<int>(static_cast<long long>(y) * src.h / o.h);
    int y1 = std::max(y0 + 1, static_cast<int>(static_cast<long long>(y + 1) * src.h / o.h));
    for (int x = 0; x < o.w; x++) {
      int x0 = static_cast<int>(static_cast<long long>(x) * src.w / o.w);
      int x1 = std::max(x0 + 1, static_cast<int>(static_cast<long long>(x + 1) * src.w / o.w));
      unsigned long long sr = 0, sg = 0, sb = 0, sa = 0;
      unsigned cnt = 0;
      for (int yy = y0; yy < y1 && yy < src.h; yy++)
        for (int xx = x0; xx < x1 && xx < src.w; xx++) {
          const std::uint8_t* p = &src.rgba[(static_cast<std::size_t>(yy) * src.w + xx) * 4];
          sr += static_cast<unsigned long long>(p[0]) * p[3];
          sg += static_cast<unsigned long long>(p[1]) * p[3];
          sb += static_cast<unsigned long long>(p[2]) * p[3];
          sa += p[3];
          cnt++;
        }
      std::uint8_t* q = &o.rgba[(static_cast<std::size_t>(y) * o.w + x) * 4];
      if (sa > 0 && cnt > 0) {
        q[0] = static_cast<std::uint8_t>(sr / sa);
        q[1] = static_cast<std::uint8_t>(sg / sa);
        q[2] = static_cast<std::uint8_t>(sb / sa);
        q[3] = static_cast<std::uint8_t>(sa / cnt);
      }
    }
  }
  return o;
}

}  // namespace oneall
