# One All — Báo cáo rà soát và hoàn thiện (v1.2.1 → v1.2.3)

## 1. Đã làm
**Lỗi build và mã nguồn**
- `build_arm64.sh`: sửa lỗi link (truyền `LDLIBS=` làm mất `-lSDL2`). Makefile dùng `EXTRA_LDLIBS`.
- Makefile: theo dõi phụ thuộc header (`-MMD -MP`), để đổi `theme.hpp` thì build lại đúng file.
- `src/ui.cpp`, `src/app_manager.cpp`: sửa cảnh báo compiler, xóa hàm không dùng, bỏ đường dẫn font của dự án khác (`TikTokLite`). Build host: 0 cảnh báo.
- **Mới:** `build_zig.sh` build binary ARM64 bằng Zig, tự kiểm tra phụ thuộc (không libstdc++, glibc ≤ 2.27). Đã chạy và đạt.
- `oneall` trong gói được thay bằng bản build từ Zig, từ đúng mã nguồn đã sửa.

**OTA và công cụ ký**
- `scripts/ota.sh`: chặn version kiểu `1..2`; guard `rm -rf` bằng `${DST:?}`.
- `OneAll_PC_Tools/oneall_sign.py`: dùng thư viện `cryptography` nếu có (đã đối chiếu: chữ ký giống hệt bản Python thuần), giữ bản Python thuần làm dự phòng.
- **Mới:** `tests/ota_test.sh` (10 trường hợp từ chối: sai sha256, không mới hơn, thiếu chữ ký, chữ ký sai, không phải ELF AArch64, VERSION sai, rollback không có backup…) và `tests/sign_test.py` (6 kiểm tra ký/xác minh). Cả hai đều đạt.

**Vận hành, tài liệu, CI**
- `launch.sh`: giữ log lần trước vào `oneall.log.1` thay vì xóa.
- `config.json`: nhãn đồng bộ `v1.2.0`.
- `.gitignore`: chặn commit khóa bí mật `*.key`, cấu hình máy, log, gói OTA.
- `.github/workflows/build.yml`: thêm job `test` (shellcheck, test OTA, test ký, build Zig) và giữ nguyên job build ARM64 cũ.
- README: sửa yêu cầu SDL, bỏ nhắc tới thư mục `previews/` không có trong gói, thêm mục build Zig, kiểm thử và tích hợp app đồng hành.
- shellcheck toàn bộ script: sạch (exit 0).

## 2. Đính chính so với báo cáo trước
Báo cáo trước ghi `WPE` và `ONE_ALL_WEB` là "dấu vết dự án khác". Đó là sai. README và `tools.sh` mô tả tích hợp có chủ đích (sao lưu dữ liệu trình duyệt, xem log, kiểm tra engine). Hai mục này được giữ nguyên và giờ được ghi rõ trong README là tùy chọn. Chỉ đường dẫn font `TikTokLite` là thừa và đã bỏ.

## 3. Đã kiểm chứng
- Build ARM64 bằng Zig: link thành công. Phụ thuộc: libSDL2, libc, libm, libpthread, libdl. glibc tối đa 2.27. Không libstdc++. Header ELF đúng (`aarch64`, 64-bit), khớp kiểm tra của ota.sh.
- `shellcheck`: không cảnh báo.
- Test OTA: 10/10. Test ký: 6/6.
- Build host (x86): 0 cảnh báo, đổi header thì build lại đúng.

## 4. Chưa kiểm chứng được (cần bạn làm)
1. **Chưa chạy trên TrimUI Brick thật.** Đây là việc quan trọng nhất. Mình đã cố chạy binary ARM64 bằng QEMU để thử, nhưng kho apt bị timeout nên không cài được.
2. **Binary Zig chưa được chạy thật ở bất kỳ môi trường nào.** Nó link đúng và đúng ABI theo kiểm tra, nhưng SDL trong build là stub chỉ dùng để link. Hành vi thật phụ thuộc libSDL2 của firmware. Nếu có lỗi, có thể khôi phục binary v1.2.0 gốc trong file bạn đã upload.
3. **Chữ ký OTA vẫn chưa bắt buộc** vì chưa có khóa công khai thật. Bước cần làm: `python3 OneAll_PC_Tools/oneall_sign.py keygen`, lưu khóa bí mật an toàn, rồi commit `scripts/update_pubkey.hex`.
4. ~~Giấy phép~~ — đã chốt ở mục 7 (MIT, có `LICENSE`). Thư viện bên thứ ba (Monocypher, DejaVu, stb_truetype) giữ giấy phép riêng.
5. ~~Phiên bản~~ — đã tăng ở các bản sau (hiện 1.2.3).
6. **Thư viện ký:** `cryptography` không có trong gói. Người ký cần cài `pip install cryptography`. Bản Python thuần vẫn chạy được nếu không cài.

