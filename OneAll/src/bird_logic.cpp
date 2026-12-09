// Logic cảm xúc và câu lẩm bẩm của chim tổng quản (bước 1).
#include "bird_logic.hpp"
#include <algorithm>
#include <vector>

namespace oneall {

namespace {
const std::uint32_t kIdleBoredMs = 3u * 60u * 1000u;   // 3 phút không chạm → chán
const std::uint32_t kIdleLamentMs = 10u * 60u * 1000u; // 10 phút → than thân trách phận
const std::uint32_t kShowMs = 7000u;                    // thời gian hiện bong bóng

const std::vector<std::string> kHappy = {
  "Nắng đẹp quá, cánh chim cũng nhẹ hẫng hẳn ra.",
  "Hót một bài cho đời vui nào!",
  "Hôm nay máy chạy êm, chim cũng yên tâm ghê.",
  "Có ai chơi game không nhỉ, ta canh cho.",
};
const std::vector<std::string> kSad = {
  "Lại có chỗ lỗi rồi... thôi để ta xem.",
  "Làm chim canh gác khổ thật, lỗi nào cũng đổ lên đầu mình.",
  "Ôi thân chim, sửa mãi mà chưa xong.",
  "Ai cũng cần người lo cho, chim cũng vậy thôi.",
};
const std::vector<std::string> kBored = {
  "Im ắng quá... đếm từng giây cho đỡ buồn.",
  "Chẳng ai bấm gì cả. Chim cô đơn quá đi.",
  "Lên cành xuống cành mãi, mỏi cả cánh rồi.",
  "Đời chim ngồi một chỗ, biết nói chuyện với ai bây giờ.",
};
const std::vector<std::string> kLament = {
  "Mười phút rồi không ai ngó tới chim... thân phận quá.",
  "Chim sinh ra để bay, sao cứ phải ngồi đây mãi thế này.",
  "Ai rảnh thì qua trò chuyện với chim một chút nhé...",
};
const std::vector<std::string> kWorried = {
  "Pin sắp hết rồi, chim sợ tắt máy quá!",
  "Lo quá, cắm sạc giùm chim với.",
};
}  // namespace

void BirdBrain::update(std::uint32_t now, int batteryPct, bool charging) {
  if (!started_) {
    started_ = true;
    lastTouch_ = now;
    nextMusing_ = now + 4000u;
  }
  const std::uint32_t idle = now - lastTouch_;

  BirdMood m;
  if (errors_ > 0)                                        m = BirdMood::Sad;
  else if (batteryPct >= 0 && batteryPct <= 15 && !charging) m = BirdMood::Worried;
  else if (idle >= kIdleBoredMs)                          m = BirdMood::Bored;
  else                                                    m = BirdMood::Happy;

  if (m != mood_) {
    mood_ = m;
    nextMusing_ = now;  // đổi cảm xúc thì nói ngay một câu
  }

  if (now >= nextMusing_) {
    pickMusing(mood_, idle);
    musingEnd_ = now + kShowMs;
    nextMusing_ = now + 25000u + (rnd() % 45000u);  // 25–70 giây sau mới nói tiếp
  }
}

void BirdBrain::pickMusing(BirdMood m, std::uint32_t idleMs) {
  const std::vector<std::string>* pool = &kHappy;
  switch (m) {
    case BirdMood::Sad:
      if (!errNote_.empty() && (rnd() % 2u)) { musing_ = "Chim thấy lỗi ở " + errNote_ + ". Thương quá..."; return; }
      pool = &kSad;
      break;
    case BirdMood::Worried: pool = &kWorried; break;
    case BirdMood::Bored:
      pool = (idleMs >= kIdleLamentMs && (rnd() % 2u)) ? &kLament : &kBored;
      break;
    case BirdMood::Happy:   pool = &kHappy; break;
  }
  musing_ = (*pool)[rnd() % pool->size()];
}

}  // namespace oneall
