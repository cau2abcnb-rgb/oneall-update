# AThu - One All - v1.2.0

## Cài nhanh trên TrimUI Brick / Brick Pro (Stock OS)

1. Giải nén, chép **cả thư mục `OneAll`** vào thẻ SD thành `/mnt/SDCARD/Apps/ONE_ALL/` (phải có `oneall`, `launch.sh`, `config.json`, `assets/DejaVuSans.ttf`).
2. Khởi động lại/ vào lại menu **Apps** của MainUI, chọn **AThu - One All**.
3. Nếu không lên hình hoặc nút không nhận: mở `ONE_ALL/oneall.log` (nó ghi lỗi SDL, font và tên tay cầm). Muốn chỉnh nút, đổi `joymap.conf.example` thành `joymap.conf` và sửa số nút.


## Khôi phục mặc định (lối thoát an toàn) — mới

- **Trong One All:** bấm **START** (mở Cài đặt, con trỏ nằm ngay dòng đầu) → **A** → chọn **CÓ** → **A**. Mọi app đã ẩn sẽ hiện lại ngoài menu Apps của máy. Có hộp xác nhận, mặc định là KHÔNG.
- **Khi One All không lên được:** chép thêm thư mục `ONE_ALL_RESTORE` vào `/mnt/SDCARD/Apps/ONE_ALL_RESTORE/`. App này thuần shell, không cần binary `oneall`, và **không bao giờ bị One All ẩn**. Mở nó từ menu Apps là khôi phục ngay (không hỏi lại, vì mở nó đã là chủ ý). Kết quả ở `ONE_ALL_RESTORE/restore.log` và `/mnt/SDCARD/oneall_restore.log`.
- **Dòng lệnh:** `./oneall --restore-all` khôi phục không cần giao diện.
- App có sẵn `config.json` thì bị bỏ qua (giữ cả hai file), không ghi đè.
- Lưu ý: bản `oneall` ARM64 build lại, kiểm tra symbol/glibc (<= 2.27) giống bản gốc, nhưng **chưa chạy giao diện trên TrimUI Brick thật**.


## Chọn nhiều app / Chọn tất cả (mới ở v1.2)

Tab **Ứng dụng**: bấm **Y** vào chế độ chọn nhiều (ô `[ ]` hiện cạnh từng app) → **A** chọn/bỏ từng app, **X** chọn tất cả (bấm lại = bỏ hết), **SELECT** áp dụng, **B** thoát. Hộp xác nhận nói rõ "Ẩn N app, hiện lại M app": app đang hiện thì bị ẩn, app đang ẩn thì được hiện lại. Muốn hiện lại toàn bộ app đã ẩn: chọn tất cả → áp dụng, hoặc dùng "Khôi phục mặc định". (Phóng to giao diện giờ nằm ở Cài đặt; phím `-` vẫn thu nhỏ.)

## Cập nhật OTA (mới ở v1.2)

Từ v1.2 trở đi One All tự cập nhật. Lần cài v1.2 này làm bằng tay (chép thư mục như cũ).

1. **File cập nhật trên thẻ SD (tự động).** Chép file zip bản mới vào gốc thẻ SD với tên `oneall_update.zip` (hoặc `OneAll*.zip`, hoặc vào thư mục One All). Lần mở One All kế tiếp sẽ tự áp dụng nếu `VERSION` trong gói **mới hơn** bản đang cài. Zip xong được đổi tên `.applied` (không mới hơn → `.skipped`, lỗi → `.failed`). Tùy chọn: đặt kèm file `oneall_update.zip.sha256` để kiểm tra toàn vẹn.
2. **Qua mạng (tùy chọn).** Đổi `ota.conf.example` thành `ota.conf`, điền `OTA_URL` (bắt buộc `https://`) trỏ tới file văn bản 3 dòng `version=`, `url=`, `sha256=`. Có URL thì One All kiểm tra ngầm khi mở (`OTA_AUTO=0` để tắt). Cần máy có `curl` hoặc `wget` hỗ trợ HTTPS. Thiếu sha256 hoặc sai sha256 thì từ chối. Có thể thêm dòng tùy chọn `notes=` (ghi chú ngắn, chỉ để hiển thị, không được ký).
3. **Bằng tay:** Cài đặt → "Kiểm tra cập nhật One All (OTA)".

An toàn: chỉ nhận gói có `oneall` ELF AArch64 + `launch.sh` + `VERSION` mới hơn; chạy thử `oneall --version` trước khi cài; sao lưu bản cũ vào `.ota/backup`; không đụng `swap.cfg`, `joymap.conf`, `ota.conf`, log; nếu bản mới thoát lỗi ngay lần mở đầu thì `launch.sh` tự hoàn tác và mở lại bản cũ (phiên bản lỗi bị ghi nhớ để không cài lại). Log ở `ota.log`. Hoàn tác tay: `sh scripts/ota.sh rollback`.
Lưu ý bảo mật: gói đặt trên thẻ SD được tin cậy như người dùng tự chép; chưa có chữ ký số. Bản tải qua mạng chỉ được xác thực bằng HTTPS + sha256 từ cùng máy chủ.


