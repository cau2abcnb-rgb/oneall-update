#pragma once
// Bộ giải JPEG nhỏ, tự chứa (không cần libjpeg/stb_image trên firmware), dùng cho ẢNH NỀN (v1.3.0).
// Hỗ trợ: baseline (SOF0) và extended huffman 8-bit (SOF1), 1 kênh (xám) hoặc 3 kênh (YCbCr),
// lấy mẫu tùy ý (4:2:0, 4:2:2, 4:4:4, ...), restart marker. KHÔNG hỗ trợ: progressive (SOF2),
// CMYK, 12-bit, arithmetic coding.
// Bộ nhớ: giữ mặt phẳng Y/Cb/Cr (~1,5 byte/pixel) rồi xuất thẳng ảnh đích, không dựng RGBA toàn cỡ.
#include "pngdec.hpp"
#include <cstdint>
#include <string>
#include <vector>
namespace oneall {
// Giải mã và đưa ảnh về đúng outW x outH theo kiểu "phủ kín rồi cắt giữa" (cover, như background-size: cover).
// Trả về RGBA alpha 255. err nhận thông báo tiếng Việt khi lỗi.
bool decodeJpegCover(const std::vector<std::uint8_t>& data, int outW, int outH, Image& out, std::string& err);
}  // namespace oneall
