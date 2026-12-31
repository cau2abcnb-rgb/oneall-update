# AThu - One All - v2.12.0

## Cài nhanh trên TrimUI Brick / Brick Pro (Stock OS)

1. Giải nén, chép **cả thư mục `OneAll`** vào thẻ SD thành `/mnt/SDCARD/Apps/ONE_ALL/` (phải có `oneall`, `launch.sh`, `config.json`, `assets/DejaVuSans.ttf`).
   Muốn chim bay ra menu máy ngay từ lần bật máy đầu tiên: chép thêm thư mục **`System`** của gói vào gốc thẻ SD (chứa `System/starts/03_oneall_chim.sh`; mở One All một lần cũng tự tạo file này). Tắt chim: tạo file `chimbay/off`.
2. Khởi động lại/ vào lại menu **Apps** của MainUI, chọn **AThu - One All**.
3. Nếu không lên hình hoặc nút không nhận: mở `ONE_ALL/oneall.log` (nó ghi lỗi SDL, font và tên tay cầm). Muốn chỉnh nút, đổi `joymap.conf.example` thành `joymap.conf` và sửa số nút.


### Đổi chim thành Phượng hoặc Rồng
**Cài đặt → Giao diện → Con vật bay ở menu máy**: Chim · Phượng (chim lông cầu vồng) · Rồng (◄ ► hoặc A). Chim trong app (ổ báo lỗi, chat, Tổng quản) đổi **ngay**; chim ngoài menu máy đổi sau khi thoát One All. Cả ba có đủ biểu cảm (vui, nháy mắt, buồn, chán, nghĩ, nói). Lựa chọn lưu ở `chimbay/skin` và **không bị mất** khi cập nhật hoặc chép đè gói mới (gói chỉ kèm `chimbay/skin.default` = mặc định của bản cài mới). Tự đổi bằng tay: ghi `chim`, `phuong` hoặc `rong` vào `chimbay/skin`.

## Mới ở v1.8.2 (Chim AThu bay quanh ổ báo lỗi, nói lỗi trong bong bóng)

- **App lỗi hoặc crash** thì chim rời ổ (ổ để trống), **bay vòng số 8 quanh ổ** rồi đậu lại cạnh ổ và **nói lỗi** trong bong bóng thoại (chữ chạy từng chữ, chim nhép miệng). Có dấu **!** đỏ trên chim và thanh đếm ngược tự đóng.
- Báo ngay khi app thoát lỗi: tín hiệu (SIGSEGV, SIGKILL = hết RAM, SIGABRT...), mã 126/127 (thiếu quyền/thiếu file), hoặc thoát mã lỗi chỉ vài giây sau khi mở. App thoát mã lỗi thường sau khi đã chạy lâu, hoặc do bạn tự tắt (SIGTERM), thì chỉ hiện thông báo chữ như cũ, chim không bay.
- Lỗi do **Tổng quản** quét thấy (log app, hết RAM, đầy thẻ, quá nóng, app thiếu launch script) cũng được chim báo: lấy từ `.guard/alert.tsv` mà `guard.sh` ghi. Mỗi lỗi mới chỉ báo một lần.
- Khi bong bóng đang hiện: **A** mở báo cáo, **X** nhờ AI giải thích ngắn (chim nói câu trả lời ngay trong bong bóng, cần `guard.conf` và Wi-Fi), **B** đóng. Nhiều lỗi liên tiếp thì xếp hàng (tối đa 3).
- **Cài đặt → Giao diện → Chim báo lỗi** (bật/tắt) và **Thử chim báo lỗi** (xem thử bằng một lỗi mẫu). Tắt thì lỗi chỉ hiện thông báo chữ như v1.8.0.
- Kiểm thử mới: `g++ -std=c++17 -Isrc tests/bird_alert_test.cpp -o /tmp/bird_alert && /tmp/bird_alert` (29 kiểm tra), `tests/guard_test.sh` thêm kiểm tra `alert.tsv`. Đã dựng native bằng SDL2 (bộ vẽ phần mềm) và chụp ảnh các khung hình chim bay + bong bóng để xem. Chưa thử trên máy TrimUI thật.

## Mới ở v1.7.1 (Fix FW: nhận diện firmware và tự sửa One All cho khớp)

One All chạy trên nhiều firmware TrimUI Brick: **Stock OS, CrossMix-OS, Stock OS Mix (StockMix), MixOS, NextUI/MinUI, SpruceOS**. Mỗi firmware đặt app, thư viện và cách mở app khác nhau, nên có bản cài xong mở không lên.