## Quản lý app: yêu thích, bảo vệ, nhóm, đổi tên, tìm kiếm (mới ở v1.2)

Tab **Ứng dụng** → **X** mở menu tùy chọn cho app đang chọn:
- **★ Yêu thích**: ghim lên đầu danh sách.
- **Bảo vệ khỏi ẩn hàng loạt**: "Ẩn tất cả" và "Chọn nhiều" sẽ bỏ qua app này (ví dụ RetroArch). Vẫn có thể ẩn riêng lẻ bằng cách tắt bảo vệ trước. App `ONE_ALL_RESTORE` luôn được bảo vệ.
- **Nhóm**: Game / Công cụ / Fix / Khác. **Lọc nhóm** và **Tìm app** (bàn phím ảo, điều khiển bằng D-pad) ngay trong menu.
- **Đổi tên hiển thị** (bàn phím ảo; để trống = tên gốc), **Chuyển lên/xuống**, **Ẩn/Hiện**, đổi dạng **Lưới/Danh sách**.
Dữ liệu lưu ở `meta.tsv` (chỉ là file văn bản). Đổi icon riêng chưa có.

## Tab "Công cụ" (mới ở v1.2)

Tất cả việc thay đổi file đều có hộp xác nhận và hiện kết quả ngay trong khung báo cáo.
- **Sửa Loading**: xóa file `*cache*.db` đúng 0 byte trong Best/Emus/Roms (giống Fix_Loading).
- **Sửa D-pad RetroArch**: đặt nút D-pad 11–14 và `analog_dpad_mode` như Fix_Dpad, nhưng **sao lưu từng file** vào `OneAll_Backup/dpad_fix/current` trước khi sửa; có mục **Hoàn tác sửa D-pad**.
- **Chẩn đoán RetroArch (chỉ đọc)** và **Khôi phục RetroArch từ backup_orig**: One All **không** áp bản vá A523 của Fix_RetroArch (dành cho Smart Pro S, không phải Brick/A133). Khi có `ra64.bin.backup_orig` thì có thể khôi phục, bản hiện tại được giữ lại.
- **Sao lưu / Khôi phục cấu hình**: app đang ẩn, `meta.tsv`, `swap.cfg`, `joymap.conf`, `ota.conf`, dữ liệu trình duyệt → `/mnt/SDCARD/OneAll_Backup/config_<ngày giờ>/` (giữ 5 bản). Chép thư mục này sang thẻ SD khác để chuyển cấu hình.
- **Tự bật RAM ảo khi mở máy**: tạo `System/starts/02_oneall_swap.sh`. Chỉ dùng được nếu firmware có thư mục `System/starts` và thật sự chạy nó khi khởi động (Fix_Loading cũng dựa vào cơ chế này). Chưa kiểm chứng trên máy thật.
- **Mở trình duyệt WPE** (mới ở v1.3): chạy `Apps/WPE/launch.sh` (trình duyệt WPE WebKit). Thoát trình duyệt thì quay lại One All. Chưa cài WPE thì hiện thông báo, không lỗi.
- **Khởi động lại máy** / **Tắt máy** (mới ở v1.3): có hộp xác nhận (mặc định là KHÔNG). Chạy `sync` rồi `reboot`/`poweroff` (thử lần lượt `reboot`, `/sbin/reboot`, `/usr/sbin/reboot`, `busybox reboot`, cuối cùng là sysrq). Biến `ONEALL_DRYRUN=1` để thử mà không tắt máy thật. Chưa kiểm chứng trên máy thật.
- **Kiểm tra engine/ABI trình duyệt** (chỉ đọc), **Xem log** One All / OTA / RAM ảo / gỡ lỗi / trình duyệt.

## Dashboard: pin và Wi-Fi (mới ở v1.2)

Thẻ "Nhiệt độ · Pin · Wi-Fi" đọc `/sys/class/power_supply` và `/sys/class/net`, `/proc/net/wireless`. Nếu firmware không cung cấp thì hiện "firmware không báo".

## Chữ ký số cho OTA (mới ở v1.2)

