// Xác minh chữ ký Ed25519 (Monocypher, BSD-2/CC0) cho gói cập nhật OTA.
// Dùng: oneall --verify <pubkey.hex> <chữ_ký.hex> <file_tuyên_bố>   → in "OK" và trả 0 nếu hợp lệ.
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
extern "C" {
#include "third_party/monocypher-ed25519.h"
}
namespace oneall {
namespace {
bool readHex(const std::string& path, size_t bytes, std::vector<uint8_t>& out) {
  std::ifstream f(path); if (!f) return false;
  std::string tok; f >> tok;
  if (tok.size() != bytes * 2) return false;
  out.clear();
  for (size_t i = 0; i < tok.size(); i += 2) {
    auto hv = [](char c) -> int { if (c >= '0' && c <= '9') return c - '0'; if (c >= 'a' && c <= 'f') return c - 'a' + 10; if (c >= 'A' && c <= 'F') return c - 'A' + 10; return -1; };
    int a = hv(tok[i]), b = hv(tok[i + 1]); if (a < 0 || b < 0) return false;
    out.push_back((uint8_t)(a * 16 + b));
  }
  return true;
}
}
int verifyMain(const std::string& pubPath, const std::string& sigPath, const std::string& msgPath) {
  std::vector<uint8_t> pk, sig;
  if (!readHex(pubPath, 32, pk)) { std::fprintf(stderr, "Khóa công khai không hợp lệ (cần 64 ký tự hex)\n"); return 2; }
  if (!readHex(sigPath, 64, sig)) { std::fprintf(stderr, "Chữ ký không hợp lệ (cần 128 ký tự hex)\n"); return 2; }
  std::ifstream m(msgPath, std::ios::binary); if (!m) { std::fprintf(stderr, "Không đọc được nội dung cần xác minh\n"); return 2; }
  std::string msg((std::istreambuf_iterator<char>(m)), {});
  if (msg.size() > 4096) { std::fprintf(stderr, "Nội dung quá dài\n"); return 2; }
  int rc = crypto_ed25519_check(sig.data(), pk.data(), (const uint8_t*)msg.data(), msg.size());
  if (rc == 0) { std::puts("OK"); return 0; }
  std::puts("BAD"); return 1;
}
}