- **Công cụ → "Nhận diện firmware đang chạy"**: hiện tên, phiên bản, kiểu app (`config.json` hay `.pak`), thư mục app, bằng chứng đã thấy.
- **Công cụ → "Kiểm tra One All có khớp firmware này không"**: quyền chạy, ký tự CR (sửa file bằng Windows), `config.json`/`.pak`, libSDL2, glibc, thiết bị nhập/hiển thị. Chỉ đọc.
- **Công cụ → "Fix FW"** (có hộp xác nhận): `chmod +x`, xóa CR trong script, tạo lại `config.json`, tạo `Tools/<máy>/OneAll.pak` cho NextUI/MinUI, tìm thư viện SDL của firmware và ghi hồ sơ `.fw/env.sh`.
- **Công cụ → "Báo cáo FW đầy đủ"**: ghi `oneall_fw_report.txt` ở gốc thẻ SD. Firmware không được nhận diện thì gửi file này để thêm.
- **Tự sửa khi mở lỗi**: One All thoát lỗi trong 6 giây đầu thì `launch.sh` tự Fix FW (lần 1), rồi thử vẽ bằng phần mềm `SDL_RENDER_DRIVER=software` (lần 2). Chạy được thì lưu lại cấu hình; vẫn lỗi thì dừng và ghi báo cáo. Không lặp vô hạn.
- **Mở không vào được tab Công cụ?** Chạy app **"One All - Khoi phuc + Fix FW"**: thuần shell, không cần One All chạy; kết quả ở `restore.log` và `/mnt/SDCARD/oneall_restore.log`.
- `launch.sh` không còn cố định `/mnt/SDCARD/Apps`: thẻ SD và thư mục app suy ra từ vị trí One All (`Apps/` Stock, `App/` SpruceOS, `Tools/<máy>/OneAll.pak` NextUI).
- **Nhận diện firmware**: dấu của NextUI và SpruceOS đã đối chiếu tài liệu công khai; Stock OS Mix chưa có dấu xác minh (chạy theo kiểu Stock). Firmware nào nhận sai thì gửi `oneall_fw_report.txt`.

## Mới ở v1.5.2 (Giải trí: xem YouTube ngay trên máy)

- Giải trí → Phim Free → tab **YouTube**: gõ tìm rồi bấm **A** trên poster là **phát luôn** bằng mpv. L1/R1 chuyển video trước/sau trong kết quả, Trái/Phải tua 10s, A tạm dừng, B thoát.
- **Không cần khóa API** để tìm: có `youtube_key.txt` thì dùng API chính thức trước, hết hạn mức / khóa sai thì tự chuyển sang tìm không khóa.
- Lấy link phát bằng Python thuần (Innertube, client Android), ưu tiên 360p có cả hình lẫn tiếng. Không đóng gói yt-dlp (35 MB) nên OTA vẫn dưới 40 MB; nếu Innertube hỏng thì tự dùng yt-dlp của app YouTube đã cài trên máy.
- Video giới hạn tuổi, riêng tư, bị chặn khu vực, đã xóa: báo đúng lý do, không treo.

## Mới ở v1.5.1 (sửa YouTube: kết nối HTTPS có xác minh, đọc khóa Windows)

- Tìm YouTube dùng HTTPS có kiểm tra chứng chỉ, nạp `assets/cacert.pem` đi kèm. Trước đó máy thiếu chứng chỉ gốc nên báo nhầm là mất mạng.
- Đọc được file khóa `youtube_key.txt` có BOM, UTF-16 và xuống dòng kiểu Windows.
- Thông báo lỗi rút gọn để không bị cắt trên màn hình; log ghi chi tiết lỗi kỹ thuật (không có khóa).

## Mới ở v1.5.0 (Giải trí: YouTube dạng poster, tìm bằng API chính thức)

- Tab **YouTube** trong Giải trí: tìm video bằng YouTube Data API v3, hiện poster như Phim Free. Chọn một video để xem thông tin và link `youtu.be` mở trên điện thoại. **Máy không phát video YouTube.**
- Khóa API đặt tại `/mnt/SDCARD/GiaiTri/youtube_key.txt` (một dòng). Không đưa khóa vào mã nguồn.

## Mới ở v1.4.8 (Giải trí: chọn ngôn ngữ Tiếng Việt / English)

- **Tìm phim Internet Archive chuẩn hơn**: tìm trong tiêu đề, chủ đề và mô tả; từ khóa tiếng Việt (hoạt hình, kinh dị, tình cảm...) được dịch sang từ khóa của kho; không có kết quả chính xác thì tự tìm gần đúng. **Lịch sử tìm kiếm** (20 cầu gần nhất, chọn để tìm lại hoặc xóa).
- **Cài đặt → Ngôn ngữ** trong Giải trí: Tiếng Việt hoặc English. Có thể đổi ngay trên bàn phím ảo bằng phím cuối (hoặc SELECT). Toàn bộ menu, gợi ý phím và thông báo đều đổi theo.

## Mới ở v1.4.7 (Giải trí: giao diện poster, Kênh phim, nhiều nguồn miễn phí)