Muốn bắt buộc chữ ký: trên máy tính chạy `python3 OneAll_PC_Tools/oneall_sign.py keygen` (làm một lần, **giữ kín và sao lưu `oneall_signing.key`**), chép `update_pubkey.hex` vào `OneAll/scripts/` rồi cài tay. Từ đó One All **chỉ** cài gói có chữ ký Ed25519 hợp lệ. Mỗi lần phát hành: `python3 oneall_sign.py sign OneAll_update.zip` → tạo `OneAll_update.zip.sig`; chép cả hai vào gốc thẻ SD (hoặc đưa `version/url/sha256/sig` lên máy chủ HTTPS). Chữ ký ràng buộc cả số phiên bản và sha256 nên không dùng lại gói cũ để hạ cấp. Gói mới không kèm khóa công khai vẫn giữ khóa cũ. Khóa bị mất = không phát hành OTA được nữa (phải cài tay). Bản gốc này **chưa kèm khóa công khai** nên chưa bắt buộc chữ ký cho tới khi bạn thêm khóa của bạn.
Ed25519 dùng Monocypher (BSD-2/CC0) trong `src/third_party/`.

## RAM ảo (tab Cài đặt)

Chọn mức 256 / 512 / 768 / 1024 / 2048 MB (có hộp xác nhận), hoặc "Tắt RAM ảo". Script `scripts/swap.sh` thử ZRAM trước (nếu kernel có), nếu không thì tạo file swap trong `/mnt/UDISK` hoặc `/mnt/SDCARD/.oneall`. Chỉ đụng vào swap do One All tạo; nếu máy đang có swap khác (vd. TCT ZRAM) thì từ chối và báo, bạn phải tắt cái đó trước. Mức đã chọn được lưu vào `swap.cfg` và áp dụng lại mỗi lần mở One All (chưa tự chạy lúc bật máy). Kết quả chi tiết ở `swap.log`.
Lưu ý: đây là swap, không phải RAM thật. Nó giúp app đỡ bị tắt khi hết RAM nhưng chậm hơn, và file swap ghi vào flash/thẻ nhớ nên làm mòn dần.

Bản `oneall` kèm sẵn là ARM64, chỉ cần `libSDL2-2.0.so.0` của firmware (chữ và nút bấm đã nhúng sẵn), glibc >= 2.27. Log nằm ở `ONE_ALL/oneall.log` và bản sao `/mnt/SDCARD/oneall_debug.log`.

Ứng dụng SDL2/C++ tối giản cho TrimUI/Linux ARM64: dashboard phần cứng đọc chỉ số, danh sách ứng dụng trong `/mnt/SDCARD/Apps`, thao tác ẩn/khôi phục cấu hình app có thể đảo ngược, chế độ lưới/danh sách và kiểm tra launcher tĩnh. Bản này **không tự cài daemon, không đụng nút Home/Menu, không bật swap, không dọn cache, không tải/ghi đè thư viện và không sửa cấu hình hệ thống**.

## Cây thư mục (rút gọn)

```text
OneAll/
├── config.json
├── launch.sh
├── Makefile
├── README.md
├── RAM_ZRAM.md
└── src/{common.hpp,main.cpp,ui.hpp,ui.cpp,
         app_manager.hpp,app_manager.cpp,
         system_monitor.hpp,system_monitor.cpp}
```

## Build ARM64

### Thiết bị mục tiêu đã được xác nhận

Theo thông tin thiết bị người dùng cung cấp: **TrimUI Brick**, SoC **A133Plus**, `aarch64`, RAM **1 GB**, firmware TrimUI **1.1.1**, `CFW_GLIBC=233`; màn hình **1024×768**, tỷ lệ **4:3**, không có analog stick. Kích thước UI hiện tại khớp độ phân giải này. Manifest xác nhận kiến trúc CPU nhưng **không** xác nhận ABI SDL/runtime cụ thể hay cách ánh xạ nút tay cầm.

Cần toolchain và sysroot **cùng ABI với firmware TrimUI**; không thể lấy các thư viện SDL của máy x86 làm thư viện chạy ARM. Đặc biệt, cần kiểm tra phiên bản glibc thực tế và có SDL2, SDL2_ttf, SDL2_image (development headers, pkg-config metadata và runtime libraries) tương thích trong sysroot trước khi build/phát hành.

```sh
make CROSS_COMPILE=aarch64-linux-gnu- SYSROOT=/path/to/trimui-sysroot
```

Nếu SDL2/SDL2_ttf/SDL2_image ở vị trí khác, cấu hình `PKG_CONFIG_LIBDIR`/`PKG_CONFIG_SYSROOT_DIR` hoặc override `PKG_CONFIG`, `CXX`, `SDL_CFLAGS`, `SDL_LIBS`. Cài đầy đủ thư viện runtime phù hợp trong thư mục `lib/` chỉ khi giấy phép và ABI cho phép. Chép thư mục ứng dụng vào `/mnt/SDCARD/Apps/ONE_ALL/`, đảm bảo `launch.sh` executable. Cấu trúc `config.json` của Stock OS cần kiểm tra trên firmware cụ thể.

## Điều khiển

