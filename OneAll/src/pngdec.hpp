#pragma once
// Bộ giải PNG nhỏ, tự chứa (không cần libpng/zlib/SDL2_image trên firmware).
// Hỗ trợ: mọi kiểu màu (xám, RGB, bảng màu, xám+alpha, RGBA), độ sâu 1/2/4/8/16 bit,
// tRNS, PNG xen kẽ (Adam7). Kết quả luôn là RGBA 8 bit (không nhân alpha trước).
#include <cstdint>
#include <string>
#include <vector>
namespace oneall {
struct Image {
  int w{0}, h{0};
  std::vector<std::uint8_t> rgba;  // w*h*4
};
// Giải mã PNG trong bộ nhớ. maxDim chặn ảnh quá lớn (tránh tốn RAM).
bool decodePng(const std::vector<std::uint8_t>& data, Image& out, std::string& err, int maxDim = 1536);
// Đọc file PNG (tối đa maxBytes) rồi giải mã.
bool loadPngFile(const std::string& path, Image& out, std::string& err, std::size_t maxBytes = 3u * 1024u * 1024u);
// Thu nhỏ vừa khung maxW x maxH, giữ tỉ lệ, lấy trung bình theo vùng (có trọng số alpha).
// Không phóng to: ảnh nhỏ hơn khung được giữ nguyên.
Image fitBox(const Image& src, int maxW, int maxH);
}  // namespace oneall
