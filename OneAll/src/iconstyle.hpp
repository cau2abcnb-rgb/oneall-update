#pragma once
// Kiểu icon ứng dụng (v1.3.0): 0 Gốc, 1 iOS (ô bo góc kiểu iOS), 2 3D (ô nổi có bóng), 3 Kính (ô trong mờ,
// phản chiếu), 4 Tròn. Dựng hoàn toàn trên CPU, không cần SDL, nên kiểm thử được trên máy thường.
#include "pngdec.hpp"
namespace oneall {
constexpr int kIconStyleCount = 5;
extern const char* const kIconStyleNames[kIconStyleCount];
// Dựng icon kiểu `style` trong khung box x box (RGBA, nền trong suốt). style 0 hoặc không hợp lệ: trả src.
Image styleIcon(const Image& src, int style, int box);
// Chuẩn bị ảnh icon để vẽ trong ô box x box: style 0 = thu vừa ô (như cũ); style khác = thu nhỏ rồi dựng kiểu.
Image makeIconImage(const Image& raw, int style, int box);
}  // namespace oneall