## 5. Checklist thử trên máy thật
- [ ] App hiện trong menu Apps, mở và thoát bằng B không treo.
- [ ] Nút: D-pad, A, B, X, Y, L1/R1, Select, Start. Nếu lệch, sửa `joymap.conf`.
- [ ] Tiếng Việt có dấu hiển thị đúng; thử khi thiếu `assets/DejaVuSans.ttf`.
- [ ] Ẩn app → biến mất khỏi menu gốc; khôi phục bằng One All và bằng `ONE_ALL_RESTORE`.
- [ ] Đọc nhiệt độ, pin, Wi-Fi; ghi lại đường dẫn sysfs thật nếu firmware khác.
- [ ] RAM ảo 256 MB bật/tắt; kiểm tra `/proc/swaps`.
- [ ] OTA gói đúng có chữ ký → cài được; sai sha256/chữ ký → từ chối; bản mới lỗi → tự hoàn tác.

## 6. Cách chạy các kiểm thử
Từ thư mục `OneAll/`:
- `sh tests/ota_test.sh`
- `python3 tests/sign_test.py` (cần `cryptography`)
- `sh build_zig.sh` (cần `pip install ziglang` và `libsdl2-dev`)
- `sh build_arm64.sh` (chạy trong Ubuntu 20.04 hoặc Docker, như trước)

## 7. Quyết định đã chốt (bản 3)
- **Phiên bản 1.2.1** (sửa lỗi build/bảo mật, không thêm tính năng). Đã đồng bộ ở `common.hpp`, `VERSION`, `config.json`, README, binary.
- **Giấy phép MIT**, bản quyền ghi "AThu" (bạn đổi tên nếu khác). Thư viện bên thứ ba giữ giấy phép riêng, ghi trong LICENSE.
- **Khóa ký OTA đã tạo.** Khóa công khai `scripts/update_pubkey.hex` nằm trong gói, nên từ bản này **chỉ cài gói có chữ ký hợp lệ**. Đã kiểm chứng: khóa công khai khớp khóa bí mật và chữ ký xác minh được.
- **Khóa bí mật không nằm trong gói chia sẻ.** Nó được gửi riêng (`oneall_signing.key`). Ai có khóa này có thể phát hành bản cập nhật lên máy của người dùng: hãy cất ở chỗ an toàn, sao lưu ít nhất một bản, không đưa lên GitHub.
- Đã thêm `CHANGELOG.md`.

## 8. Vẫn cần bạn làm
1. Chạy trên TrimUI Brick thật theo checklist mục 5 (chưa làm được trong môi trường này).
2. Nếu binary Zig gây lỗi trên máy, khôi phục binary v1.2.0 gốc từ file đã upload, nhưng khi đó phải tự đổi `ONEALL_VERSION` lại cho khớp.

---

# Bổ sung v1.2.2 — Wi-Fi báo đúng + nút bật/tắt

**Đã làm:** đọc trạng thái Wi-Fi thật từ kernel (7 trạng thái, không đoán), phím Y ở Dashboard và mục Cài đặt > Hệ thống > Wi-Fi để bật/tắt, `scripts/wifi.sh` xác minh lại trạng thái sau khi làm, `wifi.conf.example` cho firmware khác cách. Binary ARM64 build lại bằng Zig (glibc ≤ 2.27, không libstdc++).

**Đã kiểm chứng:** `tests/wifi_test.sh` 29/29, `tests/ota_test.sh` 10/10, `tests/sign_test.py` đạt, shellcheck sạch, build host 0 cảnh báo, chạy giao diện thật bằng màn hình ảo (Y → tắt → Y → bật, ảnh chụp đúng).

**Chưa kiểm chứng (cần máy thật):** cách bật/tắt mặc định (`ip link` + `wpa_supplicant`) có khớp firmware TrimUI 1.1.1 hay không. Nếu không, đặt `WIFI_ON_CMD`/`WIFI_OFF_CMD` trong `wifi.conf`; One All sẽ báo Lỗi (không báo thành công giả) cho tới khi đúng.

**Việc của bạn:** phiên bản đã tăng lên 1.2.2. Muốn phát hành OTA phải ký lại gói bằng khóa bí mật của bạn (`oneall_sign.py sign`).

---

# Bổ sung v1.2.3 — Icon từng app

**Phát hiện:** `app_manager.cpp` đọc `"icon"` từ `config.json` vào `AppEntry.iconPath` nhưng không có đoạn nào dùng biến này, và gói không có bộ giải PNG (không `stb_image`/`SDL2_image`/zlib). Vì vậy icon từng app chưa bao giờ hiện. README cũng ghi rõ "Đổi icon riêng chưa có".

