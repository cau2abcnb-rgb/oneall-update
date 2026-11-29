# Changelog

## 1.2.3
- **Icon từng app** trong tab Ứng dụng (Lưới + Danh sách): đọc `icon`/`iconsel` trong `config.json`, rơi về `icon.png`; app không có/hỏng icon hiện khung chữ cái đầu. Trước đây `iconPath` được đọc nhưng chưa bao giờ được vẽ.
- Bộ giải PNG tự chứa `src/pngdec.{hpp,cpp}` (inflate + bộ lọc + Adam7 + thu nhỏ theo vùng). Không thêm phụ thuộc SDL2_image.
- Nạp icon dàn đều (tối đa 2/khung hình), cache texture theo cỡ, giới hạn file 3 MB / ảnh 1536 px.
- `config.json` đọc được `\uXXXX` (kể cả cặp surrogate) → UTF-8, nên tên app tiếng Việt ghi dạng escape hiển thị đúng.
- Test mới `tests/png_test.py` (448 ca, ASan/UBSan), thêm vào CI. Makefile/`build_zig.sh` thêm `pngdec`.
- **Lưu ý binary:** gói zip này đi kèm binary `oneall` build từ 1.2.2 (môi trường tạo gói không có Zig/SDL2 dev). Cần `sh build_zig.sh` hoặc chạy CI để có binary 1.2.3 mới hiện icon. Giao diện đã được chạy thử với libSDL2 thật trên màn hình ảo (x86_64), chưa chạy trên Brick.

## 1.2.2
- **Wi-Fi báo đúng trạng thái thật** (đọc từ kernel, không đoán): TẮT / BẬT chưa kết nối / BẬT có sóng chưa IP / đã kết nối (IP, dBm) / không thấy wlan / không xác định. Phân biệt rõ "tắt" với "chưa kết nối"; IP cũ còn sót khi rớt mạng không bị coi là đã kết nối; công tắc phần cứng (rfkill hard) được báo riêng.
- **Nút bật/tắt Wi-Fi:** phím **Y** ở Dashboard, hoặc Cài đặt > Hệ thống > Wi-Fi. `scripts/wifi.sh` đọc lại trạng thái thật sau khi làm và chỉ báo thành công khi kernel xác nhận.
- `wifi.conf.example`: lệnh bật/tắt riêng (`WIFI_ON_CMD`/`WIFI_OFF_CMD`) cho firmware khác cách làm mặc định.
- `oneall --wifi-status` in trạng thái dạng key=value.
- OTA không ghi đè `wifi.conf`, `wifi.result`.
- Sửa chữ tiếng Việt bị cắt đôi ký tự khi rút gọn chuỗi (vd. "ứng d▯.").
- Test mới `tests/wifi_test.sh` (29 kiểm tra), thêm vào CI.

## 1.2.1
- Sửa lỗi build ARM64: link thiếu `-lSDL2` trong `build_arm64.sh`.
- Makefile theo dõi phụ thuộc header (`-MMD -MP`).
- Thêm `build_zig.sh` (build aarch64 bằng Zig, kiểm tra glibc/libstdc++).
- OTA: bật kiểm tra chữ ký Ed25519 (`scripts/update_pubkey.hex`); từ chối version dạng `1..2`; guard `rm -rf`.
- Thêm bộ test `tests/ota_test.sh` và `tests/sign_test.py`.
- Công cụ ký dùng `cryptography` nếu có.
- `launch.sh` giữ log lần trước vào `oneall.log.1`.
- Bỏ đường dẫn font của dự án khác; sửa cảnh báo compiler.
- CI: job test (shellcheck, test OTA/ký, build Zig).
- Thêm LICENSE (MIT), `.gitignore`.

## 1.2.0
- Chọn nhiều app, quản lý app (yêu thích, nhóm, đổi tên), tab Công cụ, dashboard pin/Wi-Fi, OTA, chữ ký số (tùy chọn), RAM ảo.
