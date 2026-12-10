#pragma once
// Gõ Telex cho bàn phím ảo C++ (One All v1.8.5). Bản C++ của Relax/TikTokLite/telex.py,
// giữ nguyên quy tắc để hai bên cho cùng kết quả (kiểm thử: tests/telex_test.cpp).
//   s f r x j  = dấu sắc, huyền, hỏi, ngã, nặng   (gõ lại cùng phím = hủy dấu, ra chữ gốc)
//   z          = bỏ dấu thanh
//   aa ee oo   = â ê ô      aw ow uw = ă ơ ư      dd = đ
// Chỉ dùng phím a-z nên bàn phím không cần thêm nút chữ mới.
#include <string>
#include <vector>

namespace oneall {
namespace telex {

struct Vow {
  char32_t base;          // dạng gốc (chữ thường): a ă â e ê i o ô ơ u ư y
  const char32_t* low;    // 6 dạng: không dấu, sắc, huyền, hỏi, ngã, nặng
  const char32_t* up;     // cùng 6 dạng viết hoa
};

// Sinh từ bảng VOW của telex.py (không sửa tay để tránh sai ký tự).
inline const Vow* vowTable(size_t& n) {
  static const Vow t[12] = {
      {U'a', U"aáàảãạ", U"AÁÀẢÃẠ"},   {U'ă', U"ăắằẳẵặ", U"ĂẮẰẲẴẶ"},
      {U'â', U"âấầẩẫậ", U"ÂẤẦẨẪẬ"},   {U'e', U"eéèẻẽẹ", U"EÉÈẺẼẸ"},
      {U'ê', U"êếềểễệ", U"ÊẾỀỂỄỆ"},   {U'i', U"iíìỉĩị", U"IÍÌỈĨỊ"},
      {U'o', U"oóòỏõọ", U"OÓÒỎÕỌ"},   {U'ô', U"ôốồổỗộ", U"ÔỐỒỔỖỘ"},
      {U'ơ', U"ơớờởỡợ", U"ƠỚỜỞỠỢ"},   {U'u', U"uúùủũụ", U"UÚÙỦŨỤ"},
      {U'ư', U"ưứừửữự", U"ƯỨỪỬỮỰ"},   {U'y', U"yýỳỷỹỵ", U"YÝỲỶỸỴ"},
  };
  n = 12;
  return t;
}

// Tra dạng chữ thường của một ký tự: tìm vị trí trong bảng (bi = gốc, ti = dấu 0..5).
inline bool vowelOf(char32_t lowerCp, size_t& bi, int& ti) {
  size_t n; const Vow* t = vowTable(n);
  for (size_t i = 0; i < n; ++i)
    for (int j = 0; j < 6; ++j)
      if (t[i].low[j] == lowerCp) { bi = i; ti = j; return true; }
  return false;
}

inline bool isUpperCp(char32_t c) {
  if (c >= U'A' && c <= U'Z') return true;
  if (c == U'Đ') return true;
  size_t n; const Vow* t = vowTable(n);
  for (size_t i = 0; i < n; ++i)
    for (int j = 0; j < 6; ++j)
      if (t[i].up[j] == c) return true;
  return false;
}

inline char32_t lowerCp(char32_t c) {
  if (c >= U'A' && c <= U'Z') return c + 32;
  if (c == U'Đ') return U'đ';
  size_t n; const Vow* t = vowTable(n);
  for (size_t i = 0; i < n; ++i)
    for (int j = 0; j < 6; ++j)
      if (t[i].up[j] == c) return t[i].low[j];
  return c;
}

inline char32_t upperCp(char32_t c) {
  if (c >= U'a' && c <= U'z') return c - 32;
  if (c == U'đ') return U'Đ';
  size_t n; const Vow* t = vowTable(n);
  for (size_t i = 0; i < n; ++i)
    for (int j = 0; j < 6; ++j)
      if (t[i].low[j] == c) return t[i].up[j];
  return c;
}

inline bool isVowel(char32_t c) { size_t bi; int ti; return vowelOf(lowerCp(c), bi, ti); }

inline bool isModified(char32_t lc) {          // ă â ê ô ơ ư
  return lc == U'ă' || lc == U'â' || lc == U'ê' || lc == U'ô' || lc == U'ơ' || lc == U'ư';
}

// Phím dấu thanh -> số thứ tự dấu (s=1 f=2 r=3 x=4 j=5), không phải dấu = 0.
inline int toneOf(char32_t lc) {
  switch (lc) {
    case U's': return 1;
    case U'f': return 2;
    case U'r': return 3;
    case U'x': return 4;
    case U'j': return 5;
    default: return 0;
  }
}

inline bool anyVowel(const std::u32string& s) {
  for (char32_t c : s) if (isVowel(c)) return true;
  return false;
}

// Ghép một từ (chỉ phím ASCII) thành chữ có dấu. Logic khớp telex.py::_compose_word.
inline std::u32string composeWord(const std::u32string& raw) {
  std::u32string out;
  int tone = 0;
  for (char32_t ch : raw) {
    const bool up = (ch >= U'A' && ch <= U'Z');
    const char32_t low = lowerCp(ch);
    const char32_t last = out.empty() ? char32_t(0) : out.back();
    const char32_t lb = out.empty() ? char32_t(0) : lowerCp(last);
    auto put = [&](char32_t c) { out.push_back(up ? upperCp(c) : c); };

    const int tk = toneOf(low);
    if (tk && anyVowel(out)) {
      if (tone == tk) { tone = 0; put(low); }   // gõ lại cùng phím: hủy dấu, ra chữ gốc
      else tone = tk;
      continue;
    }
    if (low == U'z' && tone && anyVowel(out)) { tone = 0; continue; }
    if (low == U'd' && lb == U'd' && last == U'd') { out.back() = U'đ'; continue; }
    if (low == U'd' && lb == U'd' && last == U'D') { out.back() = U'Đ'; continue; }
    if ((low == U'a' || low == U'e' || low == U'o') && lb == low && !out.empty()) {
      const char32_t m = low == U'a' ? U'â' : (low == U'e' ? U'ê' : U'ô');
      out.back() = isUpperCp(last) ? upperCp(m) : m;
      continue;
    }
    if (low == U'w') {
      const long idx = (long)out.size() - 1;
      if (idx >= 0 && (lb == U'a' || lb == U'o' || lb == U'u')) {
        const char32_t m = lb == U'a' ? U'ă' : (lb == U'o' ? U'ơ' : U'ư');
        out[idx] = isUpperCp(last) ? upperCp(m) : m;
        if (lb == U'o' && idx >= 1 && lowerCp(out[idx - 1]) == U'u')   // "uơ" -> "ươ"
          out[idx - 1] = isUpperCp(out[idx - 1]) ? U'Ư' : U'ư';
        continue;
      }
      if (idx >= 0 && lb == U'ơ' && idx >= 1 && lowerCp(out[idx - 1]) == U'u') {
        out[idx - 1] = isUpperCp(out[idx - 1]) ? U'Ư' : U'ư';
        continue;
      }
      if (idx >= 0 && (lb == U'ă' || lb == U'ơ' || lb == U'ư')) { put(U'w'); continue; }  // ww -> w
      put(U'ư');
      continue;
    }
    put(low);
  }

  // Đặt dấu thanh lên đúng nguyên âm (quy tắc kiểu hiện đại: hòa, khỏe, thủy).
  if (tone) {
    std::vector<size_t> vi;
    for (size_t i = 0; i < out.size(); ++i) if (isVowel(out[i])) vi.push_back(i);
    if (vi.size() >= 2) {   // "qu" và "gi" coi như phụ âm
      const size_t f = vi[0];
      if (f >= 1 && ((lowerCp(out[f - 1]) == U'q' && lowerCp(out[f]) == U'u') ||
                     (lowerCp(out[f - 1]) == U'g' && lowerCp(out[f]) == U'i')))
        vi.erase(vi.begin());
    }
    if (!vi.empty()) {
      std::vector<size_t> mod;
      for (size_t i : vi) if (isModified(lowerCp(out[i]))) mod.push_back(i);
      size_t tgt;
      if (!mod.empty()) tgt = mod.back();
      else if (vi.size() == 1) tgt = vi[0];
      else if (vi.size() == 2) tgt = (vi[1] < out.size() - 1) ? vi[1] : vi[0];
      else tgt = vi[1];
      const char32_t c = out[tgt];
      size_t bi = 0; int ti = 0;
      vowelOf(lowerCp(c), bi, ti);
      size_t n; const Vow* t = vowTable(n);
      out[tgt] = isUpperCp(c) ? t[bi].up[tone] : t[bi].low[tone];
    }
  }
  return out;
}

// Ghép cả chuỗi phím (các từ cách nhau bằng dấu cách), giống telex.compose().
inline std::u32string compose(const std::u32string& raw) {
  std::u32string out, word;
  for (char32_t ch : raw) {
    if (ch == U' ') { out += composeWord(word); out += U' '; word.clear(); }
    else word.push_back(ch);
  }
  out += composeWord(word);
  return out;
}

// UTF-32 -> UTF-8 (chuỗi của bàn phím là UTF-8, như phần còn lại của One All).
inline std::string toUtf8(const std::u32string& s) {
  std::string o;
  for (char32_t c : s) {
    if (c < 0x80) o.push_back((char)c);
    else if (c < 0x800) { o.push_back((char)(0xC0 | (c >> 6))); o.push_back((char)(0x80 | (c & 0x3F))); }
    else if (c < 0x10000) {
      o.push_back((char)(0xE0 | (c >> 12))); o.push_back((char)(0x80 | ((c >> 6) & 0x3F)));
      o.push_back((char)(0x80 | (c & 0x3F)));
    } else {
      o.push_back((char)(0xF0 | (c >> 18))); o.push_back((char)(0x80 | ((c >> 12) & 0x3F)));
      o.push_back((char)(0x80 | ((c >> 6) & 0x3F))); o.push_back((char)(0x80 | (c & 0x3F)));
    }
  }
  return o;
}

// UTF-8 -> UTF-32 (bỏ qua byte lỗi).
inline std::u32string fromUtf8(const std::string& s) {
  std::u32string o;
  for (size_t i = 0; i < s.size();) {
    const unsigned char c = (unsigned char)s[i];
    size_t n = c < 0x80 ? 1 : (c >> 5) == 6 ? 2 : (c >> 4) == 14 ? 3 : (c >> 3) == 30 ? 4 : 1;
    if (i + n > s.size()) n = 1;
    char32_t cp = n == 1 ? c : (c & (0xFF >> (n + 1)));
    for (size_t k = 1; k < n; ++k) cp = (cp << 6) | ((unsigned char)s[i + k] & 0x3F);
    o.push_back(cp); i += n;
  }
  return o;
}

// Bỏ dấu và hạ chữ thường để so khớp tìm kiếm: "Đường Việt" -> "duong viet".
inline std::string foldVi(const std::string& s) {
  std::string o;
  for (char32_t c : fromUtf8(s)) {
    char32_t l = lowerCp(c);
    if (l == U'đ') l = U'd';
    size_t bi = 0; int ti = 0;
    if (l >= 0x80 && vowelOf(l, bi, ti)) {
      size_t n; const Vow* t = vowTable(n);
      switch (t[bi].base) {
        case U'ă': case U'â': l = U'a'; break;
        case U'ê': l = U'e'; break;
        case U'ô': case U'ơ': l = U'o'; break;
        case U'ư': l = U'u'; break;
        default: l = t[bi].base;
      }
    }
    o += toUtf8(std::u32string(1, l));
  }
  return o;
}

}  // namespace telex
}  // namespace oneall