- **Phim Free** (gộp Phim lẻ + Phim bộ) ở màn hình Giải trí là lưới poster 4×2 kiểu PHIM FREE (tab Yêu thích, Mới cập nhật, Phim lẻ, Phim bộ, Hoạt hình, Tìm kiếm; X thích, L1/R1 đổi nguồn, L2/R2 sang trang).
- Các mục phim cũ chuyển vào **Kênh TV → Kênh phim**. Thêm nhiều nguồn miễn phí (Internet Archive, Prelinger, Blender, Free-TV). Chi tiết: `CHANGELOG.md`.

## Từ v1.4.6 (Giải trí tách riêng, tìm kiếm, cache)

- **Tìm phim** và **Tìm kênh** bằng bàn phím ảo trên tay cầm (không phân biệt dấu); xem `CHANGELOG.md`.

## Từ v1.4.3 (mục Giải trí: kênh TV và phim)

- Tab Thư giãn có thêm **Giải trí**: xem kênh TV công khai và phim miễn phí, hoặc danh sách M3U của bạn (xem `CHANGELOG.md`).

## Từ v1.4.2 (tab Thư giãn có TikTok)

- **Tab Thư giãn** nằm cạnh tab Công cụ; mở lên là thấy thẻ **TikTok**, bấm A để chạy (đầy đủ chức năng TikTok Lite). Không còn nhóm Thư giãn cũ, TikTok không còn nằm trong tab Ứng dụng.
- Cập nhật OTA giữ nguyên dữ liệu TikTok (đã thích, lịch sử, cài đặt).

## Từ v1.4.1 (TikTokLite)

- Tìm kiếm khi tikwm.com chặn (403): thử **nguồn dự phòng**, báo lý do bằng tiếng Việt, rồi dùng video đã lưu; nút **Tải lại bằng cách khác** (Menu Y).
- **Tiết kiệm pin** tự bật khi pin ≤ 30%, **gợi ý tìm kiếm** từ video đã thích, lưu 40/100/200 video để xem lại, tự nhờ One All bật WiFi khi mở.
- Kèm pygame (giao diện nhanh hơn); không có thì dùng Pillow. Chi tiết: `CHANGELOG.md`.
- Phát hành: đẩy tag `v2.0.7` lên GitHub, workflow tự build + tạo Release (xem `.github/workflows/build.yml`).

## Yêu thích và ngôn ngữ (v1.4.0)

- **Ghim yêu thích nhanh**: chọn app ở tab Ứng dụng rồi nhấn **R3** hoặc phím **F**. App ghim có ★ và nằm trên đầu.
- **Ngôn ngữ**: Cài đặt → Giao diện → Ngôn ngữ (Tiếng Việt / English).

## Icon và ảnh nền (v1.3.0)

- **Kiểu icon app**: Cài đặt → Giao diện → *Kiểu icon ứng dụng* (Gốc · iOS · 3D · Kính · Tròn).
- **Icon riêng**: thả file PNG vào `icons/`. Đặt tên `icons/<tên thư mục app>.png` để ghi đè icon của một app; `icons/nhom-game.png` (hoặc `nhom-tool`, `nhom-fix`, `nhom-other`) làm icon cho cả nhóm. Chi tiết trong `icons/README.txt`.
- **Icon mẫu**: `icons/default/` có 8 icon chủ đề và 4 bản icon launcher One All theo từng kiểu (`launcher_*.png`). Sinh lại bằng `python3 tools/make_default_icons.py`.
- **Ảnh nền**: Cài đặt → Giao diện → *Ảnh nền giao diện*. Chọn ảnh JPG/PNG trong `Pictures`, `Imgs` hoặc `Screenshots` của thẻ SD. *Độ che nền ảnh* chỉnh độ rõ của ảnh; *Gỡ ảnh nền* để bỏ.
- Giới hạn: JPG chỉ hỗ trợ dạng baseline (không progressive); PNG nền tối đa 2048 px; file tối đa 16 MB.

Kiểm thử: `python3 tests/image_test.py` (cần Pillow, numpy), `sh tests/icons_ota_test.sh`.

## Thông báo cập nhật + chấm đỏ + pin (v1.2.9)

