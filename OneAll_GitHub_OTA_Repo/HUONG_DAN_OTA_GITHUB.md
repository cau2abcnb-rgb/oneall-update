# OTA One All qua GitHub

## Cấu trúc repo (giải nén zip này rồi đẩy nguyên lên GitHub)
```
.github/workflows/release.yml   # build ARM64 + đóng gói + tạo Release nháp
OneAll/                         # ứng dụng (mã nguồn; KHÔNG kèm binary, do workflow build)
OneAll_PC_Tools/oneall_sign.py  # ký gói (chạy trên máy tính)
ONE_ALL_RESTORE/                # app khôi phục khẩn cấp
ota/latest.txt                  # manifest máy đọc (version=0.0.0 = chưa có bản mới)
```
Bản này là **v1.3.0**: thêm nút *Mở trình duyệt WPE*, *Khởi động lại máy*, *Tắt máy* (tab Công cụ).

## Thiết lập một lần
1. Tạo khóa ký: `python3 OneAll_PC_Tools/oneall_sign.py keygen`
   - `oneall_signing.key` = khóa BÍ MẬT: giữ kín, sao lưu, KHÔNG đưa lên GitHub (đã có trong .gitignore).
   - Chép `update_pubkey.hex` vào `OneAll/scripts/`.
2. Đẩy toàn bộ repo lên GitHub (nhánh `main`).
3. Vào Actions -> release-oneall -> Run workflow. Khi xong sẽ có Release NHÁP `v1.3.0` kèm `OneAll_update.zip`.
4. **Cài lần đầu lên máy:** tải `OneAll_update.zip` từ Release nháp, giải nén, đổi tên thư mục `OneAll` thành `ONE_ALL`, chép vào `Apps/` trên thẻ SD (cùng `ONE_ALL_RESTORE/`). Muốn dùng nút trình duyệt thì cần có thư mục `Apps/WPE/` (app WPE Browser).
5. Tạo `ota.conf` cạnh `launch.sh` trên thẻ SD:
```
OTA_URL=https://raw.githubusercontent.com/<user>/<repo>/main/ota/latest.txt
OTA_AUTO=1
```
(Nếu workflow lỗi, vẫn dùng được bản v1.2.0 gốc trong file RAR cũ.)

## Mỗi lần phát hành bản mới (ví dụ 1.3.1)
1. Sửa cho KHỚP: `OneAll/VERSION`, `ONEALL_VERSION` trong `OneAll/src/common.hpp`, và `label` trong `OneAll/config.json` (phải chứa `v1.3.1` hoặc `v1.3`). Workflow báo lỗi đỏ nếu lệch. Commit + push.
2. GitHub -> Actions -> release-oneall -> Run workflow (tạo Release NHÁP v1.3.1 kèm OneAll_update.zip).
3. Trên máy tính (tải zip về, ký, ghi luôn manifest):
```
gh release download v1.3.1 -p OneAll_update.zip
python3 OneAll_PC_Tools/oneall_sign.py sign OneAll_update.zip --out ota/latest.txt --notes "Mo ta ngan" --url https://github.com/<user>/<repo>/releases/download/v1.3.1/OneAll_update.zip
```
   `--notes` (tùy chọn) là ghi chú ngắn hiện trong thông báo trên máy (tối đa 120 ký tự, KHÔNG được ký, chỉ để hiển thị).
4. Commit + push `ota/latest.txt` (đã được lệnh trên ghi sẵn).
5. Bấm Publish release v1.3.1 (làm SAU bước 4).

Lưu ý: raw.githubusercontent.com cache ~5 phút; luôn dùng link có tag (không dùng latest/download).

## Thay đổi so với v1.2.0 gốc
- Mới v1.3.0: tab Công cụ có *Mở trình duyệt WPE*, *Khởi động lại máy*, *Tắt máy*.
- Workflow chuyển ra gốc repo, thay build.yml bằng release.yml; thêm kiểm tra VERSION / common.hpp / nhãn config.json / tag / glibc.
- Gói OTA không còn chứa `src/`, `Makefile`, `build_arm64.sh`.
- `scripts/ota.sh`: curl chỉ cho HTTPS (kể cả khi chuyển hướng); nhớ NHIỀU phiên bản từng lỗi; hỗ trợ `notes=` (đã lọc ký tự lạ).
- `launch.sh`: ghi nối tiếp bản lỗi vào `.ota/bad_version`.
- `oneall_sign.py`: thêm `--out`, `--notes`; `keygen --dir` tự tạo thư mục.
- `build_arm64.sh`: `strip` binary sau khi build.
- README: sửa phần mô tả build lỗi thời.