D-pad di chuyển; A chọn/mở; B quay lại/thoát; Select ẩn/hiện app đang chọn ở tab Ứng dụng; X mở menu tùy chọn app (tab Ứng dụng); Y chọn nhiều (tab Ứng dụng) hoặc zoom vào (Cài đặt); L1/R1 chuyển 5 tab (Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ); Start mở Cài đặt. Có thể chọn mục “Thu nhỏ giao diện” trong Cài đặt để giảm zoom; phím `-` hoặc nút nhấn cần điều khiển trái cũng giảm zoom khi được SDL nhận diện. SDL phải nhận được tay cầm và quyền truy cập màn hình. Dashboard đọc `MemAvailable`, cảm biến thermal sysfs (không đảm bảo mọi firmware gắn cảm biến đó với CPU), dung lượng filesystem, trạng thái zram/swap (nếu kernel cung cấp).

Trong tab **Cài đặt**, “Ẩn tất cả” chỉ đổi tên `config.json` thành `config.json.oneall_hidden`; “Khôi phục tất cả” trả file về chỗ cũ nếu chưa có xung đột. Không xóa thư mục, ROM, save hoặc dữ liệu. Cần sao lưu thẻ SD trước khi thao tác hàng loạt.

Tab **Chẩn đoán** chỉ kiểm tra tĩnh. Chức năng “Sửa an toàn” chỉ áp dụng cho launcher `.sh` trong thư mục app: tạo `.oneall.bak`, chuẩn hóa CRLF và thêm quyền execute. Không có bảo đảm sửa được app lỗi runtime, thiếu BIOS/core, binary sai kiến trúc hay thư viện không tương thích.

## Giới hạn và điểm cần kiểm chứng

- Đây là mã nguồn prototype; đã có thể build/test host nếu SDL2 development libraries được cài, nhưng **chưa chạy trên TrimUI Brick thật**. Binary `oneall` kèm theo được build bằng GCC 9.4 trên Ubuntu 20.04 (aarch64, glibc tối đa 2.27); chỉ chạy thử trực tiếp trên host và giả lập ARM64 (chế độ dòng lệnh).
- Tên cảm biến nhiệt độ, node ZRAM, vị trí mount thẻ, tên nút SDL, quyền truy cập `SDL`, đường dẫn launcher và schema app drawer vẫn cần xác minh trên firmware thực tế.
- One All không vẽ overlay đè game khác; UI là SDL fullscreen khi app được mở.
- Ảnh trong `previews/` được chụp từ build host trên Xvfb 1024×768; số liệu RAM/nhiệt độ/lưu trữ là môi trường sandbox, không đại diện thông số TrimUI.
- Không kèm icon/logo vì chưa có file logo gốc trong yêu cầu. Có thể thêm `icon.png` sau khi nhận ảnh.
- OTA (v1.2) đã thử bằng gói giả và máy chủ cục bộ trong môi trường phát triển; chưa thử trên thiết bị thật. Chữ ký Ed25519 đã thử khớp giữa công cụ Python và bộ kiểm tra trong binary.

Xem [RAM_ZRAM.md](RAM_ZRAM.md) để biết giới hạn thực tế và quy trình kiểm tra an toàn.


## Cài đặt chung (giao diện) - bản mã nguồn mới
Tab **Cài đặt** nay là tùy chỉnh chung cho TOÀN BỘ app, lưu tự động vào `settings.conf` cạnh `launch.sh`:
- **Giao diện**: chế độ nền (Tối / Siêu tối / Sáng), 7 màu nhấn, độ bo góc, bật/tắt thanh hướng dẫn phím, dạng xem + cỡ hiển thị ứng dụng, đặt lại mặc định.
- **Hệ thống**: RAM ảo (tắt/256-2048 MB), kiểm tra OTA.
- **Bảo trì**: khôi phục mặc định, ẩn tất cả.
- Điều khiển: Lên/Xuống chọn danh mục -> A hoặc Phải để vào -> Trái/Phải đổi giá trị -> B quay lại. START mở nhanh Cài đặt.
- Mã nguồn: `src/theme.hpp` (bảng màu), `src/ui_settings.cpp` (giao diện Cài đặt). Cần biên dịch lại: `make CROSS_COMPILE=aarch64-linux-gnu-` (Makefile đã thêm ui_settings.cpp).

## Biên dịch lại (bắt buộc để có Cài đặt/Theme mới)
Máy Windows/Linux có Docker, mở terminal ở thư mục chứa `OneAll/`:
`docker run --rm -v "$PWD":/work -w /work/OneAll ubuntu:20.04 bash build_arm64.sh`
Xong sẽ có `OneAll/oneall` mới; chép đè lên `Apps/ONE_ALL/oneall` trên thẻ SD. Hoặc đẩy repo lên GitHub và chạy workflow `release-oneall` (xem HUONG_DAN_OTA_GITHUB.md).