- **Bản One All mới:** tự kiểm tra khi mở và mỗi 30 phút (cần Wi-Fi, cần `OTA_URL` trong `ota.conf`). Có bản mới thì hiện **chấm đỏ** ở tiêu đề, tab Cài đặt, mục Hệ thống và dòng *Cập nhật One All (OTA)*; icon One All ngoài launcher gốc cũng có chấm đỏ. Chỉ thông báo, không tự cài (muốn tự cài: `OTA_AUTO_INSTALL=1`).
- **App khác trong One All:** có chấm đỏ trên icon app khi có bản mới, nếu app đó khai báo nguồn cập nhật: tạo `update.conf` trong thư mục app (`UPDATE_URL=https://.../latest.txt`) hoặc khai báo tập trung trong `apps_update.conf` (xem `apps_update.conf.example`). App không khai báo thì One All không có cách biết có bản mới.
- **Pin:** biểu tượng pin + % nằm cạnh thanh Wi-Fi ở đầu màn hình (vàng ≤ 30%, đỏ ≤ 15%, tia sét khi sạc).
- Kiểm tra ngay: Cài đặt → Hệ thống → *Kiểm tra bản mới của One All và các app*. Kiểm thử: `sh tests/notify_test.sh`.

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
2. **Qua mạng (tùy chọn).** Đổi `ota.conf.example` thành `ota.conf`, điền `OTA_URL` (bắt buộc `https://`) trỏ tới file văn bản 3 dòng `version=`, `url=`, `sha256=`. Có URL thì One All kiểm tra ngầm khi mở (`OTA_AUTO=0` để tắt). Cần máy có `curl` hoặc `wget` hỗ trợ HTTPS. Thiếu sha256 hoặc sai sha256 thì từ chối.
3. **Bằng tay:** Cài đặt → "Kiểm tra cập nhật One All (OTA)".

An toàn: chỉ nhận gói có `oneall` ELF AArch64 + `launch.sh` + `VERSION` mới hơn; chạy thử `oneall --version` trước khi cài; sao lưu bản cũ vào `.ota/backup`; không đụng `swap.cfg`, `joymap.conf`, `ota.conf`, log; nếu bản mới thoát lỗi ngay lần mở đầu thì `launch.sh` tự hoàn tác và mở lại bản cũ (phiên bản lỗi bị ghi nhớ để không cài lại). Log ở `ota.log`. Hoàn tác tay: `sh scripts/ota.sh rollback`.
Lưu ý bảo mật: gói đặt trên thẻ SD được tin cậy như người dùng tự chép; chưa có chữ ký số. Bản tải qua mạng chỉ được xác thực bằng HTTPS + sha256 từ cùng máy chủ.


## Quản lý app: yêu thích, bảo vệ, nhóm, đổi tên, tìm kiếm (mới ở v1.2)

Tab **Ứng dụng** → **X** mở menu tùy chọn cho app đang chọn:
- **★ Yêu thích**: ghim lên đầu danh sách.
- **Bảo vệ khỏi ẩn hàng loạt**: "Ẩn tất cả" và "Chọn nhiều" sẽ bỏ qua app này (ví dụ RetroArch). Vẫn có thể ẩn riêng lẻ bằng cách tắt bảo vệ trước. App `ONE_ALL_RESTORE` luôn được bảo vệ.
- **Nhóm**: Game / Công cụ / Fix / Khác. **Lọc nhóm** và **Tìm app** (bàn phím ảo, điều khiển bằng D-pad) ngay trong menu.
- **Đổi tên hiển thị** (bàn phím ảo; để trống = tên gốc), **Chuyển lên/xuống**, **Ẩn/Hiện**, đổi dạng **Lưới/Danh sách**.
Dữ liệu lưu ở `meta.tsv` (chỉ là file văn bản).

## Icon từng app (mới ở v1.2.3)

Tab **Ứng dụng** (cả dạng Lưới lẫn Danh sách) hiện icon của từng app:
- Đọc trường `"icon"` trong `config.json` của app (đường dẫn tương đối so với thư mục app; đường dẫn tuyệt đối cũng được). Nếu app không khai báo `icon`, thử `icon.png` trong thư mục app.
- Trường `"iconsel"` (nếu có) là icon dùng khi app đang được chọn; thiếu hoặc lỗi thì dùng `icon`.
- Chỉ đọc **PNG** (mọi kiểu màu, 1–16 bit, có alpha, xen kẽ Adam7). Bộ giải PNG nằm trong `src/pngdec.cpp`, không cần thư viện ngoài.
- Giới hạn an toàn: file ≤ 3 MB, ảnh ≤ 1536×1536 px. Vượt giới hạn hoặc file hỏng → hiện khung trống kèm chữ cái đầu của tên app (không làm treo/ngắt One All).
- Ảnh được thu nhỏ đúng cỡ ô rồi cache; mỗi khung hình chỉ nạp tối đa 2 icon nên mở trang không bị khựng. Icon lỗi được thử lại sau 30 giây (ví dụ khi bạn vừa chép icon vào).
- Đặt `ONEALL_DEBUG=1` để log lý do không nạp được icon vào `oneall.log`.

## Tab "Công cụ" (mới ở v1.2)

