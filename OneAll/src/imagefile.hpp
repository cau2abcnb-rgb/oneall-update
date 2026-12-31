#pragma once
// Nạp ảnh nền (v1.3.0): JPG/JPEG (baseline) hoặc PNG -> RGBA đúng kích thước khung (phủ kín rồi cắt giữa).
#include "pngdec.hpp"
#include <string>
namespace oneall {
// Thu ảnh về đúng outW x outH: phủ kín khung (giữ tỉ lệ), cắt phần thừa đều hai bên, lọc hộp (box filter).
// Pixel trong suốt được đưa lên nền đen (alpha 255).
Image coverBox(const Image& src, int outW, int outH);
// Đọc file (tối đa 16 MB), nhận dạng theo chữ ký (không theo đuôi file), trả ảnh outW x outH.
bool loadBackgroundFile(const std::string& path, int outW, int outH, Image& out, std::string& err);
}  // namespace oneall
