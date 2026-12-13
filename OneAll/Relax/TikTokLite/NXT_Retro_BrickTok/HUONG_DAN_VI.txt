# NXT Retro BrickTok 2.0 — Stock — Unified4 StatusFix1

Bản cài đầy đủ cho TrimUI Brick Pro chạy Stock. Dựa trên bản NX-Redux 2.0 StatusFix1 bạn đã xác nhận ổn: Native17 FullInstall + LoginCache Addon1. KHÔNG ghép PagingPatch1.

## Cài đặt

1. Thoát app, tắt máy trước khi tháo thẻ nhớ.
2. Giải nén ZIP. Chép thư mục Apps vào gốc thẻ. Mở tab Apps của Stock → NXT Retro BrickTok 2.0. Giữ tên Apps/NXT_Retro_BrickTok không có dấu cách.
3. Nâng cấp bằng cách chép đè tệp, giữ userdata. Không cần chép source, validation, docs và licenses lên thẻ để chạy.
4. Kết nối Wi-Fi trên ROM rồi vào Cài đặt TikTok trong BrickTok để đăng nhập QR. Thẻ/ROM mới chưa có phiên thì đăng nhập lại trên máy.

Dữ liệu và log: Apps/NXT_Retro_BrickTok/userdata. Gói cài không chứa dữ liệu tài khoản cá nhân.

## Tính năng giữ nguyên

- Giữ giao diện Unified4; nguyên khung/toàn màn hình, zoom/kéo khung, tua, pause, bài ảnh kèm nhạc và giới hạn tối đa 720p60.
- Đồng hồ, % pin thật, hiệu ứng sạc; % pin vẫn hiện khi sạc.
- Wi-Fi, tai nghe, DAC chỉ hiện khi xác nhận kết nối. Tai nghe dùng trạng thái cắm/rút hiện tại của kernel; cờ jack cũ không làm hiện icon. Không xác nhận được thì ẩn.
- Bảng âm lượng giữ hiện và cập nhật liên tục khi bấm/giữ phím, không nháy lại; tự ẩn khoảng 1,6 giây sau lần thao tác cuối.
- Giữ nguyên resolver, helper QR/login, bộ nạp Native17, decoder, xử lý màu và LoginCache Addon1. Hành vi tải thêm và giới hạn nguồn theo Native17, không có PagingPatch1.

## Âm lượng trên Stock

Stock đọc trực tiếp mức âm lượng hiện tại của ALSA. Dùng digital volume đảo chiều của codec và control Playback Volume tương thích của đầu ra. Không ghi mixer, không chạy amixer lặp hoặc thêm daemon; không đoán % khi không đọc được. Dùng SDL 2.26.1 mali-fbdev đi kèm để tránh SDL cũ của ROM.

## Phím

D-pad lên/xuống: video trước/tiếp. Trái/phải: tua. A: phát/tạm dừng. START: chọn tab. SELECT+A: toàn màn hình. SELECT+R1: xoay. SELECT+L1/R2: thu/phóng. SELECT+L2: đặt lại zoom. SELECT+D-pad: kéo khung. SELECT+Y: đổi lấp đầy/giữ khung. SELECT+B: cài đặt. SELECT+X: đăng nhập. MENU hai lần: thoát. Phím âm lượng do ROM điều khiển; BrickTok hiển thị mức đọc được.

## Kiểm tra

Build ARM64, kiểm tra QEMU bằng dữ liệu cục bộ: cắm/rút, pin/sạc, âm lượng liên tục, layout ngang/dọc, cài đặt, phát H.264/AAC, pause, tua, toàn màn hình, EOF; loader/thư viện và các nhánh launcher. Chạy đăng xuất thật của core Native17 trong fixture để kiểm tra giữ cài đặt/lịch sử và chu trình login-cache. Kiểm tra phục hồi CPU; Stock giữ marker chống ngủ đã có, xóa marker do app tạo khi thoát. ZIP có CRC và SHA-256 từng tệp.

Chưa có máy Brick Pro chạy Stock để kiểm chứng framebuffer, âm thanh/DAC, nhiệt độ hoặc đăng nhập/nạp TikTok trực tiếp. Kiểm tra mô phỏng không thay thế lần thử trên máy của bạn.

Nếu lỗi, gửi BrickTok.txt, bricktok.log, tiktok.log, web-health.log hoặc graphics.log trong thư mục dữ liệu, kèm thao tác gây lỗi. Không gửi cookies, session.json, mã SMS hoặc toàn bộ web-profile.
