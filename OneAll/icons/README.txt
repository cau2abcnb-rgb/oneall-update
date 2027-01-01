THƯ MỤC ICON CỦA ONE ALL (v1.3.0)
==================================

Thư mục này là nơi bạn THẢ icon riêng vào. One All đọc icon theo thứ tự sau,
dùng cái đầu tiên tìm được:

  1. icons/<tên thư mục app>.png       icon riêng cho đúng app đó (cao nhất)
                                        ví dụ: icons/RetroArch.png  (tên = tên thư mục app trong Apps/)
  2. icon của chính app                  (icon trong config.json của app, hoặc icon.png)
  3. icons/nhom-<nhóm>.png               icon riêng cho cả nhóm, khi app không có icon:
                                        nhom-game.png, nhom-tool.png, nhom-fix.png, nhom-other.png
  4. icons/default/<nhóm>.png            icon mẫu có sẵn (game, tool, fix, other)
  5. (không có gì)                       khung trống với chữ cái đầu của tên app
                                        (tắt được ở Cài đặt → Giao diện → Icon cho app không có icon)

Yêu cầu file:
  - Định dạng PNG (JPG chưa hỗ trợ cho icon).
  - Tối đa 3 MB, ảnh tối đa 1536 x 1536 px. Nên dùng ảnh vuông 256 x 256.
  - Nền trong suốt là đẹp nhất.

Kiểu hiển thị (iOS, 3D, Kính, Tròn) do One All tự dựng từ ảnh của bạn:
chọn ở Cài đặt → Giao diện → Kiểu icon ứng dụng. Icon thả vào đây dùng được với mọi kiểu.

Đổi icon nhanh:
  - Chép một file trong icons/default/ sang icons/nhom-game.png rồi sửa ảnh đó.
  - Hoặc đặt tên file theo thư mục app để riêng cho app đó.
  - Thư mục icons/ thay đổi ngay khi bạn thả file; icon lỗi hoặc thiếu sẽ được thử lại sau 30 giây.

Đổi icon của chính One All (launcher gốc):
  icons/default/launcher_ios.png, launcher_3d.png, launcher_glass.png, launcher_round.png
  là 4 bản icon One All theo 4 kiểu. Muốn dùng bản nào, chép đè lên ../icon.png
  (và ../icon_update.png nếu muốn giữ chấm đỏ khi có bản cập nhật; thường chỉ cần icon.png).

Lưu ý khi cập nhật One All (OTA):
  - File bạn thả trực tiếp trong icons/ (như RetroArch.png, nhom-game.png) được GIỮ LẠI.
  - Thư mục icons/default/ và file README này được cập nhật theo bản mới. Đừng sửa trong
    icons/default/ nếu muốn giữ: hãy chép sang icons/ rồi sửa ở đó.

Tái tạo bộ icon mẫu: python3 tools/make_default_icons.py (cần Pillow).
