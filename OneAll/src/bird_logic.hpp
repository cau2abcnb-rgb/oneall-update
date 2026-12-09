#pragma once
// Chim "Tổng quản" – phần logic thuần (không phụ thuộc SDL, dễ kiểm thử).
// Bước 1: chỉ hiển thị cảm xúc theo thời gian rảnh/pin/lỗi và các câu lẩm bẩm.
#include <cstdint>
#include <string>

namespace oneall {

enum class BirdMood : int { Happy = 0, Sad, Bored, Worried };

class BirdBrain {
public:
  // Gọi khi người dùng có thao tác (nút/D-pad) để reset thời gian rảnh.
  void touch(std::uint32_t now) { lastTouch_ = now; }
  // Số lỗi chưa xử lý (bước 3 sẽ đẩy số này vào từ bộ quét lỗi).
  void setErrorCount(int n) { errors_ = n < 0 ? 0 : n; }
  // Một câu chỉ lỗi cụ thể để chim nói khi buồn, ví dụ "Tên app: Thiếu thư viện .so".
  void setErrorNote(const std::string& s) { errNote_ = s; }

  // Gọi mỗi khung hình. batteryPct < 0 nghĩa là firmware không báo pin.
  void update(std::uint32_t now, int batteryPct, bool charging);

  BirdMood mood() const { return mood_; }
  bool musingVisible(std::uint32_t now) const { return now < musingEnd_ && !musing_.empty(); }
  const std::string& musing() const { return musing_; }
  bool blinking(std::uint32_t now) const { return (now % 4200u) < 160u; }
  int wingFrame(std::uint32_t now) const { return static_cast<int>((now / 380u) % 2u); }

private:
  unsigned rnd() { rng_ = rng_ * 1664525u + 1013904223u; return rng_ >> 8; }
  void pickMusing(BirdMood m, std::uint32_t idleMs);

  bool started_{false};
  std::uint32_t lastTouch_{0};
  std::uint32_t nextMusing_{0};
  std::uint32_t musingEnd_{0};
  int errors_{0};
  BirdMood mood_{BirdMood::Happy};
  std::string musing_;
  std::string errNote_;
  unsigned rng_{0x9E3779B9u};
};

}  // namespace oneall
