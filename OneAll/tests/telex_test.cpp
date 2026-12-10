// Kiểm thử Telex (One All v1.8.5). Biên dịch và chạy từ thư mục gốc dự án:
//   g++ -std=c++17 -I src tests/telex_test.cpp -o /tmp/telex_test && /tmp/telex_test tests/telex_cases.txt
// telex_cases.txt sinh từ Relax/TikTokLite/telex.py (cột 1 = phím gõ, cột 2 = kết quả chuẩn),
// nên bản C++ phải cho đúng kết quả của bản Python.
#include "osk.hpp"
#include <cstdio>
#include <fstream>
#include <string>

static int fails = 0, passes = 0;
static void check(const std::string& name, bool ok, const std::string& got = "") {
  if (ok) ++passes;
  else { ++fails; std::printf("FAIL: %s (got '%s')\n", name.c_str(), got.c_str()); }
}

// Tìm (hàng, cột) của phím chữ/số trên bàn phím (hàng 0..3)
static bool locate(oneall::Osk& k, const std::string& ch, int& r, int& c) {
  for (r = 0; r < 4; ++r) {
    auto row = k.row(r);
    for (c = 0; c < (int)row.size(); ++c) if (row[c] == ch) return true;
  }
  return false;
}
static void tap(oneall::Osk& k, const std::string& ch) {
  int r, c;
  if (!locate(k, ch, r, c)) { std::printf("no key '%s'\n", ch.c_str()); ++fails; return; }
  k.r = r; k.c = c; k.handle(5);
}
static void tapSpecial(oneall::Osk& k, const std::string& name) {
  auto s = k.specials();
  for (int c = 0; c < (int)s.size(); ++c)
    if (s[c] == name) { k.r = 4; k.c = c; k.handle(5); return; }
  std::printf("no special '%s'\n", name.c_str()); ++fails;
}
static void typeWord(oneall::Osk& k, const std::string& w) {
  for (char ch : w) tap(k, std::string(1, ch));
}

int main(int argc, char** argv) {
  // 1) Khớp với telex.py trên bộ ca kiểm thử
  const char* path = argc > 1 ? argv[1] : "tests/telex_cases.txt";
  std::ifstream in(path);
  if (!in) { std::printf("cannot open %s\n", path); return 2; }
  std::string line;
  int n = 0;
  while (std::getline(in, line)) {
    auto tab = line.find('\t');
    if (tab == std::string::npos) continue;
    const std::string raw = line.substr(0, tab), want = line.substr(tab + 1);
    const std::u32string u(raw.begin(), raw.end());
    const std::string got = oneall::telex::toUtf8(oneall::telex::compose(u));
    ++n;
    check("compose '" + raw + "'", got == want, got + "  (mong: " + want + ")");
  }
  check("bo ca kiem thu day du", n > 300, std::to_string(n));

  // 2) Bàn phím: gõ bằng phím thật (chọn ô rồi nhấn A)
  {
    oneall::Osk k; k.begin("");
    typeWord(k, "vieetj");
    check("osk: vieetj -> việt", k.text == "việt", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    typeWord(k, "tieengs");
    tapSpecial(k, "Dấu cách");
    typeWord(k, "vieets");
    check("osk: 'tiếng viết' (co dau cach)", k.text == "tiếng viết", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    typeWord(k, "nhaf");
    k.handle(6);                                  // Xóa: bỏ phím 'f'
    check("osk: xoa lui 1 phim -> 'nha'", k.text == "nha", k.text);
    k.handle(6);
    check("osk: xoa lui 2 phim -> 'nh'", k.text == "nh", k.text);
  }
  {
    oneall::Osk k; k.begin("ban ");               // chuỗi có sẵn
    typeWord(k, "vieets");
    check("osk: noi tiep chuoi cu", k.text == "ban viết", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    k.handle(10);                                 // L1: tắt Telex
    check("osk: L1 tat Telex", !k.telex);
    typeWord(k, "vieets");
    check("osk: Telex tat -> giu nguyen phim", k.text == "vieets", k.text);
    k.handle(10);
    check("osk: L1 bat lai Telex", k.telex);
  }
  {
    oneall::Osk k; k.begin("");
    typeWord(k, "viet");                          // đang ghép dở
    k.handle(10);                                 // tắt giữa chừng: không được mất chữ
    check("osk: tat Telex giua tu giu chu da ghep", k.text == "viet", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    tapSpecial(k, "www.");                        // cụm nguyên văn, không ghép dấu
    typeWord(k, "google");                        // sau www. chữ giữ nguyên: không ghép "oo" thành "ô"
    check("osk: www.google", k.text == "www.google", k.text);
    tapSpecial(k, ".com");
    check("osk: them .com", k.text == "www.google.com", k.text);
    tapSpecial(k, "Dấu cách");
    typeWord(k, "vieets");                        // qua dấu cách: Telex ghép dấu lại
    check("osk: sau dau cach Telex tro lai", k.text == "www.google.com viết", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    k.handle(7);                                  // Shift bật: bàn phím hiện chữ hoa
    tap(k, "H");
    k.handle(7);                                  // Shift tắt
    typeWord(k, "oa");
    check("osk: Shift chu hoa -> Hoa", k.text == "Hoa", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    typeWord(k, "dduwowngf");
    check("osk: dduwowngf -> đường", k.text == "đường", k.text);
  }
  {
    oneall::Osk k; k.begin("");
    typeWord(k, "xin");
    tapSpecial(k, "Xong");
    check("osk: Xong tra ve 1", k.handle(12) == 1 && k.text == "xin", k.text);
  }
  // 3) Bỏ dấu để tìm kiếm
  using oneall::telex::foldVi;
  check("fold: Đường Việt", foldVi("Đường Việt") == "duong viet", foldVi("Đường Việt"));
  check("fold: ĂÂÊÔƠƯ", foldVi("ĂÂÊÔƠƯ") == "aaeoou", foldVi("ĂÂÊÔƠƯ"));
  check("fold: ASCII giu nguyen", foldVi("Music 2") == "music 2", foldVi("Music 2"));
  check("fold: Trò chơi == tro choi", foldVi("Trò chơi") == "tro choi", foldVi("Trò chơi"));
  check("fold: hoa == Hòa", foldVi("Hòa") == foldVi("hoa"));
  std::printf("%d passed, %d failed\n", passes, fails);
  return fails ? 1 : 0;
}