Tất cả việc thay đổi file đều có hộp xác nhận và hiện kết quả ngay trong khung báo cáo.
- **Sửa Loading**: xóa file `*cache*.db` đúng 0 byte trong Best/Emus/Roms (giống Fix_Loading).
- **Sửa D-pad RetroArch**: đặt nút D-pad 11–14 và `analog_dpad_mode` như Fix_Dpad, nhưng **sao lưu từng file** vào `OneAll_Backup/dpad_fix/current` trước khi sửa; có mục **Hoàn tác sửa D-pad**.
- **Chẩn đoán RetroArch (chỉ đọc)** và **Khôi phục RetroArch từ backup_orig**: One All **không** áp bản vá A523 của Fix_RetroArch (dành cho Smart Pro S, không phải Brick/A133). Khi có `ra64.bin.backup_orig` thì có thể khôi phục, bản hiện tại được giữ lại.
- **Sao lưu / Khôi phục cấu hình**: app đang ẩn, `meta.tsv`, `swap.cfg`, `joymap.conf`, `ota.conf`, dữ liệu trình duyệt → `/mnt/SDCARD/OneAll_Backup/config_<ngày giờ>/` (giữ 5 bản). Chép thư mục này sang thẻ SD khác để chuyển cấu hình.
- **Tự bật RAM ảo khi mở máy**: tạo `System/starts/02_oneall_swap.sh`. Chỉ dùng được nếu firmware có thư mục `System/starts` và thật sự chạy nó khi khởi động (Fix_Loading cũng dựa vào cơ chế này). Chưa kiểm chứng trên máy thật.
- **Kiểm tra engine/ABI trình duyệt** (chỉ đọc), **Xem log** One All / OTA / RAM ảo / gỡ lỗi / trình duyệt.

## Wi-Fi: trạng thái đúng và nút bật/tắt (mới ở v1.2.2)

Thẻ "Nhiệt độ · Pin · Wi-Fi" ở Dashboard đọc trạng thái thật từ kernel và chỉ hiện một trong các trạng thái sau:

| Hiển thị | Ý nghĩa |
| --- | --- |
| `Wi-Fi: TẮT` | Giao diện wlan đang down, hoặc rfkill chặn **và** không có kết nối thật (có sóng + có IP). Nếu rfkill báo chặn mà máy đang kết nối thật (rfkill báo sai/cũ), One All tin kết nối thật và hiện BẬT |
| `Wi-Fi: TẮT (khóa phần cứng)` | Công tắc phần cứng chặn radio; không bật được bằng phần mềm |
| `Wi-Fi: BẬT · chưa kết nối` | Radio bật nhưng chưa vào mạng nào |
| `Wi-Fi: BẬT · có sóng, chưa có IP` | Đã vào mạng nhưng chưa nhận địa chỉ IP |
| `Wi-Fi: BẬT · 192.168.x.x · -55 dBm` | Đã kết nối (IP và mức sóng) |
| `Wi-Fi: không thấy wlan (tắt/không có)` | Không có giao diện không dây nào trong hệ thống |
| `Wi-Fi: không đọc được trạng thái` | Có giao diện nhưng firmware không cho đọc; One All không đoán |

**Thanh sóng Wi-Fi (v1.2.4):** ở góc phải thanh tiêu đề, cạnh đồng hồ, hiện ở mọi tab. **Sáng** khi Wi-Fi bật, **tối** khi tắt. Xanh = đã kết nối (số vạch sáng theo mức sóng); vàng = bật nhưng chưa kết nối/chưa có IP; nhấp nháy = đang bật/tắt; 4 vạch tối = tắt hoặc không có wlan; vạch mờ kèm "?" = không đọc được.

**Nếu thanh sóng/Wi-Fi vẫn báo sai so với thực tế:** mở One All một lần rồi lấy `oneall_debug.log` ở gốc thẻ SD (hoặc chạy `./oneall --wifi-status`). Các dòng `raw_flags`, `raw_operstate`, `raw_carrier`, `rfkill_conflict`, `hard`, `soft` cho biết kernel đang báo gì.

**Nút bật/tắt:** bấm **Y** ở tab Dashboard, hoặc vào **Cài đặt > Hệ thống > Wi-Fi** rồi bấm A. Việc chạy ở nền (UI không bị treo); khi xong, One All đọc lại trạng thái thật rồi mới báo kết quả. Nếu lệnh không có tác dụng, nó báo **Lỗi** chứ không báo thành công giả. Nhật ký ở `wifi.log`, kết quả cuối ở `wifi.result`.

Cách làm mặc định: bật = gỡ rfkill (nếu có) + `ip link set wlan0 up` + `wpa_supplicant` (nếu chưa chạy và tìm thấy file mạng đã lưu) + `udhcpc` nếu cần; tắt = dừng `wpa_supplicant`/`udhcpc`, xóa IP, `ip link set wlan0 down`. Nếu firmware của bạn dùng cách khác, đổi `wifi.conf.example` thành `wifi.conf` và đặt `WIFI_ON_CMD` / `WIFI_OFF_CMD`; trạng thái vẫn được đọc lại từ kernel để xác nhận. Kiểm tra bằng dòng lệnh: `./oneall --wifi-status`, `sh scripts/wifi.sh status|on|off|toggle`.