**Đã làm**
- `src/pngdec.{hpp,cpp}`: bộ giải PNG tự chứa (inflate, bộ lọc dòng, mọi kiểu màu/độ sâu bit, tRNS, Adam7, thu nhỏ theo vùng có trọng số alpha).
- `ui.cpp/ui.hpp`: `iconFor`/`drawIcon`/`clearIconCache`; vẽ icon trong Lưới (2/3/4 cột) và Danh sách (3 mức zoom); cache texture theo cỡ, tối đa 2 lần nạp/khung hình, thử lại icon lỗi sau 30 giây; icon lỗi/thiếu → khung chữ cái đầu.
- `app_manager.cpp`: đọc thêm `"iconsel"`; sửa `readField` để giải mã `\uXXXX` thành UTF-8 (trước đó tên tiếng Việt ghi dạng escape hiển thị sai).
- `Makefile`, `build_zig.sh`, CI, README, CHANGELOG, `VERSION`, `config.json` → 1.2.3.

**Đã kiểm chứng**
- `tests/png_test.py`: 448/448 (mọi kiểu màu × độ sâu bit × xen kẽ × bộ lọc × tRNS, file cắt cụt, 200 ca lật bit ngẫu nhiên, ASan + UBSan sạch). Hai `icon.png` thật trong gói giải ra **trùng từng byte** với Pillow.
- Biên dịch `-Wall -Wextra -Wpedantic`: 0 cảnh báo ở `ui.cpp`, `app_manager.cpp`, `pngdec.cpp` (dùng header SDL giả vì máy tạo gói không có header SDL2 dev).
- Chạy giao diện thật với libSDL2 (x86_64) trên màn hình ảo Xvfb, 9 app thử (icon 256×192, 128×128, 64×64, 192×192, không có file, PNG hỏng, không khai báo `icon`, có `iconsel`, app đang ẩn): ảnh chụp đúng ở Lưới 2/3/4 cột và Danh sách 3 mức; `iconsel` đổi icon khi chọn.
- Các test cũ vẫn đạt: OTA 10/10, Wi-Fi 29/29, ký đạt.

**Chưa kiểm chứng / cần bạn làm**
1. **Binary `oneall` trong gói vẫn build từ 1.2.2** (không có Zig và header SDL2 dev ở môi trường tạo gói, không có mạng). Phải build lại: `sh build_zig.sh` (hoặc để CI build) rồi chép `.zigbuild/oneall` đè lên `OneAll/oneall`. Binary cũ vẫn chạy bình thường nhưng **chưa có icon**, và `--version`/tiêu đề sẽ ghi 1.2.2 trong khi `VERSION` là 1.2.3.
2. Chưa chạy trên TrimUI Brick thật (SDL của firmware, hiệu năng nạp icon, vị trí ô icon trên màn thật).
3. Phát hành OTA 1.2.3 phải ký lại gói bằng khóa bí mật của bạn (`oneall_sign.py sign`).
4. `sign_test.py` và `build_zig.sh` cần `cryptography`/`ziglang` — chạy được ở máy bạn/CI.

---

# Bổ sung v1.2.4 — Wi-Fi báo sai + thanh sóng

**Triệu chứng:** máy đang kết nối Wi-Fi nhưng One All báo TẮT.

**Nguyên nhân khả dĩ nhất trong code:** `readWifi()` coi `rfkill` (soft hoặc hard = 1) là kết luận TẮT, ưu tiên hơn cả giao diện đang up + có sóng + có IP. Test cũ S6 còn *khẳng định* hành vi này. Chưa có log từ máy thật nên chưa chứng minh được đây đúng là nguyên nhân trên Brick của bạn; nó là cách duy nhất trong code dẫn tới "đang kết nối mà báo TẮT" (ngoài việc giao diện bị đọc là down).

**Đã làm:** đổi thứ tự ưu tiên (giao diện down = TẮT; rfkill chỉ thắng khi không có kết nối thật; mâu thuẫn thì tin kết nối thật và ghi `rfkill_conflict=1`), bỏ IP 169.254, chọn wlan hoạt động tốt nhất, thêm thanh sóng ở đầu màn hình (sáng/tối), ghi bằng chứng thô vào `oneall.log`.

**Đã kiểm chứng:** `tests/wifi_test.sh` 35/35; chạy giao diện thật bằng libSDL2 trên màn hình ảo với 4 trạng thái giả lập (kết nối + rfkill báo sai → xanh sáng; sóng yếu → 2 vạch; bật chưa kết nối → vàng; tắt → tối). Test PNG 448/448, OTA 10/10 vẫn đạt.

**Chưa kiểm chứng / cần bạn làm:**
1. Binary `oneall` trong gói vẫn build từ 1.2.2 → phải build lại (`sh build_zig.sh` hoặc CI) mới có icon, sửa Wi-Fi và thanh sóng.
2. Chưa chạy trên Brick thật. Nếu sau khi build lại vẫn báo sai, gửi `oneall_debug.log` (có `raw_flags`, `raw_operstate`, `raw_carrier`, `hard`, `soft`) để sửa đúng chỗ.
3. Phát hành OTA 1.2.4 phải ký lại gói bằng khóa bí mật.
