#pragma once
// Ngôn ngữ giao diện (v1.4.0): Tiếng Việt (mặc định) hoặc English.
// Chuỗi tiếng Việt là khóa; tr() trả bản tiếng Anh khi gLang == kLangEn và có trong từ điển,
// nếu không có thì giữ nguyên tiếng Việt. Hàm UI::text() gọi tr() nên không cần sửa từng lời gọi.
#include <string>
namespace oneall {
enum Lang { kLangVi = 0, kLangEn = 1 };
extern Lang gLang;
std::string tr(const std::string& vi);
}  // namespace oneall