Lưu ý: tính năng bật/tắt **chưa thử trên TrimUI Brick thật** (đã thử bằng cây sysfs giả, `tests/wifi_test.sh`). Việc One All tắt Wi-Fi có thể làm mất kết nối SSH/FTP đang dùng.

## Dashboard: pin và Wi-Fi (mới ở v1.2)

Thẻ "Nhiệt độ · Pin · Wi-Fi" đọc `/sys/class/power_supply` và `/sys/class/net`, `/proc/net/wireless`. Nếu firmware không cung cấp thì hiện "firmware không báo".

## Chữ ký số cho OTA (bắt buộc từ v1.2.1)

Từ v1.2.1, gói bản này **đã kèm khóa công khai** (`scripts/update_pubkey.hex`), nên One All **chỉ cài gói có chữ ký Ed25519 hợp lệ**. Gói cập nhật phải có file `oneall_update.zip.sig` đi kèm (hoặc `sig=` trong manifest qua mạng). Khóa bí mật (`oneall_signing.key`) do người phát hành giữ; mất khóa = không phát hành OTA được nữa.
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
         system_monitor.hpp,system_monitor.cpp,pngdec.hpp,pngdec.cpp}
```

## Build ARM64

### Thiết bị mục tiêu đã được xác nhận

Theo thông tin thiết bị người dùng cung cấp: **TrimUI Brick**, SoC **A133Plus**, `aarch64`, RAM **1 GB**, firmware TrimUI **1.1.1**, `CFW_GLIBC=233`; màn hình **1024×768**, tỷ lệ **4:3**, không có analog stick. Kích thước UI hiện tại khớp độ phân giải này. Manifest xác nhận kiến trúc CPU nhưng **không** xác nhận ABI SDL/runtime cụ thể hay cách ánh xạ nút tay cầm.

Cần toolchain và sysroot **cùng ABI với firmware TrimUI**; không thể lấy các thư viện SDL của máy x86 làm thư viện chạy ARM. Đặc biệt, cần kiểm tra phiên bản glibc thực tế và có SDL2 (development headers, pkg-config metadata và runtime libraries) tương thích trong sysroot trước khi build/phát hành. Font được render bằng stb_truetype nên **không cần** SDL2_ttf/SDL2_image.

```sh
make CROSS_COMPILE=aarch64-linux-gnu- SYSROOT=/path/to/trimui-sysroot
```

Nếu SDL2/SDL2_ttf/SDL2_image ở vị trí khác, cấu hình `PKG_CONFIG_LIBDIR`/`PKG_CONFIG_SYSROOT_DIR` hoặc override `PKG_CONFIG`, `CXX`, `SDL_CFLAGS`, `SDL_LIBS`. Cài đầy đủ thư viện runtime phù hợp trong thư mục `lib/` chỉ khi giấy phép và ABI cho phép. Chép thư mục ứng dụng vào `/mnt/SDCARD/Apps/ONE_ALL/`, đảm bảo `launch.sh` executable. Cấu trúc `config.json` của Stock OS cần kiểm tra trên firmware cụ thể.

## Điều khiển

D-pad di chuyển; **Y ở Dashboard bật/tắt Wi-Fi**; A chọn/mở; B quay lại/thoát; Select ẩn/hiện app đang chọn ở tab Ứng dụng; X mở menu tùy chọn app (tab Ứng dụng); Y chọn nhiều (tab Ứng dụng) hoặc zoom vào (Cài đặt); L1/R1 chuyển 5 tab (Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ); Start mở Cài đặt. Có thể chọn mục “Thu nhỏ giao diện” trong Cài đặt để giảm zoom; phím `-` hoặc nút nhấn cần điều khiển trái cũng giảm zoom khi được SDL nhận diện. SDL phải nhận được tay cầm và quyền truy cập màn hình. Dashboard đọc `MemAvailable`, cảm biến thermal sysfs (không đảm bảo mọi firmware gắn cảm biến đó với CPU), dung lượng filesystem, trạng thái zram/swap (nếu kernel cung cấp).

Trong tab **Cài đặt**, “Ẩn tất cả” chỉ đổi tên `config.json` thành `config.json.oneall_hidden`; “Khôi phục tất cả” trả file về chỗ cũ nếu chưa có xung đột. Không xóa thư mục, ROM, save hoặc dữ liệu. Cần sao lưu thẻ SD trước khi thao tác hàng loạt.

Tab **Chẩn đoán** chỉ kiểm tra tĩnh. Chức năng “Sửa an toàn” chỉ áp dụng cho launcher `.sh` trong thư mục app: tạo `.oneall.bak`, chuẩn hóa CRLF và thêm quyền execute. Không có bảo đảm sửa được app lỗi runtime, thiếu BIOS/core, binary sai kiến trúc hay thư viện không tương thích.

## Giới hạn và điểm cần kiểm chứng

- Đây là mã nguồn prototype; đã có thể build/test host nếu SDL2 development libraries được cài, nhưng **chưa chạy trên TrimUI Brick thật**. Binary `oneall` kèm theo được build bằng Zig (target aarch64, glibc 2.27) và đã đối chiếu symbol với bản gốc; chỉ chạy thử trực tiếp trên host và giả lập ARM64 (chế độ dòng lệnh).
- Tên cảm biến nhiệt độ, node ZRAM, vị trí mount thẻ, tên nút SDL, quyền truy cập `SDL`, đường dẫn launcher và schema app drawer vẫn cần xác minh trên firmware thực tế.
- One All không vẽ overlay đè game khác; UI là SDL fullscreen khi app được mở.
- Icon của chính One All là `icon.png` mặc định; có thể thay bằng logo riêng. Icon từng app đã có từ v1.2.3 (xem mục trên), **chưa thử trên máy thật**.
- OTA (v1.2) đã thử bằng gói giả và máy chủ cục bộ trong môi trường phát triển; chưa thử trên thiết bị thật. Chữ ký Ed25519 đã thử khớp giữa công cụ Python và bộ kiểm tra trong binary.

Xem [RAM_ZRAM.md](RAM_ZRAM.md) để biết giới hạn thực tế và quy trình kiểm tra an toàn.


## Cài đặt chung (giao diện) - bản mã nguồn mới
Tab **Cài đặt** nay là tùy chỉnh chung cho TOÀN BỘ app, lưu tự động vào `settings.conf` cạnh `launch.sh`:
- **Giao diện**: chế độ nền (Tối / Siêu tối / Sáng), 7 màu nhấn, độ bo góc, bật/tắt thanh hướng dẫn phím, dạng xem + cỡ hiển thị ứng dụng, đặt lại mặc định.
- **Hệ thống**: RAM ảo (tắt/256-2048 MB), kiểm tra OTA.
- **Bảo trì**: khôi phục mặc định, ẩn tất cả.
- Điều khiển: Lên/Xuống chọn danh mục -> A hoặc Phải để vào -> Trái/Phải đổi giá trị -> B quay lại. START mở nhanh Cài đặt.
- Mã nguồn: `src/theme.hpp` (bảng màu), `src/ui_settings.cpp` (giao diện Cài đặt). Cần biên dịch lại: `make CROSS_COMPILE=aarch64-linux-gnu-` (Makefile đã thêm ui_settings.cpp).
- File `oneall` kèm trong zip vẫn là bản cũ cho tới khi bạn biên dịch lại.

## Biên dịch lại (bắt buộc để có Cài đặt/Theme mới)
Máy Windows/Linux có Docker, mở terminal ở thư mục chứa `OneAll/`:
`docker run --rm -v "$PWD":/work -w /work/OneAll ubuntu:20.04 bash build_arm64.sh`
Xong sẽ có `OneAll/oneall` mới; chép đè lên `Apps/ONE_ALL/oneall` trên thẻ SD. Hoặc đẩy thư mục lên GitHub và chạy workflow `build-oneall-arm64` (file `.github/workflows/build.yml`).


## Tích hợp với app đồng hành (tùy chọn)

Tab **Công cụ** và phần sao lưu có thể đọc dữ liệu của hai app không đi kèm One All: `ONE_ALL_WEB` (trình duyệt: bookmark, lịch sử, cấu hình) và `WPE` (log trình duyệt). Nếu không cài các app này, mục tương ứng chỉ báo "chưa cài" và phần còn lại vẫn dùng bình thường.

## Biên dịch bằng Zig (đã kiểm chứng ở mức link/ABI)

`build_zig.sh` biên dịch bằng Zig (target `aarch64-linux-gnu.2.27`). Script tạo một stub `libSDL2-2.0.so.0` từ danh sách ký hiệu SDL cần thiết (`build/sdl_symbols.txt`) chỉ để link; khi chạy trên máy thật vẫn dùng libSDL2 của firmware. Kết quả: chỉ phụ thuộc libSDL2, libc, libm, libpthread, libdl; glibc tối đa 2.27; không phụ thuộc libstdc++. Chưa chạy được trên thiết bị thật.

Lệnh: `sh build_zig.sh` (cần `pip install ziglang` và gói `libsdl2-dev` để lấy header).

## Kiểm thử tự động

- `sh tests/ota_test.sh`: kiểm tra các trường hợp từ chối OTA (sai sha256, gói không mới hơn, phiên bản sai định dạng, thiếu chữ ký khi đã có khóa, chữ ký sai).
- `python3 tests/sign_test.py`: vòng ký/xác minh Ed25519 (cần `oneall` đã build).
- `python3 tests/png_test.py`: bộ giải PNG với 448 ca (mọi kiểu màu × độ sâu bit × xen kẽ × bộ lọc dòng, tRNS, file cắt cụt, lật bit ngẫu nhiên; chạy có ASan/UBSan, cần `g++`).
- `sh tests/wifi_test.sh`: đọc trạng thái Wi-Fi trên cây sysfs giả và bật/tắt bằng `scripts/wifi.sh` (cần `g++`).

## Vòng sáng quanh khung (v1.2.8)
**Cài đặt → Vòng sáng.** Vòng sáng đi đúng theo viền bo góc (đổi theo *Giao diện → Bo góc*). Tùy chọn: 12 kiểu (ánh sáng chạy, lửa, băng, nước, cầu vồng, tia điện, neon thở, sao chổi, đèn LED chạy, cực quang, viền tĩnh), màu, tốc độ (5 mức), độ sáng (Mờ/Vừa/Rực/Rực rỡ), độ dày, tỏa sáng, hướng chạy, và bật/tắt riêng cho khung chính, tab, hộp thoại. Tùy chọn không áp dụng cho kiểu đang chọn sẽ hiện "Không áp dụng". Lưu trong `settings.conf`.

## Chim AThu và Tổng quản (v1.8.0)
- Chim ở giữa thanh trên cùng đổi tâm trạng: vui / buồn (có lỗi) / chán (lâu không bấm) / đang nghĩ. **Lên** ở hàng trên cùng rồi **A** (hoặc **SELECT**) để mở chat với AI.
- Thẻ **Tổng quản** là thẻ đầu tiên trên Dashboard, hiện số lỗi và tên file báo cáo (`.guard/BaoCaoLoi_*.txt`). A mở báo cáo, X hỏi AI giải thích, Y đã xem.
- **Tự sửa lỗi đơn giản (v1.8.8, bật mặc định):** mỗi lần quét, Tổng quản kiểm tra launch script `.sh` của các app trong `Apps/`. Chỉ có hai lỗi được tự sửa: **CRLF cuối dòng** (xuống dòng kiểu Windows, gây mã 127 / "\r: not found") và **thiếu quyền chạy** (mã 126). Trước khi sửa luôn sao lưu `<file>.oneall.bak`; nếu backup đã có thì **không ghi đè** mà chỉ cảnh báo. Không sửa file ngoài thư mục app, file lớn hơn 2 MiB hay liên kết tượng trưng. Kết quả ghi trong báo cáo ở mục **[ĐÃ TỰ SỬA]**, nhật ký ở `.guard/fixed.log`, và chim hiện thông báo một lần. Các lỗi khác (crash, thiếu file, hết RAM...) vẫn chỉ được báo, không tự động sửa. Tắt tính năng: đặt `GUARD_AUTOFIX=0` trong `guard.conf`.
- **Chim kiểm tra lỗi game (v1.8.8):** khi đang ở One All (không vào game), cứ khoảng **30 giây** chim bay ra, đậu yên khoảng **10 giây** để kiểm tra lỗi của các game. Tổng quản ghi lỗi thật của game vào `.guard/prey.tsv` (crash, Traceback trong log, thiếu file khởi chạy). Có lỗi mới: chim báo tên game và nội dung lỗi, và **game đó có chấm đỏ** trên thẻ (lưới và danh sách). Mỗi lỗi chỉ báo một lần; lỗi biến mất thì chấm đỏ tắt, lỗi quay lại thì báo lại. Không có lỗi: chim lượn xong rồi **bay về tổ**. Chim chỉ đọc log và thư mục app, không sửa log game. **Hạn chế:** chim chỉ hiện trong cửa sổ One All. Việc kiểm tra dựa trên log và file, không đọc pixel màn hình game; chim không bay đè lên màn hình game đang chạy.
- **Chim trên menu máy (v1.9.4):** ở mục Apps của menu máy, chim bay vòng vỗ cánh **đúng 10 giây** rồi đậu trên ô One All **30 giây**; mỗi lần đậu, chim chạy `scripts/guard.sh sweep` để **quét thật mọi thẻ app/game**. Mở One All thì chim bay về tổ và báo "Lúc HH:MM mình đã quét N thẻ game/app: M thẻ có lỗi" (số liệu lấy từ `.guard/sweep.stat`; không có lượt quét thật thì chim không báo gì). Nếu chim không hiện, xem `chimbay/chimbay.log` và `chimbay/screen9.ppm` (tự lưu khi không thấy icon One All quá 20 giây). Tắt chim: tạo file `chimbay/off`; tắt quét: `chimbay/nosweep`.
- Muốn dùng chat/hỏi AI: chép `guard.conf.example` thành `guard.conf`, điền `GUARD_AI_KEY`. **Quyền riêng tư:** khi bạn hỏi, câu hỏi và trích đoạn báo cáo (đã che key/token/mật khẩu), RAM/thẻ nhớ trống, tên app được gửi tới địa chỉ AI trong `guard.conf`. Không hỏi thì không gửi gì.
