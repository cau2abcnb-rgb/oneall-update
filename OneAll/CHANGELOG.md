## v3.1.0
- Chiếu tivi: Full HD, ảnh nét hơn; loa máy im khi đang đọc truyện lên tivi.
- Đọc truyện: tạo sẵn 12 câu, giọng Google tải 3 câu cùng lúc.
- Chiếu tivi: video tách luồng hình/tiếng (YouTube...) đã có tiếng.
- Trợ lý: vá lỗi code đơn giản (xem trước, đồng ý, sao lưu, hoàn tác).
- Thêm kiểu icon "iOS 26".
- Trợ lý: mặt cảm xúc (vui, buồn, đang nghĩ) cạnh tin nhắn.
- Màn hình khóa: thêm kiểu iOS 26 và Android 17 (D-pad lên/xuống để chọn).
- AI đọc to câu trả lời: gõ "bật tiếng" / "tắt tiếng" trong khung chat.
- Màn hình khóa: không đóng dịch vụ firmware khi ngủ; mặc định chỉ tắt màn hình (bật ngủ sâu bằng tệp dongho/suspend); không đọc lại phông mỗi lần vẽ.
- Chiếu tivi DLNA: thêm luồng MPEG (MPEG-2 + AC3) bằng ffmpeg, để tivi Sony có cả hình lẫn tiếng.
- Đọc truyện: hết văng khi mở (main.py gọi warm_up() mà listen.py không có); giọng được nạp sẵn khi vào mục đọc sách.
- Đọc truyện: hết lỗi SIGSEGV khi thoát (hủy renderer, cửa sổ trước SDL_Quit).
- Đọc truyện: giọng đã chọn chưa có file thì dùng giọng offline đang có.
- Tổng quản: không còn báo __pycache__ thiếu launch.sh và "setterm: not found".
- Giải trí: thoát app không còn ghi lỗi tải sẵn.
- Thêm kiểm thử tests/retrobooks_test.py.

## v3.0.14
- Đọc truyện: sửa đúng nguyên nhân đánh vần. Máy không có locale UTF-8 nên chữ có dấu không được coi là chữ cái; nay mang theo locale (vi/locale).
- Bỏ phần tự sửa file giọng và bộ phát âm kèm theo của v3.0.13 (chẩn đoán sai).
- Trình đọc thoát thẳng khi tắt, tránh sập onnxruntime.

## v3.0.13
- Đọc truyện: hết đánh vần (kèm sẵn bộ phát âm tiếng Việt; tự sửa file giọng khai báo sai ngôn ngữ).
- Đọc truyện: đọc đúng số, đơn vị (km, kg, cm...), phần trăm, viết tắt, từ nước ngoài; "Chap" đọc là "Chương".
- Đọc truyện: bỏ dòng quảng cáo trang web.
- Chiếu tivi DLNA: tiếng 44,1 kHz stereo, có thêm tiếng nhạc; loa máy chỉ tắt khi có tiếng gửi lên tivi.

## v3.0.12
- Đọc truyện: có lại giọng Google (Wi-Fi), mất mạng tự dùng giọng offline.

## v3.0.11
- Chiếu tivi DLNA: phát video kèm tiếng đọc truyện; tivi không nhận thì quay về gửi ảnh.
- Đọc truyện: hết đánh vần, bấm đọc nhanh hơn.

## v3.0.10
- Chiếu tivi: luôn có dòng địa chỉ; không bật được thì hiện lỗi ngay trong Cài đặt.

## v3.0.9
- Chiếu tivi: dấu "..." khi đang dò, báo kết quả; dò không bị chết giữa chừng; cổng bận thì đổi cổng.

## v3.0.8
- Chiếu tivi: giảm độ trễ (trình duyệt nhận luồng ảnh liên tục; Cast/DLNA đổi ảnh nhanh hơn).

## v3.0.7
- Chiếu tivi: dò tìm tivi cùng Wi-Fi, bấm để kết nối; bỏ mục chọn Hình/Tiếng.
- Tivi đang phát tiếng truyện/nhạc thì máy tự tắt loa.

## v3.0.6
- Đọc truyện: 7 giọng đọc offline (Ngọc Ngạn, Phương Trang, Thanh Phương, Thiện Tâm, Trấn Thành, Tài An, Việt Thảo), cân đều âm lượng.
- File giọng cài riêng (OneAll/voices), không nằm trong gói OTA.

## v3.0.5
- Đọc truyện: sửa mất chữ cuối dòng khi canh đều.

## v3.0.4
- Đọc truyện: một câu lỗi không còn làm dừng cả truyện; mở truyện chỉ tạo sẵn 2 câu.
- Chiếu tivi: cập nhật giữ nguyên mã địa chỉ và tivi đã chọn.

## v3.0.3
- Tổng quản gom mọi lỗi và log về một file: Apps/OneAll/BaoCaoLoi.txt.

## v3.0.2
- Đọc truyện: giọng offline mới (Piper tiếng Việt) làm mặc định, không cần mạng; sửa nhảy trang khi bấm Nghe, sửa nút đổi giọng trong Cài đặt.
- Giọng đọc: vais1000 (CC BY 4.0, IEEE DataPort).

## v3.0.1
- Chiếu tivi: không tìm thấy tivi Cast thì dò cả dải mạng theo cổng 8009 (hiện là "IP x.x.x.x").

## v3.0.0
- Đọc truyện: thêm giọng Google tiếng Việt (mặc định, cần Wi-Fi; mất mạng tự dùng giọng offline), nền tối và thanh nút theo video.
- Chiếu tivi: thêm tivi DLNA, ảnh JPEG nhanh hơn, ghi lỗi vào cast/cast.log.

## v2.12.12
- Đọc truyện: tô cả đoạn đang đọc ngay trên trang, canh đều chữ, thanh điều khiển ở dưới; nạp giọng ngay khi mở truyện; đọc nối câu liền mạch.
- Chữ chạy: thêm 3 kiểu chữ bay bướm, lượn sóng (Cài đặt).

## v2.12.11
- Tab tách rời, vòng sáng chạy quanh tab.
- Thêm 10 đồng hồ cảnh động (vũ trụ, thác nước, cực quang, mưa, tuyết, biển, hoàng hôn, đom đóm, ma trận, pháo hoa).
- Đọc truyện: ra tiếng sớm hơn, chuẩn bị trước nhiều câu, cắt khoảng lặng.

## v2.12.10
- Khi cập nhật: không tự khóa, không ngủ. Cài xong One All tự thoát để lần mở sau vào bản mới.

## v2.12.9
- Giao diện One All theo kiểu iOS 26: màu hệ thống, bo góc lớn, khối kính, thanh tab dạng viên thuốc; báo cáo hiện dạng danh sách từng ô.

## v2.12.8
- Công cụ: xem dung lượng từng app và thẻ SD; xóa cache One All bằng một nút (có hộp xác nhận).

## v2.12.7
- Cài đặt → Giao diện → Kiểu chữ: DejaVu Thường/Đậm/Hẹp hoặc phông .ttf trong thư mục Fonts trên thẻ SD.
- Chữ trong Cài đặt to hơn; Cỡ chữ áp dụng thêm cho các trang khác (phóng tối đa 112%).

## v2.12.6
- Cài đặt trình bày gọn hơn: mỗi mục một dòng, mô tả nằm ở ô chung bên dưới. Các mục và chức năng giữ nguyên.

## v2.12.5
- Chiếu tivi có tiếng cho nhạc và đọc truyện: trang trình duyệt (bấm OK để bật tiếng), hoặc Google Cast chế độ Tiếng.

## v2.12.4
- Giới hạn gói OTA: 300 MB. Máy đang chạy bản cũ (giới hạn 150 MB) phải cài bản này bằng cách chép vào thẻ SD.
- Đồng bộ số phiên bản; gói phát hành không kèm cấu hình riêng (chiếu tivi, khóa màn hình, giọng đọc).

## v2.12.2
- Chiếu tivi: địa chỉ có dòng riêng, mã 4 số cố định, chạy tách khỏi One All.

## v2.12.1
- Cài đặt → Hệ thống: chiếu màn hình lên tivi (trình duyệt tivi, hoặc Google Cast). Ảnh cập nhật chậm vài giây, không truyền tiếng, không hợp cho video/game. Khi đang chiếu máy không ngủ sâu.

## v2.12.0
- Cài đặt có mục mới "Khóa & Thời tiết": khu vực, hiện/ẩn, cập nhật thời tiết; ảnh nền khóa; tự khóa; chữ chạy.
- Chọn ảnh nền khóa bằng cách mở từng thư mục trên thẻ SD.

## v2.11.0
- Giọng đọc Supertonic 3 (Nữ 1, Nữ 2, Nam 1, Nam 2), thay giọng cũ. Giấy phép mô hình: xem Relax/RetroBooks/tts/model/LICENSE và README.md.
- Tự khóa sau 10 giây không bấm (mọi app), ngủ sau 15 giây và đóng app đang mở; chỉnh/tắt ở Cài đặt → Hệ thống.
- Nhạc và nghe truyện chạy tiếp khi khóa; màn hình khóa có nút L1 trước, A dừng/phát, R1 sau, X tắt.

## v2.10.0
- Thư giãn → đọc sách: A (nút phải) để nghe truyện offline (giọng Nữ / Nam, tốc độ, nghỉ câu, âm lượng, hẹn giờ). Ẩn/hiện HUD bằng nút A trước đây được thay bằng Nghe.
- Cài đặt → Hệ thống: hình nền màn hình khóa từ thẻ nhớ; chữ chạy trên màn hình chờ/khóa; giọng và tốc độ đọc.
- Giọng đọc: Piper vi_VN vais1000 (int8), dữ liệu VAIS-1000, CC BY 4.0; chạy bằng sherpa-onnx (Apache 2.0), dữ liệu phát âm espeak-ng (GPL-3.0). Giọng Nam là giọng này hạ cao độ.

# Changelog

## v2.9.6
- Thêm 5 hình nền có sẵn cho màn hình khóa/chờ (assets/wallpapers), đổi bằng ◄ ►; ảnh riêng để trong <thẻ SD>/Pictures.
- Ảnh nền sáng hơn (60%).
- Sửa lỗi 2.9.5: khi khóa, màn hình khóa có thể hiện trễ 1 giây và trạng thái giữ START không được đặt lại.

## v2.9.5
- Menu máy (không cần mở One All): 10 giây không bấm là khóa, hiện đồng hồ và đầy đủ thời tiết; giữ START 3 giây để mở.
- Màn hình khóa có dòng hướng dẫn mở khóa; D-pad vẫn đổi được kiểu đồng hồ và hình nền (chưa thử trên máy thật).

## v2.9.4
- Khóa màn hình ở mọi nơi (menu máy, Apps, trong game): bấm nhanh nút nguồn, giữ START 3 giây để mở. Game/app đang giữ màn hình được tạm dừng.
- Màn hình chờ/khóa không bấm 15 giây thì tắt màn hình và cho máy ngủ (đang chạy nhạc nền: chỉ tắt màn hình). Đồng hồ chờ trong One All cũng vậy.
- Thời tiết đầy đủ: địa điểm, mô tả, độ ẩm, gió, 3 ngày có nhãn và % mưa, giờ mặt trời mọc/lặn; tải lại sau khi máy thức dậy.
- Cập nhật xong, chương trình khóa bản cũ tự được thay (chưa thử trên máy thật).

## v2.9.3
- Màn hình chờ/khóa: thời tiết hiện bằng icon động (nắng, trăng sao, mây, sương mù, mưa phùn, mưa, mưa rào, tuyết, dông) và số nhiệt độ; bỏ tên nơi, chữ mô tả và % mưa.
- Icon lớn là thời tiết lúc này (đêm thì trăng thay mặt trời, theo giờ mọc/lặn); 3 icon nhỏ là hôm nay, mai, mốt.
- Icon chuyển động khoảng 10-12 khung/giây, chỉ vẽ lại phần icon (chưa thử trên máy thật).

## v2.9.2
- Màn hình chờ đồng hồ sau 10 giây, 4 kiểu, hình nền từ Pictures, thứ/ngày tiếng Việt.
- Menu máy: nút nguồn khóa, giữ START 3 giây mở khóa (chưa thử trên máy thật).
- Dự báo thời tiết, chọn khu vực trong Cài đặt > Hệ thống.

## v2.8.7
- Thư giãn: thêm "Đọc sách" (RetroBooks, MIT) đọc EPUB/MOBI/AZW3/FB2/TXT trong /mnt/SDCARD/Books; tiến độ đọc lưu ở Relax/RetroBooks/data/.
- OTA: không có ota.conf thì dùng link mặc định (scripts/ota_default.url, GitHub Actions tạo).
- Gỡ "Đọc truyện". "Đọc sách" dùng icon và giao diện kiểu iOS 26 của Đọc truyện (nền chuyển màu, thẻ kính, 4 bộ màu).
- OTA: chỉ bỏ kiểm tra chứng chỉ HTTPS khi có khóa ký hoặc đặt OTA_INSECURE=1.

## v2.8.6
- Wi-Fi: sửa vạch sóng hiện yếu dù sóng đầy (driver báo tín hiệu theo phần trăm).
- Wi-Fi: tắt chế độ tiết kiệm pin của chip khi mở app (giữ mặc định: WIFI_POWERSAVE=keep trong wifi.conf).
- Giải trí: dò kênh TV dừng khi đang xem, bớt luồng; tải ngầm nhường khi đang xem hoặc đang bấm phím; ưu tiên IPv4; đệm thêm trước khi phát tiếp.
- Đọc truyện: Trái/Phải đổi giá trị trong Cài đặt; khôi phục mặc định phải bấm hai lần; thanh gợi ý có nút lật trang; sửa chữ lấn lề.
- Phát video: giữ kết nối tới máy chủ, không bắt tay lại cho từng đoạn (bớt khựng khi mạng trễ cao).
- Cấu hình và vị trí đọc được lưu kèm bản dự phòng, không mất khi tắt máy đột ngột.

## v2.8.5
- Đọc truyện: kết quả tìm và màn mục lục ghi FULL khi truyện đủ chương, ghi "THIẾU n chương" khi phát hiện thiếu; không xác định được thì không ghi gì.
- Truyện dài hơn 500 chương trên Wikisource được lấy đủ danh sách chương.
- Sửa lỗi tải truyện dài bị Wikisource từ chối: tự giữ nhịp yêu cầu, chờ rồi gửi lại, hiện tiến độ tải.

## v2.8.4
- Đọc truyện: đủ thể loại, lưới ảnh bìa, cài đặt giao diện, font chữ, lề, số cột.

## v2.8.3
- "Đọc truyện" tách thành app riêng trong Thư giãn: chọn theo thể loại (Wikisource), tìm, tải về đọc offline.

## v2.8.2
- Giải trí có mục "Đọc truyện": offline (.txt, .epub trong thư mục Truyen), online (Wikisource tiếng Việt, tải về đọc offline); chỉnh cỡ chữ, màu nền, giãn dòng; đọc tiếp chỗ đang dở.

## v2.8.1
- Phim thuyết minh: lần tải đầu mỗi kênh 1 trang cho nhanh; cuộn gần cuối danh sách thì tải thêm tới khi hết kết quả (mất mạng: bấm Y tải tiếp).
- Thêm tab "Tất cả" (mở mặc định): duyệt toàn bộ video thuyết minh / lồng tiếng / Việt Nam của các kênh chính thức, cuộn tới đâu tải tới đó.
- Cuộn hết thể loại đang chọn thì tải tiếp các thể loại còn lại trong cùng tab.
- Lần tải đầu: kênh trả lời trước hiện trước, kênh chậm không chặn màn hình.
- Vào một bộ phim rồi quay lại vẫn tải tiếp từ trang đang dở.
- Tải ngầm nhường khi mục đang mở còn đang tải; log ghi rõ lỗi tải ngầm.

## v2.8.0
- Phim thuyết minh: lưu danh sách vào thẻ; mở mục/đổi tab/đổi thể loại hiện ngay tên + ảnh, cập nhật ngầm khi bản lưu cũ hơn 6 giờ.
- Mở Giải trí là tải ngầm trước mọi mục (tạm dừng khi đang xem phim).
- Lần tải đầu: kênh nào trả lời trước thì hiện trước, không chờ đủ.
- Dừng ở một phim khoảng 1 giây là lấy sẵn link/danh sách tập, bấm A mở nhanh hơn. Danh sách tập cũng được lưu.
- Mất mạng vẫn xem được danh sách đã lưu (phát phim vẫn cần mạng).
- Thêm tools/make_kh_seed.py (chạy trên máy tính) để đóng gói sẵn danh sách + ảnh.

## v2.7.0
- Giải trí: phim dài nhiều giờ không còn bị cắt danh sách đoạn video.
- Giải trí: khi link bị chặn chỉ chờ thử lại 1 lần, mở phim đỡ lâu.

## v2.6.0
- Giải trí: Lên/Xuống chọn phim, Trái/Phải đổi tab (không còn phải leo lên thanh tab).
- Giải trí: sửa phim YouTube báo HTTP 403 (bỏ client ANDROID_VR, thêm VISIONOS; tải thử link trước khi phát; hỗ trợ hình và tiếng tách riêng, tối đa 480p).
- Build: thêm 4 hàm SDL còn thiếu vào build/sdl_symbols.txt.

## v2.5.0
- Chim/rồng/phượng trong app One All giờ hiện ở MỌI tab (trước đây chỉ ở Dashboard). Bong bóng nói vẫn chỉ ở Dashboard để không che nội dung.
- Bay lượn 5 kiểu, mỗi lượt một kiểu: vòng elip, số 8 lớn, quỹ đạo tròn, lượn sóng ngang, lao xuống - vút lên. Nghỉ 15-20 giây giữa các lượt.
- Sửa lỗi có từ trước: chim không bao giờ đậu khi có bản mới vì hàm đậu không được gọi. Giờ có One All bản mới thì chim bay tới đậu ở tab Cài đặt, có app bản mới thì đậu ở tab Ứng dụng, kèm bong bóng; cập nhật xong thì bay về ổ.
- Chim ở menu máy (chimbay) vẫn chỉ hiện ở mục Apps của menu máy (không đổi).

## v2.4.0
- Phim bộ, Hoạt hình 3D, Việt Nam: mỗi dòng là một BỘ PHIM (danh sách phát chính thức của kênh), ghi đúng số tập. Bấm A để vào danh sách tập đúng thứ tự, B quay lại.
- Nhớ phút đang xem của từng tập (lưu 10 giây một lần): vào lại phát tiếp từ chỗ dừng, con trỏ tự nhảy tới tập đang xem dở hoặc tập kế tiếp; có nhãn "Đã xem"/"Đang xem dở".
- Hết tập tự phát tập kế tiếp; hết bộ thì dừng (không quay lại tập 1). L1/R1 chuyển tập.
- Tìm kiếm: hiện bộ phim trước, rồi các video lẻ.

## v2.3.2
- Tìm kiếm: tên phim không có trên các kênh đã chọn thì tìm tiếp trên YouTube, chỉ nhận kênh đã xác minh (dấu tích) và có thuyết minh/lồng tiếng trong tiêu đề.

## v2.3.1
- Sửa: từ khóa không có kết quả không còn làm dừng tìm dự phòng (YouTube báo "Không thấy video nào" khi 0 kết quả).
- Mục Phim hỏi các kênh song song nên mở tab nhanh hơn nhiều.

## v2.3.0
- Gộp Phim vào Giải trí: bỏ ô "Phim" riêng ở Thư giãn và mục "Phim Free" trùng lặp. Giải trí có mục "Phim thuyết minh" với một thanh tab duy nhất: Yêu thích, Phim bộ, Phim lẻ, Hoạt hình 3D, Phim ngắn, Việt Nam, Tìm kiếm. Trái/phải chuyển tab, L1/R1 đổi thể loại, START tìm, Y tải lại, X thêm Yêu thích.
- Có thêm "Xem lại tập gần nhất" ở màn hình chính Giải trí.

## v2.2.2
- Phim/YouTube: kết quả tìm hiện dạng danh sách kiểu YouTube (ảnh bìa ngang, thời lượng, tên phim 2 dòng, tên kênh).

## v2.2.1
- Phim: chỉ hiện phim thuyết minh/lồng tiếng (và phim Việt tiếng gốc); thêm phim lẻ Võ thuật, Cổ trang, Hình sự, Chiến tranh, Viễn tưởng; bỏ mục phim cổ điển tiếng nước ngoài khỏi mục Phim.

## v2.2.0
- Phim: thêm Hoạt hình 3D Trung Quốc (Tiên hiệp, Tu tiên, Xuyên không, Trọng sinh, Huyền huyễn) từ kênh Tencent Video Animation và YOUKU Animation. Xem trực tuyến.

## v2.1.3
- Phim: thêm Phim ngắn (3-40 phút); Tìm theo tên nhận cả phim dài lẫn video ngắn (phim dài xếp trước), tìm trên cả 5 kênh.

## v2.1.2
- Phim: mục nào ra dưới 8 kết quả thì tự tìm thêm bằng từ khóa khác; phim lẻ vẫn thiếu thì nhận cả video từ 40 phút.

## v2.1.1
- Phim: thêm Phim Việt Nam (kênh VTV, THVL), phim lẻ theo thể loại và phim cổ điển miễn phí.

## v2.1.0
- Thư giãn > Phim: phim kiếm hiệp/cổ trang (Phim bộ, Phim lẻ, Tìm theo tên, Xem lại tập gần nhất). Chỉ lấy video của kênh YouTube YOUKU Vietnam và WeTV Vietnam; dùng chung trình phát của Giải trí. Cần runtime Giải trí như trước.

## v2.0.9
- TikTok Lite: khi nguồn đang chặn, màn hình ghi "Nguồn đang chặn, thử lại sau N phút" (tìm kiếm, video và thông tin tác giả); thẻ tác giả không còn treo ở "Đang tải thông tin...".
- Gõ "sửa lỗi" với chim (khi đã cấu hình AI): AI được chọn thêm cách sửa trong danh sách cho phép (cấp quyền chạy, bỏ CRLF có sao lưu, tạo thư mục thiếu), chỉ trong Apps/<app>/. AI không chạy lệnh, không xóa file; không sửa được mọi loại lỗi.

## v2.0.8
- Cập nhật OTA: nâng giới hạn dung lượng gói từ 40 MB lên 150 MB, thời gian tải tối đa từ 10 lên 30 phút.
- TikTok Lite: khi tikwm.com trả trang chống bot (403 "Just a moment"), app dừng gọi ngay và nghỉ 10 phút cho đúng chức năng đó (feed vẫn tải bình thường), thay vì thử dồn dập. **Tìm kiếm / thông tin tác giả vẫn không dùng được khi nguồn còn chặn.** "Tải lại bằng cách khác" cho phép thử lại ngay.
- Cập nhật số phiên bản ghi trong chimbay.

## v2.0.7
**Chọn con vật Chim / Phượng / Rồng (có đủ biểu cảm)** - `oneall` và `chimbay` được dịch lại cho phần này:
- **Cài đặt > Giao diện > "Con vật bay ở menu máy"**: Chim · Phượng · Rồng (◄ ► hoặc A, xoay vòng). **Chim trong app đổi ngay** (ổ báo lỗi, khung chat, thẻ Tổng quản); **chim ngoài menu máy** đổi sau khi thoát One All (lúc đó `launch.sh` bật lại `chimbay`).
- **Phượng nay là chim lông cầu vồng** (thay hình phượng hoàng cũ): sprite `chimbay/fly_phuong.raw` tạo từ ảnh nền trắng bằng `python3 tools/make_phuong_from_image.py <ảnh>` (tách nền, bóp mép, đặt vào khung 161x128). Con này không có cánh để vỗ nên ở menu máy bay kiểu "không đập cánh, nhấp nhô" như rồng (`chimbay.c`).
- **Rồng và Phượng có đủ 6 biểu cảm như chim** (vui, nháy mắt, buồn, chán, nghĩ, nói/lo lắng) ở `assets/bird/{rong,phuong}_*.png`: đổi mắt (nhắm cười, mi xệ, lim dim, nhìn lên), miệng (há / khép mếu), giọt lệ, "zZ" và bong bóng nghĩ; "nói" há miệng, xen kẽ với "buồn" để nhép miệng khi báo lỗi. Dựng lại bằng `python3 tools/make_bird_skins.py`. Thiếu ảnh của con vật thì dùng ảnh chim cùng biểu cảm (không vẽ vòng tròn trống).
- Tên mặc định của con vật trong chat theo lựa chọn: **Chim AThu / Phượng AThu / Rồng AThu** (tên bạn tự đặt vẫn được ưu tiên).
- **Lựa chọn không bị mất khi cập nhật hoặc chép đè**: gói không còn kèm `chimbay/skin` mà kèm `chimbay/skin.default` (= `rong`, mặc định của bản cài mới). File `skin` chỉ do bạn chọn trong app (chọn Chim thì ghi rõ `chim`, không xóa file). `scripts/ota.sh` giữ lại `chimbay/skin`, `off`, `nosweep` khi cập nhật.
- Sửa `chimbay.c`: nếu thiếu/hỏng `fly_rong.raw` hay `fly_phuong.raw` thì dùng chim **và** thông số cánh của chim (trước đây chim bị áp thông số cánh rồng/phượng). Ghi dòng `con vat: <tệp ảnh>` vào `chimbay.err`.
- **Giảm dung lượng gói**: `error.jpg` của TikTokLite và GiaiTri (cùng nội dung) nén lại 527 KB -> 110 KB mỗi bản (JPEG chất lượng 90, PSNR ~44 dB, chữ vẫn nét): gói đóng bằng `zip` thường từ ~39,7 MB xuống ~38,8 MB. `tools/check_release.sh` đổi quy tắc dung lượng: **LỖI chỉ khi >= 40.000.000 byte** (giới hạn tải thật của `ota.sh`), từ 38 MB đến dưới 40 MB là **CẢNH BÁO** (không làm hỏng CI), và dòng kết quả ghi số cảnh báo.
- Gói có thư mục `System/starts/03_oneall_chim.sh` ở gốc zip như README đã nói; đặt lại quyền chạy cho `bin/mpv` và các file Cau2abc. `tools/check_release.sh` kiểm thêm ảnh biểu cảm, `skin.default`, và cấm gói kèm `chimbay/skin`.
- Kiểm thử mới: `tests/skin_test.sh` (18 ảnh biểu cảm; nhận dạng đúng bộ ảnh theo màu; app 90 kiểm tra gọi đúng mã Cài đặt và nạp thật từng ảnh; chim menu thật trên màn hình giả 7 ca) và `tests/ota_skin_test.sh` (11 kiểm tra). Chưa thử trên máy Brick thật.

**Bản vá giao diện TikTok (TikTok Lite và launcher Cau2abc):**
- **Thanh tab điều khiển được bằng phím** (TikTok Lite, kiểu TikTok): **Select + Trái/Phải** = tab trên cùng "Bạn bè | Đang theo dõi | Dành cho bạn"; **Select + L1/R1** = thanh dưới Trang chủ / Bạn bè / Đã thích / Hồ sơ (tab sáng theo trang đang xem, trước đây "Trang chủ" luôn sáng); **Select + Y** = Lưu (tải video về máy). Nút giữa/kính lúp vẫn là **Start**, tim **X**, bình luận **L1**, tác giả/chia sẻ **R1**. Bảng phím hai bên và "Trợ giúp phím" đã cập nhật.
- **Bạn bè và Đang theo dõi của TÀI KHOẢN TikTok đã đăng nhập** (tính năng của giao diện gốc BrickTok, nay có trong giao diện TikTok): gọi resolver `bricktok-resolver` đúng như `bricktok.elf` (`/feed?collection=friends|following`, thu thập nền rồi hỏi lại bằng `cache_only=1`), dùng chung phiên QR. Chưa đăng nhập: "Đang theo dõi" dùng danh sách tác giả theo dõi trên máy, "Bạn bè" báo cần đăng nhập. Nếu TikTok không cung cấp mục này cho phiên web thì hiện thông báo tiếng Việt rõ ràng (resolver có cờ `friends_not_exposed`). Chẩn đoán: `data/bricktok/btcore_debug.log`.
- **TikTok Cau2abc (BrickTok) mở bằng giao diện TikTok Lite theo mặc định.** `bricktok.elf` không có mã nguồn nên không sửa được; phần engine (resolver, đăng nhập QR, phiên, cấu hình, `userdata`) giữ nguyên và dùng chung, chỉ phần hiển thị đổi sang giao diện kiểu TikTok. Không có TikTok Lite hoặc Lite thoát lỗi thì tự chạy `bricktok.elf` như cũ.
- Quay lại giao diện BrickTok gốc: Cài đặt > Tài khoản > "Giao diện khi mở TikTok Cau2abc" = BrickTok gốc (tạo `userdata/classic_ui`), hoặc Tài khoản TikTok > "Giao diện gốc TikTok Brick", hoặc đặt `BT_CLASSIC=1`.
- Thêm `tests/tiktok_nav_test.py` (34 kiểm tra), `tests/tiktok_collection_test.py` (13 kiểm tra, resolver giả) và `tests/tiktok_launch_redirect_test.sh` (8 kiểm tra). Chưa thử trên máy Brick thật.
- Đổi tên: dòng ghi chú v2.0.2 ở dưới đã ghi `@CAU2ABC.PLAYER`.
- **Chim ngoài menu máy (chimbay): nền khung chữ TRONG SUỐT thật.** Trước đây khung là nền trắng đặc (chỉ mờ 22% toàn bộ nên vẫn che kín icon app phía sau). Nay nền kính tối chỉ ~39% đặc (còn ~30% sau hệ số `BUB_ALPHA` 0.78), viền sáng mảnh, chữ trắng có viền đen mảnh nên đọc được trên mọi nền. Chỉ đổi `chimbay/bubble.raw` (dựng bằng `tools/make_bubbles.py`), **không dịch lại binary `chimbay`**; `tests/chimbay_test.c` vẫn 51/51.
- **Mặc định chim tự bay ra mục Apps của menu máy ngay khi bật máy**, không cần mở/thoát One All trước. `chimbay/boot_hook.sh` (tự tìm One All trong `Apps/`, `App/`, `Tools/*/*.pak`) được chép vào `System/starts/03_oneall_chim.sh` mỗi lần mở One All; `launch.sh` tạo thư mục `System/starts` nếu chưa có và thay hook cũ (đường dẫn cứng). Gói có sẵn `System/starts/03_oneall_chim.sh` ở gốc zip: chép thư mục `System` vào gốc thẻ SD là chim bay từ lần bật máy đầu tiên. Tắt chim: tạo file `chimbay/off`. Chỉ có tác dụng nếu firmware thật sự chạy các script trong `System/starts` lúc khởi động (như tính năng RAM ảo tự bật); chưa thử trên máy thật.
- Thêm `tests/chim_boot_hook_test.sh` (11 kiểm tra: ba kiểu bố trí thư mục, không có One All, file `off`, `launch.sh` tạo hook, thay hook cũ, độ trong suốt của `bubble.raw`).

**Đổi tên Cau2abc:**
- Đổi tên: mọi chỗ ghi tên cũ trong v2.0.6 (chữ hiển thị, tên tệp, tên chủ đề, mã nguồn, tài liệu, kiểm thử) đã thay bằng **Cau2abc**. Tên chủ đề đầu tiên là "Original Cau2abc"; mã chủ đề đổi từ `nxt00..nxt35` sang `c2a00..c2a35`; `LICENSE_NXT_MIT.txt` -> `LICENSE_MIT.txt`; `tests/music_v206_test.py` -> `tests/music_v207_test.py`.
- Mục "Spotify" mở **Cau2abc Music** nếu có ở `Apps/Music_Cau2abc` hoặc `Relax/Music_Cau2abc` (vẫn nhận thư mục `*Retro_Music*` của bản cài cũ). Cài đặt cũ đang chọn chủ đề `nxt..` tự chuyển về chủ đề đầu tiên.
- Giữ lại nguyên văn dòng bản quyền MIT trong `Relax/Music/LICENSE_MIT.txt` (giấy phép MIT bắt buộc giữ).
- Chỉ đổi tên và số phiên bản; không đổi chức năng nào khác của v2.0.6.

## v2.0.6
App **Nghe nhạc** (Thư giãn) học thêm từ Cau2abc Music. Toàn bộ mã còn lại của v2.0.5 giữ nguyên.
- **Radio** (mục mới trên màn hình chính): Đài Việt Nam (danh sách tải từ radio-browser.info, lưu bản sao để dùng khi mất mạng), Tìm đài theo tên, đài Nhật / Singapore / Malaysia / Mỹ (đi kèm), và đài của bạn (`data/radio_user.txt`, mỗi dòng `Tên | link`). Đài hỗ trợ yêu thích và playlist; mất luồng thì tự nối lại tối đa 3 lần, không nhảy sang đài khác.
- **SoundCloud và YouTube Music qua yt-dlp**: kết quả của Tìm bài hát gộp thêm hai nguồn này (tìm song song, không trùng với YouTube). Đi kèm yt-dlp bản Python thuần (3 MB, `bin/yt-dlp`, chạy bằng python3 của runtime); Cài đặt > Cập nhật yt-dlp tải bản mới về `data/bin/yt-dlp` khi YouTube đổi giao thức. Có công tắc tắt từng nguồn trong Cài đặt > Nguồn nhạc.
- **36 chủ đề Cau2abc** cho màn hình Đang phát (cassette, radio cổ, máy quay đĩa, Walkman...): ảnh nền + ảnh bìa + tên bài + lời đồng bộ + thanh tiến trình theo đúng bố cục của chủ đề. Mặc định bật chủ đề "Original Cau2abc". Bấm **L1** khi đang phát để đổi chủ đề, hoặc Cài đặt > Chủ đề Đang phát; chọn "Tắt" để quay lại kiểu LED / Đĩa / Ảnh bìa cũ.
- **Spotify**: không nhúng được (Cau2abc dùng chương trình đóng riêng và cần Spotify Premium). Mục "Spotify" trên màn hình chính mở Cau2abc Music nếu đã cài ở `Apps/Music_Cau2abc` hoặc `Relax/Music_Cau2abc`; nhạc đang phát của app Nghe nhạc được tạm dừng.
- Dịch lại `oneall` (số phiên bản). Thêm `tests/music_v207_test.py` (117 kiểm tra). Sửa 2 bài kiểm tra cũ cho khớp màn hình chính mới (10 mục) và chủ đề mặc định.
- Chưa thử trên máy Brick thật. Chưa kiểm tra được trực tiếp: tìm/phát SoundCloud và YouTube Music (cần mạng ngoài), radio-browser.info, mở Cau2abc Music từ Nghe nhạc.

## v2.0.5
- Chim AThu trên menu máy: khung chữ **mờ đi một chút** (độ đặc 78%) nên vẫn thấy các app phía sau, không che kín nữa.
- Bớt nhấp nháy chữ: khi chim đậu, cảnh chim + chữ chỉ dựng một lần cho mỗi câu (không dựng lại 60 lần/giây); khi menu máy vẽ đè lên thì vẽ bù lại nhanh hơn (dò dày hơn, mỗi 1 ms).
- Chỉ sửa `chimbay/chimbay.c` (dịch lại `chimbay/chimbay`). Toàn bộ mã v2.0.4 còn lại giữ nguyên, chỉ nâng số phiên bản.
- Chưa thử trên máy Brick thật.

## v2.0.4
- TikTok Lite: màn hình video đổi sang **kiểu TikTok** (mặc định mới): tab "Đang theo dõi | Dành cho bạn" + nút tìm kiếm trên đầu; cột nút bên phải đè lên video (avatar có dấu +, tim, bình luận, lưu, chia sẻ, đĩa nhạc); tên tác giả, mô tả, hashtag, nhạc ở góc dưới trái có lớp mờ đen; thanh tiến trình mảnh màu trắng; thanh tab đáy có nút giữa tìm kiếm kiểu TikTok (viền xanh/đỏ).
- Video dọc hẹp hơn màn hình: hai bên có bảng đen, trái là logo TikTok + nguồn đang xem + giờ/pin, phải là bảng hướng dẫn phím. Video ngang/lấp đầy thì mọi thứ đè lên video.
- Cài đặt vẫn đủ các mục cũ, gom thành 6 tab: Hình ảnh, Phát, Giao diện, Nguồn, Dữ liệu, Tài khoản (L1/R1 đổi tab). Thêm lựa chọn "Kiểu TikTok" ở Giao diện > Kiểu hiển thị; kiểu cũ (Hai bên video, Đè lên video, Ẩn hết) vẫn còn. Người dùng cũ đang để "Hai bên video" được chuyển sang "Kiểu TikTok" một lần.
- Giao diện gốc `bricktok.elf` giữ nguyên (không có mã nguồn để sửa). Dựng thử bằng Pillow, chưa thử trên máy Brick thật.

## v2.0.3
- TikTok Lite: menu (Y) chia tab dưới kiểu điện thoại: Trang chủ, Khám phá, Hồ sơ, Cài đặt. L1/R1 đổi tab.
- Màn hình video kiểu điện thoại: thanh tab đáy, "Theo dõi | Dành cho bạn" trên đầu. Giao diện gốc chỉ còn trong trang Tài khoản TikTok.
- Cài đặt gom thành tab: Video, Giao diện, Nguồn, Dữ liệu, Tài khoản; các mục giữ nguyên.
- Giao diện gốc (`bricktok.elf`) không đổi vì không có mã nguồn. Chưa thử trên máy Brick thật.

## v2.0.2
- Chim đậu trên ô One All hiện "Đang suy nghĩ....", quét xong báo: ổn / đã sửa lỗi nhỏ / lỗi khó báo chủ nhân (`chimbay/bubble.raw`).
- Sau khi báo kết quả, chim hiện câu gợi ý, đổi mỗi 5 giây (sửa câu ở `tools/make_bubbles.py`).
- Chat với chim: nút "Sửa lỗi giúp tôi" (thay "Mẹo tiết kiệm pin") hoặc gõ "sửa lỗi": sửa lỗi đơn giản thật, kiểm tra lại rồi mới báo; không cần AI. `oneall` được dịch lại.
- Sửa sót của v2.0.1: chỉ tên mặc định được đổi, hồ sơ đã lưu vẫn hiện `@CAU2ABC.PLAYER`. Launcher TikTok Cau2abc giờ đổi luôn trong `state.json`.
- Sửa theo video: bong bóng nhỏ lại, chỉ hiện "Suy nghĩ...." và câu ngẫm đời (thay cho báo kết quả/gợi ý); vẽ bù ngay khi menu máy đè lên để bớt nhấp nháy; đường bay giữ trong vùng Apps.
- Quay lại mục Apps: chim bay ra ngay nếu ô One All ở đúng chỗ cũ.
- Bớt khựng: nhớ PID của MainUI, không quét cả `/proc` mỗi 0,5 giây.
- Tự sửa lỗi an toàn (CRLF, BOM, quyền chạy, hoa/thường tên launch) giữ như cũ. Binary `oneall` chỉ đổi chuỗi phiên bản.
- Chưa thử trên máy Brick thật.

## v2.0.1
Số phiên bản **2.0.1** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite lên **7.1** (`.relax_stamp` = relax-13). Binary `oneall` và `chimbay` chỉ đổi chuỗi phiên bản (cùng độ dài).

- **Đổi tên**: thư mục `NXT_Retro_BrickTok` → `TikTok_Cau2abc` (nhãn "TikTok Cau2abc 2.0"); chữ hiển thị "BrickTok" trong TikTok Lite và trong giao diện gốc đổi thành "TikTok Brick". Một số chuỗi ngắn trong `bricktok.elf` không đủ chỗ cho "TikTok Brick" nên dùng "TikTok" hoặc "Brick". **Giữ nguyên** tên nội bộ `bricktok.elf`, `bricktok-resolver`, `data/bricktok/` (dữ liệu đăng nhập) và thư mục video `/Videos/BrickTok` để không mất phiên đăng nhập. Bản cài riêng cũ `Apps/NXT_Retro_BrickTok` vẫn được nhận làm phương án dự phòng.
- **Giao diện giống TikTok Lite**: `bricktok.elf` là chương trình đã biên dịch (không có mã nguồn) nên KHÔNG đổi được giao diện của nó. Thay vào đó, "TikTok Brick của tôi" (Menu và Tài khoản TikTok) mở bằng giao diện TikTok Lite; đăng nhập QR xong thì quay về TikTok Lite và tự mở video của tôi (trước đây nhảy sang giao diện gốc). Giao diện gốc vẫn còn ở mục "Giao diện gốc TikTok Brick" (bạn bè, theo dõi, yêu thích).
- **Vào nhanh hơn**: bật sẵn resolver ở luồng nền ngay khi mở menu tài khoản (`btcore.prewarm()`), chu kỳ chờ endpoint 150 ms → 40 ms, không còn đóng TikTok Lite rồi khởi động tiến trình riêng (kèm kiểm tra GPU/runtime) cho mục video của tôi.
- Chữ "NXT" còn lại trong `bricktok.elf` (nhãn hiển thị và tên người chơi mặc định) cũng đã đổi thành "Cau2abc".
- Chưa thử trên máy Brick thật. Định dạng phản hồi `/feed?channel=` của resolver vẫn chưa kiểm chứng (xem `btcore_debug.log`).

## v2.0.0
Số phiên bản **2.0.0** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite lên **7.0**. Binary `oneall` và `chimbay` chỉ đổi chuỗi phiên bản (cùng độ dài).

- **Mục mới "Video của tôi"** (Menu và Tài khoản TikTok): xem video của nick đã đăng nhập ngay trong TikTok Lite, không qua tikwm.com. Mô-đun mới `btcore.py` bật `bricktok-resolver` (cùng phiên đăng nhập QR của BrickTok), gọi `GET /feed?channel=<tên>&lang=vi`, phát qua `GET /video/<id>`. Lần đầu nhập tên kênh `@ten_kenh` (bàn phím `NickScreen`), lưu ở cài đặt `bt_nick`; đổi ở *Tài khoản TikTok > Đổi tên kênh của tôi*.
- Resolver chỉ cho 1 phiên: `btcore.stop()` chạy trước khi mở BrickTok; `launch.sh` dọn `btcore.pid` khi thoát.
- Chẩn đoán: `data/bricktok/btcore_debug.log` (endpoint, URL gọi, 3000 ký tự đầu của phản hồi, kết quả thử phát) và `btcore.log` (đầu ra resolver).
- Kiểm thử: `tests/btcore_test.py` (resolver giả: khởi động, đọc feed, bỏ bài ảnh, đổi ms→giây, lỗi tiếng Việt, tắt tiến trình), `tests/tiktok_bricktok_flow_test.py` (26 kiểm tra, gồm menu/feed/nhập tên). **Định dạng phản hồi của resolver thật chưa kiểm chứng**: dựng từ chuỗi trong binary (`items`, `id`, `title`, `author`, `cover`, `duration`...) và `/video/<id>` như BrickTok GUI dùng. Nếu sai, `btcore_debug.log` có đủ dữ liệu để chỉnh đúng.

## v1.9.9
Số phiên bản **1.9.9** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite lên **6.9**. Binary `oneall` và `chimbay` chỉ đổi chuỗi phiên bản (cùng độ dài).

- **Đăng nhập lại thất bại không còn làm mất phiên cũ**: trước khi xóa phiên để quét QR mới, launcher sao lưu `native-core`, `web-session`, `web-profile` vào `session-backup/`. Đăng nhập mới thất bại (hoặc bước đăng xuất cũ lỗi) thì trả phiên cũ về, báo "ĐÃ GIỮ phiên cũ"; thành công thì xóa bản sao lưu. Máy tắt/bị ngắt giữa chừng: lần mở sau tự trả phiên cũ về. Nếu thẻ không đủ chỗ để sao lưu thì bỏ qua sao lưu, chạy như cũ.
- **QR sập sớm thì tự thử lại 1 lần**: nếu bước chờ trang QR thất bại trong vòng 25 giây (kiểu `web_helper_closed` sau 12-40 giây trong log), launcher tự chạy lại đăng nhập một lần (ghi `login_retry` trong `tiktok.log`).
- Kiểm thử: `tests/bricktok_launch_flow_test.sh` thêm 7 kiểm tra (đăng nhập lại thất bại giữ phiên cũ, thành công thay phiên mới và xóa sao lưu, QR sập lần 1 rồi thành công lần 2, ngắt giữa chừng tự phục hồi). Chạy với core giả, **chưa thử trên máy Brick thật**.

## v1.9.8
Số phiên bản **1.9.8** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite lên **6.8**. Binary `oneall` và `chimbay` chỉ đổi chuỗi phiên bản (cùng độ dài).

Chẩn đoán từ log: đăng nhập QR **đã thành công** (`stage=connected outcome=ok`) nhưng TikTok Lite chỉ quay về danh sách video công khai (tikwm.com, không dùng phiên đăng nhập) nên không thấy tài khoản/video của mình; bấm "Đăng nhập" thêm lần nữa thì luôn đăng xuất trước nên mất phiên.

- **Đăng nhập xong vào thẳng TikTok của mình**: `start-action` thêm dòng 3 `then=open`; khi đăng nhập thành công `NXT_Retro_BrickTok/launch.sh` không quay về TikTok Lite mà chạy luôn giao diện BrickTok dùng phiên vừa đăng nhập (video của tôi, đang theo dõi, bạn bè). Thoát BrickTok thì về One All.
- **Mục mới "Mở TikTok của tôi (video, theo dõi)"** trong menu tài khoản: `start-action = open` vào giao diện BrickTok, giữ nguyên phiên, không đăng xuất, không đăng nhập lại.
- **Đăng nhập lại / Đăng xuất có bước xác nhận** (cả hai đều xóa phiên hiện tại), hết cảnh bấm nhầm là mất đăng nhập. Nhãn menu khi đã đăng nhập: "TikTok của tôi (đã đăng nhập)".
- Kiểm thử: `tests/tiktok_bricktok_flow_test.py` cập nhật + `tests/bricktok_launch_flow_test.sh` mô phỏng launcher 4 trường hợp (login+then=open, login thường, open, logout). **Chưa thử trên máy Brick thật.**
- Chưa sửa: các lần QR không hiện (`page_wait` / `web_helper_closed`) do trình duyệt trong `Apps/BTK`; gửi `/mnt/SDCARD/bricktok_login_debug.log` và `data/bricktok/web-health.log` để xử lý tiếp. Feed công khai vẫn phụ thuộc tikwm.com.

## v1.9.6
Số phiên bản **1.9.6** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. Binary `oneall` là bản v1.9.5, chỉ đổi chuỗi phiên bản (cùng độ dài).

- Nút **"Mở TikTok"** đổi thành **"Đăng nhập TikTok"**.
- **Không hiện mã QR**: nguyên nhân CHƯA xác định chắc (trang QR do trình duyệt trong `Apps/BTK` vẽ). Đã sửa một nguyên nhân khả nghi: BrickTok và trình duyệt kế thừa `HOME`, `PATH`, `LD_LIBRARY_PATH`, `MPV_HOME` của TikTok Lite / One All; nay được trả về môi trường gốc.
- Đăng nhập thất bại thì ghi `/mnt/SDCARD/bricktok_login_debug.log` (log, `start-web.sh`, danh sách file BTK; không có cookie/session).
- **Chim ngoài menu máy không hiện**: `chimbay` nay nhận icon One All rộng 48-330 px (trước 72-300), cả khi menu kéo icon thành hình vuông, và vẫn dò khi màn hình có chuyển động. Chim lượn **quanh icon One All** 10 giây rồi đậu 30 giây. Chưa thử trên máy thật.
- **Không tải được video** (`'dict' object has no attribute 'strip'`): nguồn TikWM có lúc trả tiêu đề dạng object; nay đọc an toàn.

## v1.9.5
Số phiên bản **1.9.5** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. `chimbay/chimbay` giữ nguyên bản v1.9.4 (không đổi mã); `oneall` dựng lại từ mã nguồn.

### Chim được cấp quyền tự sửa lỗi nhỏ, lỗi khó thì báo chủ nhân
- Chim vẫn dùng bộ tự sửa của Tổng quản (bật mặc định, tắt bằng `GUARD_AUTOFIX=0` trong `guard.conf`) và nay sửa được **4 loại lỗi nhỏ** của launch script trong `Apps/<app>/`: CRLF cuối dòng, thiếu quyền chạy (đã có từ v1.8.8), **dấu BOM đầu file** (làm dòng `#!/bin/sh` hỏng, thoát mã 127) và **config.json ghi sai chữ hoa/thường tên launch script** (chỉ sửa khi có đúng một file khớp). Luôn sao lưu `*.oneall.bak` trước khi sửa, không ghi đè bản sao lưu cũ, sửa không được thì trả nguyên trạng.
- Không sửa gì ngoài bốn loại trên: thiếu file thật, crash, hết RAM, đầy thẻ, quá nhiệt, lỗi trong code app... đều **không tự sửa**, chim ghi vào báo cáo và báo chủ nhân.
- Lúc chim đậu ở menu máy (`guard.sh sweep`), những gì chim vừa tự sửa được ghi vào `.guard/fixed_away.txt` và số lượng vào trường thứ 6 của `sweep.stat`. Mở One All, chim về tổ nói: "Mình đã tự sửa K lỗi nhỏ: ..." và "M thẻ lỗi khó, mình chưa tự sửa được nên báo chủ nhân". Thẻ vừa sửa xong không còn bị tính là lỗi.
- Kiểm thử: `tests/guard_sweep_test.sh` thêm 13 kiểm tra (34 tổng): bỏ BOM + CRLF cùng lúc, sao lưu, script sau sửa qua `sh -n`, sửa tên launch trong config.json, lỗi khó không bị bịa file, đếm đúng số lỗi đã sửa và số thẻ lỗi còn lại. Các bài test Tổng quản cũ vẫn đạt. **Chưa thử trên máy Brick thật.**

## v1.9.4
Số phiên bản **1.9.4** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. Binary `oneall` và `chimbay/chimbay` được **dựng lại từ mã nguồn** (aarch64, glibc <= 2.27, không phụ thuộc libstdc++); `src/` có đổi (ui_guard.cpp, ui.hpp).

### Chim trên menu máy: bay 10 giây, đậu 30 giây và QUÉT THẬT thẻ game/app (chimbay)
- **Chu kỳ cố định**: ở mục Apps (thấy icon One All), chim bay vòng quanh vỗ cánh **đúng 10 giây** (trước là ngẫu nhiên 10-15 giây) -> đậu trên ô One All **đúng 30 giây** -> bay lại. Sang Game/tab khác thì chim ẩn.
- **Mỗi lần chim đậu xuống, quét thật**: `chimbay` gọi `scripts/guard.sh sweep` ở nền (nice 19, không chen vào việc vẽ). `sweep` chạy đúng bộ kiểm tra của Tổng quản trên **mọi thẻ app/game**, ĐẾM số thẻ đã quét và số thẻ có lỗi, ghi `.guard/sweep.stat` (giờ xong | số thẻ quét | số thẻ lỗi | lỗi | cảnh báo) và `.guard/prey.away` (chỉ thẻ có lỗi), rồi **bật cờ `.guard/away` CUỐI CÙNG**. Quét hỏng hoặc chưa xong thì không có cờ.
- **Báo cáo chính xác khi về tổ**: mở One All thì chim bay về tổ và nói: "Lúc HH:MM mình đã quét N thẻ game/app: M thẻ có lỗi" kèm tên thẻ lỗi. Số N lấy từ `sweep.stat` (số thẻ chim thật sự đã quét), không còn lấy số thẻ đang hiện trên màn hình. Không có `sweep.stat` hợp lệ, hoặc lượt quét cũ hơn 20 phút, thì chim **im lặng**, không báo số liệu không có thật. (v1.9.1-v1.9.3 đã bỏ phần quét này nên chim không báo gì khi về tổ.)
- **Bớt giật**: chim kiểm tra "icon còn đó không" 5 lần/giây thay vì 12 lần/giây (đọc framebuffer chậm gây khựng); trong One All, khung chữ lúc chim bay về tổ đứng yên ở giữa phía trên thay vì bám theo chim (chữ không còn rung từng pixel), nhịp co giãn thân chim lúc bay nhẹ và chậm hơn.
- **Nhận thêm tên tiến trình menu máy** (`MainUI`, `nextui`, `minui`, `PyUI`) để chim không bị tắt oan trên firmware khác.
- **Chẩn đoán khi chim không ra**: nếu menu máy đang chạy mà không thấy icon One All quá 20 giây, `chimbay.log` ghi rõ (kèm số lần dò, độ phân giải) và `chimbay` tự chụp **một** ảnh màn hình `chimbay/screen9.ppm`. Gửi hai file này lại để chỉnh cho đúng máy. Tạo file `chimbay/nosweep` để tắt việc quét, `chimbay/off` để tắt chim.
- Chim chỉ bắt đầu chạy sau khi thoát One All lần đầu mỗi lần bật máy (hoặc tự chạy lúc bật máy nếu có thư mục `System/starts`).

### Kiểm thử
- `tests/guard_sweep_test.sh` (mới, 21 kiểm tra): đếm đúng số thẻ (bỏ thư mục ẩn, thư mục không có config.json), đúng số thẻ lỗi, `prey.away` chỉ chứa thẻ lỗi, cờ `away` chỉ có sau khi quét xong, khóa chống quét chồng (mã 3, khóa cũ bị bỏ qua), không lỗi thì xóa `prey.away`, không có thư mục Apps thì số thẻ = 0.
- `tests/chimbay_test.c` cập nhật: mỗi lượt bay đúng 10 giây, đậu đúng 30 giây (49 kiểm tra).
- Chạy thật `chimbay` (bản x86, framebuffer giả, `guard.sh` thật, 3 app giả gồm 1 thiếu file khởi chạy và 1 crash): bay 10,0 s, đậu xuống thì tự chạy `sweep` -> `sweep.stat` = 3 thẻ quét, 2 thẻ lỗi, có cờ `away`.
- Các bài test cũ (guard, guard_fresh, guard_prey, guard_autofix, bird_alert, bird_hunt, bird_name, bubble_palette) vẫn đạt.
- **Chưa thử trên máy Brick thật**: việc chim nhận ra icon One All trên menu máy thật, độ mượt khi vẽ, và dòng báo cáo trong One All chưa được kiểm chứng trên thiết bị.

## v1.9.3
Số phiên bản **1.9.3** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. Binary `oneall` là bản v1.9.0, chỉ đổi chuỗi phiên bản (cùng độ dài) vì `src/` không đổi gì khác. Sửa lỗi **bấm "Mở TikTok" bị văng về One All**.

### Lỗi: bấm Menu > "Mở TikTok" thì thoát thẳng về One All
- **Hiện tượng** (quay video trên máy): bấm "Mở TikTok" -> màn hình đen -> One All hiện báo `TikTok thoát với mã lỗi 2 sau 23 giây`. Mã 2 là BrickTok tự thoát giữa chừng; vì TikTok Lite `exec` sang BrickTok nên không còn ai mở lại TikTok Lite -> One All lấy lại màn hình.
- **Gốc có thể kiểm chứng trong code**: `NXT_Retro_BrickTok/launch.sh` có `mkdir -p <data> /mnt/SDCARD/Videos/BrickTok || exit 2`: chỉ cần thư mục video tải về không tạo được (hoặc một thư mục dữ liệu bị file trùng tên chiếm chỗ) là app thoát **im lặng** mã 2. Mọi đường thoát khác của BrickTok (mã 79, 127, mã của giao diện) cũng văng thẳng về One All, không có log.
- **Sửa**:
  - `mkdir` tách riêng từng thư mục: thư mục dữ liệu vẫn bắt buộc nhưng **ghi rõ thư mục nào lỗi** vào `data/bricktok/tiktok.log`; thư mục `Videos/BrickTok` chỉ để lưu video tải nên **lỗi thì bỏ qua**, không còn làm chết app.
  - TikTok Lite chạy BrickTok như **tiến trình con** (trước là `exec`). BrickTok chết với mã khác 0 thì TikTok Lite **tự mở lại** và hiện thông báo "BrickTok bị lỗi (mã N)", đồng thời ghi chẩn đoán ra **`/mnt/SDCARD/bricktok_debug.log`** (40 dòng cuối log, BrickTok.txt) để gửi lại. Không còn văng im lặng.
  - Khi BrickTok quay về TikTok Lite đúng cách (đăng nhập xong), nó **dọn biến môi trường riêng** (`SDL_VIDEODRIVER=mali`, `LD_LIBRARY_PATH`, `GO*`, `BT_*`, `umask 077`) trước khi mở lại, để mpv/pygame của TikTok Lite không bị ảnh hưởng. Có cơ chế đánh dấu để không mở TikTok Lite hai lần.
  - `data/bricktok/tiktok.log` ghi thêm: lúc BrickTok khởi động, thư mục dữ liệu, mã thoát lúc dọn dẹp.
- **Đã thử**: chạy chuỗi TikTok Lite -> BrickTok -> quay về bằng bản giả lập (python/mpv/resolver giả) dưới `dash`, busybox 1.36 và busybox 1.27: (1) BrickTok thoát mã 2 -> TikTok Lite mở lại, thấy `login-result=fail:2`, có `bricktok_debug.log`; (2) chỉ `Videos/BrickTok` lỗi -> chạy tiếp bình thường; (3) đăng nhập thành công -> quay về đúng 1 lần, biến môi trường đã dọn. **Chưa thử trên máy Brick thật** (cần `bricktok-resolver` aarch64 và `Apps/BTK`).
- Nếu vẫn lỗi: gửi `Relax/TikTokLite/data/bricktok/tiktok.log` và `/mnt/SDCARD/bricktok_debug.log`.

## v1.9.2
Số phiên bản **1.9.2** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. Binary `oneall` là bản v1.9.0, chỉ đổi chuỗi phiên bản (cùng độ dài) vì `src/` không đổi gì khác. Thay đổi chính ở `chimbay/` (chim trên menu máy).

### Chim trên menu máy (chimbay)
- **Chim bay rồi mới đậu, chỉ ở mục Apps**: khi thấy icon One All (mục Apps), chim cất cánh từ ô One All, **bay vòng quanh màn hình 10-15 giây** (mỗi lượt bốc thăm ngẫu nhiên trong khoảng này; vỗ cánh 6 nhịp/giây, nghiêng người theo hướng bay) rồi **hạ cánh đậu trên ô One All đúng 30 giây**, hết 30 giây lại bay tiếp, cứ thế cho tới khi rời mục Apps.
- **Sang mục Game hay tab khác thì không có chim**: không thấy icon One All là chim ẩn ngay (trả lại nền đúng từng điểm ảnh). Quay lại mục Apps thì chim bay ra lại từ đầu.
- **Nhận ra icon cả khi chim bay đè lên**: lúc đang bay, chim có thể che ô One All; chimbay đọc nền thật phía dưới chim (đã lưu sẵn) nên không báo nhầm là mất icon, và vẫn ẩn kịp khi đổi tab ngay lúc chim đang che ô đó.
- Không bong bóng chữ, không quét lỗi game (như v1.9.1). Chỉnh số giây lúc dịch: `FLY_MIN`, `FLY_MAX`, `PERCH_SEC` (mặc định 10, 15, 30) ở đầu mục "dáng chim" trong `chimbay/chimbay.c`.
- Kiểm thử `tests/chimbay_test.c` viết lại (70 kiểm tra): độ dài lượt bay luôn 10-15 giây và có ngẫu nhiên thật, đậu đúng 30 giây rồi bay lại, cất/hạ cánh đúng chỗ đậu với cánh xếp, đường bay liền mạch trong màn hình có vỗ cánh, bay cả lượt trên menu giả bị "MainUI" vẽ đè mà ẩn chim xong nền vẫn y nguyên từng điểm ảnh, chim che kín giữa icon vẫn thấy icon, đổi tab lúc chim đang che thì báo mất icon. Đã chạy cả `chimbay` thật (bản x86, framebuffer giả) với thời gian thật: bay 13,8 s, đậu ~30 s, bay lại 12,3 s; đổi tab thì chim biến mất ngay, quay lại thì bay ra lại. **Chưa thử trên máy Brick thật.**

## v1.9.1
Số phiên bản **1.9.1** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. Binary `oneall` là bản v1.9.0, chỉ đổi chuỗi phiên bản (cùng độ dài) vì `src/` không đổi gì khác.

### Chim trên menu máy (chimbay)
- **Chỉ đậu trên One All**: chim chỉ hiện khi icon One All đang thấy trên màn hình (mục Apps), đậu yên trên ô đó, đúng theo vị trí ô. Sang Game hay tab khác thì ẩn.
- **Bỏ** bay vòng, bong bóng chữ và quét lỗi game khi ở ngoài app (`timing.conf`, `perch.conf` không còn dùng).
- Chẩn đoán: tạo file `chimbay/chup` để lưu ảnh màn hình `chimbay/screen0..2.ppm` mỗi 5 giây.
- Kiểm thử `tests/chimbay_test.c` viết lại. **Chưa thử trên máy Brick thật.**

## v1.9.0
Số phiên bản **1.9.0** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**. Thay đổi chính ở `chimbay/` (chim trên menu máy) + một dòng dọn dẹp trong `Relax/TikTokLite/launch.sh`. Binary `oneall` là bản v1.8.9 đã có, chỉ đổi chuỗi phiên bản (cùng độ dài) vì mã nguồn `src/` không đổi gì khác.

### Chim trên menu máy (chimbay)

- **Hết nhấp nháy**: `chimbay` viết lại bằng C (`chimbay/chimbay.c`, dịch bằng `sh chimbay/build.sh`; bản cũ không có mã nguồn, giữ làm `chimbay.old.v189`). Chim được vẽ lại ở **mọi trang framebuffer** mỗi nhịp (~60 Hz) kể cả khi đứng yên; không còn "xóa rồi vẽ lại" (nền không lộ giữa hai khung); chỉ trả nền nếu điểm ảnh còn đúng giá trị mình vẽ, nên không làm hỏng hình MainUI vẽ đè; đồng bộ vsync nếu driver hỗ trợ.
- **Chu kỳ mới**: bay vòng quanh khu vực ứng dụng **10 giây** (vỗ cánh thật: cánh xoay quanh vai, 6,5 nhịp/giây) → hạ cánh **đậu trên ô One All** (xếp cánh, đứng yên) **30 giây** → bay tiếp. Chỉnh số giây trong `chimbay/timing.conf` ("10 30"), chỗ đậu trong `chimbay/perch.conf` ("x y", mặc định `210 274`). Mẫu: `*.conf.example`.
- Giữ nguyên hành vi cũ: chỉ vẽ khi `MainUI` đang chạy (đặt `CHIM_ALWAYS=1` để vẽ luôn), tạo file `chimbay/off` để tắt, mỗi lượt bay vẫn kích hoạt quét lỗi game của Tổng quản (`.guard/away`, `prey.away`, `scan.done`) và bong bóng "Thấy lỗi rồi!/Quest xong".
- Kiểm thử mới `tests/chimbay_test.c` (đường bay liên tục, đúng 10 s bay / 30 s đậu, và 26 triệu lần MainUI giả vẽ đè mà không sai một điểm ảnh nào). **Chưa thử trên máy Brick thật.**
- `Relax/TikTokLite/launch.sh`: trước khi chuyển sang BrickTok (đăng nhập) dọn proxy/mpv đang chạy nền (trước đây `exec` bỏ qua dọn dẹp, chiếm RAM của BrickTok).

## v1.8.9
Số phiên bản **1.8.9** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7**.

- **Chim đi tuần đậu yên**: mỗi lượt tuần tra kéo dài đúng 10 giây, tối đa 3 điểm đậu. Giữa các điểm chim chỉ bay 0,9 giây, còn lại đậu yên (không vỗ cánh liên tục).
- **Chim về tổ đúng lúc**: hết 10 giây (hoặc khi bấm phím) chim về tổ, không còn chờ 5 phút.
- **Chu kỳ khoảng 30 giây**: sau khi về tổ, khoảng 30 giây sau chim lại bay ra (trước đây 10–15 giây khi đi tuần).
- **Giảm giật**: quét thư mục Apps chạy mỗi 5 giây (trước là 2 giây), ít khựng hình hơn khi chim đang bay.
- Kiểm thử `tests/bird_hunt_test.cpp` cập nhật theo chu kỳ 30–33 giây.

## v1.8.8
Số phiên bản **1.8.8** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite giữ **6.7** (phiên bản riêng của app); chỉ sửa lỗi hiển thị phiên bản sai (6.6 → 6.7) ở Menu > Phiên bản.

- **Cài đặt: cỡ chữ co giãn đúng khung**: khung "Xem trước" (Giao diện, Vòng sáng) nay cũng phóng theo "Cỡ chữ"; chữ và ô trong khung cắt bằng "..." theo bề rộng thật thay vì tràn ra ngoài.
- **Cài đặt: ô giá trị không tràn**: ô giá trị (ví dụ "Tiếng Việt", "Mặc định theo kiểu") tối đa khoảng 45% bề rộng hàng, dài hơn thì cắt "...".
- **Cài đặt: không đè chữ**: số trang "n/N" không còn đè lên phụ đề tiêu đề; phụ đề tự co lại.
- **Tổng quản tự sửa lỗi đơn giản** (`scripts/guard.sh`, mặc định bật, tắt bằng `GUARD_AUTOFIX=0` trong `guard.conf`): trước đây chim chỉ báo lỗi, nay với launch script `.sh` của app trong `Apps/` thì tự bỏ CRLF cuối dòng và cấp quyền chạy. Luôn sao lưu `<file>.oneall.bak` trước, không ghi đè backup cũ (chỉ cảnh báo), không đụng file ngoài thư mục app, file > 2 MiB hay symlink. Báo cáo có mục `[ĐÃ TỰ SỬA]`, nhật ký `.guard/fixed.log`, chim hiện thông báo một lần. Lỗi khác (crash, thiếu file, hết RAM...) vẫn chỉ báo, không tự sửa.
- **Chim kiểm tra lỗi game**: cứ 10-15 giây chim bay ra lượn một vòng kiểm tra lỗi của game (từ log và file, `.guard/prey.tsv`). Game có lỗi được **chấm đỏ** trên thẻ (lưới và danh sách) và chim báo tên game + lỗi, mỗi lỗi một lần. Không có lỗi thì chim bay về tổ. Chim không bay đè lên màn hình game đang chạy (lớp `sysoverlay` chưa vẽ).
- Kiểm thử mới: `tests/guard_prey_test.sh` (10 kiểm tra mồi), `tests/guard_autofix_test.sh` (25 kiểm tra: sửa CRLF/quyền, backup, không ghi đè backup cũ, không sửa launch trỏ ra ngoài, quét lần 2 không sửa lại, tắt bằng guard.conf).
- Đã kiểm tra bằng cách render trang Cài đặt ở 6 mức cỡ chữ (Rất bé, Bé, Vừa, Khá to, To, Rất to) trên bản build x86 offscreen.

## v1.8.6
Số phiên bản **1.8.6** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`. TikTok Lite lên **6.7**.

- **Cỡ hiển thị ứng dụng: to ra to, bé ra bé**: trước đây mọi chữ bị gom về 3 cỡ cố định (16/21/30 px) nên nhiều mức trong Cài đặt trông giống hệt nhau. Nay chữ vẽ đúng số px, 6 mức khác nhau rõ rệt: Rất bé (5 cột, chữ 13) - Bé (4 cột) - Vừa (3 cột, như cũ) - Khá to - To (2 cột, chữ 25) - Rất to (2 cột, chữ 30; danh sách cao hàng 96, chữ 34). Tên quá dài tự cắt bằng "..." theo bề rộng thật. Cài đặt hiện tên mức thay vì số.
- **TikTok Lite + NXT BrickTok đi chung một gói**: `Relax/TikTokLite/NXT_Retro_BrickTok/` (14 MB, launch.sh đã vá) nằm trong TikTok Lite; dữ liệu và đăng nhập của nó ở `Relax/TikTokLite/data/bricktok` (biến `BT_DATA_DIR`), nên OTA giữ nguyên như dữ liệu TikTok Lite. Cài đặt > "Mở TikTok" ghi `start-action` (`login`/`logout` + `return=`), mở BrickTok vào đúng bước đăng nhập QR (như SELECT+X), rồi **tự quay về TikTok Lite**, báo kết quả và hiện "Tài khoản TikTok: đã đăng nhập". Vẫn cần cài riêng `Apps/BTK` (trình duyệt WebKit, 357 MB, quá lớn cho OTA). Nếu thư mục đi kèm thiếu thì dùng bản cài riêng `Apps/NXT_Retro_BrickTok`. `check_release.sh` và CI đã cập nhật (quyền chạy, sha256 resolver, không chứa userdata).
- **Cài đặt: cỡ chữ toàn bộ One All**: trang Cài đặt giờ phóng theo mục "Cỡ chữ" (Rất bé → Rất to): chữ, ô và khoảng cách cùng tỉ lệ, chữ dài tự cắt "...", số hàng hiển thị tự giảm và cuộn theo con trỏ. Trước đây chỉ tab Ứng dụng đổi.
- **TikTok Lite: đăng nhập qua BrickTok**: đăng nhập QR trực tiếp đã tắt (TikTok trả lỗi 7 từ máy này). Mục Cài đặt > "Đăng nhập: mở BrickTok" thoát TikTok Lite rồi mở `Apps/NXT_Retro_BrickTok` (cần thêm `Apps/BTK`, có trình duyệt WebKit thật). Nếu chưa cài thì mục ghi "Mở TikTok: thiếu BrickTok". Cờ `auth.QR_LOGIN_ENABLED` vẫn giữ để bật lại QR sau này.
- **TikTok Lite: đăng nhập bằng mã QR (đã tắt, xem trên)**: Menu > "Đăng nhập TikTok (quét QR)" (hoặc trong Cài đặt). Máy hiện mã QR, mở app TikTok trên điện thoại > Hồ sơ > biểu tượng QR > Quét rồi bấm Đăng nhập, giống đăng nhập trên web. Phiên lưu ở `Relax/TikTokLite/data/session.json` (giữ nguyên khi cập nhật OTA). Mã tự đổi khi hết hạn; lỗi hiện lý do tiếng Việt, chi tiết ghi dòng `auth:` vào log. Thích/Theo dõi/Bình luận vẫn lưu trên máy.
- **TikTok Lite: chữ to cho cả app**: cỡ chữ mặc định 140% (80-200%), áp dụng cho menu, cài đặt, bàn phím, bình luận, bảng thông tin và nút cạnh video. Người dùng bản cũ được nâng lên 140% một lần.
- Kiểm thử: `tests/tiktok_qr_login_test.py` (máy chủ giả: xin mã, quét, xác nhận, lưu phiên; vẽ màn hình ở chữ 100/140/200%).

## v1.8.5
Số phiên bản **1.8.5** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Gõ dấu tiếng Việt trên mọi bàn phím ảo (Telex)**: bàn phím ảo của One All (tìm app, đổi tên app, chat với chim, đặt tên chim), Nghe nhạc (tìm bài hát, tên playlist), Giải trí (tìm phim, tìm kênh, tên nguồn) đều gõ được dấu. Kiểu gõ Telex: `s f r x j` = sắc, huyền, hỏi, ngã, nặng; `aa ee oo` = â ê ô; `aw ow uw` = ă ơ ư; `dd` = đ; `z` = bỏ dấu. Chỉ dùng các phím a–z, nên bố cục bàn phím không đổi.
- **Bật/tắt Telex**: One All và Nghe nhạc, Giải trí dùng **L1** (khi bàn phím đang mở). TikTok Lite dùng **R1** như trước. Mặc định bật. Trạng thái hiện ngay trên màn hình. Tắt Telex khi cần gõ tên tiếng Anh hoặc địa chỉ web.
- **Cụm cố định không bị ghép dấu**: `www.`, `.com`, `https://` trên bàn phím C++ được chèn nguyên văn, và chữ gõ tiếp (ví dụ `google`) cũng giữ nguyên cho đến khi bấm dấu cách, nên không cần tắt Telex khi gõ địa chỉ web.
- **Nhớ lựa chọn Telex**: bật/tắt Telex được lưu và dùng lại ở lần mở sau (One All: khóa `telex` trong `settings.conf`; Nghe nhạc: `telex` trong cài đặt; Giải trí: `telex` trong state).
- **Tìm app không phân biệt dấu** (One All): gõ `tro choi` tìm ra "Trò chơi", `duong` ra "Đường". Tìm kiếm của Nghe nhạc và Giải trí vốn đã bỏ dấu.
- **Gõ giữa chừng không mất chữ**: tắt Telex khi đang ghép dở thì chữ đã ghép vẫn được giữ.
- Kiểm thử: `tests/telex_test.cpp` (C++, 385 kiểm tra; kết quả khớp với `telex.py`) và `tests/telex_keyboard_test.py` (27 kiểm tra cho Nghe nhạc và Giải trí, có kiểm tra ba bản `telex.py` giống nhau). Đã thêm cả hai vào CI.
- Chưa kiểm tra trên máy thật: cần thử trên Brick, gõ thử tên tiếng Việt trong từng bàn phím, và kiểm tra hiển thị dấu với font của từng app.

## v1.8.4
Số phiên bản **1.8.4** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Chim báo lỗi có cánh đỏ**: khi bay báo lỗi, chim có hai chấm đỏ hai bên cánh, kèm khung bong bóng như trước.
- **Chim tự nói một mình, nhớ chủ nhân**: khi rảnh chim đi săn sâu và nói thêm các câu như "Nhớ chủ nhân quá...", "Chủ nhân đi đâu rồi nhỉ?".
- **Cập nhật OTA**: khi có bản One All mới hoặc đang cập nhật, chim bay đến tab Cài đặt và đậu ở đó. Đang cập nhật thì chim nói "Đang cập nhật One All, chờ mình nhé!". Cập nhật xong (thành công) chim bay về ổ. Nếu đang báo lỗi thì báo lỗi được ưu tiên.
- **Hành động đáng yêu**: khi chim đậu ở ổ và bạn rảnh tay, cứ 25–45 giây chim làm một việc: nghiêng đầu tò mò ("Hử? Có gì lạ không nhỉ?"), nhảy chào ba cái ("Chào bạn! Hôm nay bạn khỏe không?"), hoặc ngáp ("Ngáp... buồn ngủ quá đi."). Các hành động không chạy khi đang báo lỗi, đi săn, đậu ở Cài đặt hoặc đang chat.
- **Màu khung bong bóng**: chọn màu khung nói của chim và tin nhắn chim trong chat, gồm Theo giao diện, Hồng, Vàng, Xanh lá, Xanh dương, Tím, Đỏ, Trắng. Chọn trong **Cài đặt → Màu khung bong bóng chim & chat** (trái/phải), hoặc trong cửa sổ chat bằng nút **Màu khung**. Lựa chọn được lưu trong `settings.conf` (khóa `bubble_color`). Kiểm thử `tests/bubble_palette_test.cpp`.
- Kiểm thử: `tests/bird_hunt_test.cpp` có kiểm tra đường bay đến chỗ đậu, câu nói mới và hành động đáng yêu (25 kiểm tra).
- Chưa kiểm tra trên máy thật: cần thử khi có bản OTA mới, xem chim bay đến Cài đặt và về ổ sau khi cập nhật.

## v1.8.3
Số phiên bản **1.8.3** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Nhạc trên Dashboard, bấm A là phát**: chưa từng phát (không có `last.json`) thì bấm A sẽ phát theo thứ tự từ thư mục `Music` trên thẻ, không còn báo "Chưa có bài nào". Trong thẻ không có nhạc thì báo đúng là không thấy nhạc và gợi ý R3 để tìm nhạc mạng.
- **Bài không phát được không làm chết dịch vụ nhạc**: link mạng hết hạn hoặc mất mạng khi chuyển bài (Next/Prev, hết bài, hoặc khi tiếp tục phát) làm dịch vụ nền thoát và thẻ Nghe nhạc biến mất trên Dashboard. Nay bài đó được bỏ qua sang bài kế tiếp phát được; nếu không bài nào phát được thì dừng êm. Có kiểm thử `tests/music_skip_test.py`.
- **Tổng quản báo lỗi thực tế**: chỉ báo dòng log MỚI kể từ lần quét trước (không báo lại lỗi cũ như 404 của mấy ngày trước). Dòng echo của curl, dòng thử lại OTA và tình trạng chưa có mạng không còn được tính là lỗi của app. Có kiểm thử `tests/guard_fresh_test.sh`; bản v1.8.1 không qua test này.
- **Đặt tên cho chim AThu**: trong cửa sổ chat với chim, bấm **START** để đặt tên khác (tối đa 20 ký tự, để trống = "Chim AThu"). Tên lưu trong `settings.conf` (khóa `bird_name`), không đổi khi khởi động hay thoát app; OTA vẫn giữ file này. Tên mới hiện ở tiêu đề chat, lời chào và bong bóng báo lỗi. Kiểm thử `tests/bird_name_test.cpp`.
- **Kiểm thử cập nhật**: `tests/music_bg_test.py` đổi kỳ vọng theo hành vi mới (không có `last.json` thì phát từ thư mục Music).
- Chưa kiểm tra trên máy thật: cần thử trên Brick - bấm A khi chưa có bài, tìm nhạc mạng rồi thoát, bấm Next khi gặp bài hết hạn.


## v1.8.2
Số phiên bản **1.8.2** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **Ổ chim luôn hiện**: v1.8.1 chỉ vẽ ổ khi chim bay báo lỗi, lúc bình thường ổ bị mất. Nay ổ vẽ trước chim, chim đậu trên ổ khi không có lỗi.
- **Chim đi săn khi rảnh**: rảnh tay 5 giây thì cứ 5-10 giây chim rời ổ, lượn quanh menu, lao xuống bắt một con sâu (= một lỗi nhỏ), rồi về ổ. Vừa bay vừa nói chuyện trong bong bóng, và câu nói chỉ là hình vẽ, không chặn phím. Không chạy khi đang báo lỗi, chat, hộp thoại hoặc bàn phím ảo. Logic (đường bay, lịch, câu nói) nằm trong `src/birdflight.hpp`, kiểm thử ở `tests/bird_hunt_test.cpp` (15 kiểm tra).
- **OTA bớt báo lỗi giả**: máy có chứng chỉ hệ thống không khớp sẽ tự thử `assets/cacert.pem` (kiểm tra chứng chỉ đầy đủ như cũ). Trước đây mỗi lần như vậy đều ghi lỗi curl (rc=60) vào `ota.log` dù tải đã thành công, làm báo cáo lỗi bị nhiễu. Nay chỉ ghi chi tiết lỗi khi tải thất bại hẳn.

## v1.8.1
Số phiên bản **1.8.1** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Chim AThu báo lỗi**: app lỗi/crash thì chim rời ổ, bay vòng số 8 quanh ổ rồi đậu cạnh ổ và **nói lỗi** trong bong bóng thoại (chữ chạy, chim nhép miệng bằng sprite mới `assets/bird/bird_talk.png`, dấu ! đỏ, thanh đếm ngược tự đóng). Ổ chim vẽ trống trong lúc chim bay đi.
  - Nguồn báo: (1) app thoát lỗi ngay lúc đó (`describeExit` trong `src/birdflight.hpp`: SIGSEGV, SIGKILL = hết RAM, SIGABRT, SIGBUS, SIGILL, SIGFPE, mã 126/127, thoát mã lỗi trong 5 giây đầu; mã 128+N của `sh` hiểu là tín hiệu N; SIGTERM/SIGINT là bạn tự tắt nên không báo); (2) lỗi mức E do Tổng quản quét được, đọc từ `.guard/alert.tsv` (tối đa 3 dòng, `guard.sh` ghi sau mỗi báo cáo mới, `ack` xóa). Mỗi lỗi mới chỉ báo một lần; lỗi của app vừa thoát không báo lặp trong 30 giây.
  - Điều khiển khi bong bóng hiện: **A** mở báo cáo, **X** hỏi AI giải thích (câu trả lời hiện trong bong bóng, tối đa 420 ký tự), **B** đóng. Tối đa 3 lỗi xếp hàng. Mở chat thì bong bóng tự tắt.
  - Cài đặt → Giao diện: **Chim báo lỗi** (bật/tắt, lưu `bird_alert` trong `settings.conf`) và **Thử chim báo lỗi**. Tắt thì chỉ còn thông báo chữ như v1.8.0.
  - Không thêm hàm SDL mới (chỉ `SDL_RenderCopyEx`, `SDL_RenderDrawLine` đã có trong `build/sdl_symbols.txt`); không dùng `SDL_RenderCopyExF` (cần SDL 2.0.10) hay `SDL_RenderGeometry`, để chạy được trên SDL2 cũ của firmware.
- Kiểm thử mới `tests/bird_alert_test.cpp` (29 kiểm tra: đường bay liên tục và nằm trong màn hình, chữ chạy không cắt giữa ký tự UTF-8, mô tả lỗi app) và `tests/guard_test.sh` thêm 6 kiểm tra `alert.tsv`. CI chạy cả hai; `tools/check_release.sh` kiểm tra thêm `src/birdflight.hpp` và `bird_talk.png`.
- Đã dựng native bằng SDL2 (bộ vẽ phần mềm) và chụp ảnh các khung hình chim bay + bong bóng. Chưa thử trên máy TrimUI thật: cần xem tốc độ khung hình khi chim bay và độ vừa của bong bóng trên màn Brick.

## v1.8.0
Số phiên bản **1.8.0** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Nghe nhạc chạy nền, điều khiển ngay trên Dashboard**:
  - Thẻ Nghe nhạc nhận **focus D-pad** (vòng sáng) khi chưa chọn thẻ app; Lên từ hàng thẻ app đầu tiên là quay về thẻ nhạc.
  - **A trên thẻ nhạc = phát/dừng ngay, không vào app**: đang phát thì tạm dừng, đang tạm dừng thì phát tiếp, chưa chạy thì tự bật trình phát nền và phát bài gần nhất từ đúng vị trí. **X** vẫn phát/dừng, **Trái/Phải** bài trước/sau. **R3** mở app Nghe nhạc.
  - **Thoát app Nghe nhạc thì nhạc vẫn chạy nền** (`Relax/Music/launch.sh bg`: mpv không cửa sổ + `ui.py --daemon`), thẻ Dashboard tiếp tục hiện bài, thanh tiến trình và EQ. Mở lại app thì app tiếp quản và phát tiếp đúng bài/vị trí. Khi bàn giao nhạc có thể ngắt khoảng 1-3 giây.
  - Thẻ chỉ hiện bài khi trình phát còn sống (`data/player.pid`), không còn hiện bài cũ sau khi app tắt/chết. Trạng thái lưu ở `data/last.json`.
  - EQ nhảy trên thẻ vẫn là hiệu ứng vẽ sẵn theo trạng thái phát/dừng (chưa đọc mức âm thanh thật); LED sóng thật của mpv vẫn chỉ hiện trong màn hình app Nghe nhạc.
  - Kiểm thử mới `tests/music_bg_test.py` (20 kiểm tra) và `tests/music_bg_sh_test.sh` (8 kiểm tra). Chưa thử trên máy thật: cần thử trên Brick việc phát nền, tiếp quản khi mở lại app và âm thanh khi mở game.

- **Chim AThu** (hình theo ảnh bạn chọn) nằm giữa thanh trên cùng, có tâm trạng: **vui** (nháy mắt, nhún nhẹ), **buồn** (có lỗi cần xem, kèm chấm đỏ), **chán** (90 giây không bấm gì, ngủ gật "zZ"), **đang nghĩ** (chờ AI trả lời). Sprite ở `assets/bird/`.
- **Bấm chim để chat với AI**: ở hàng trên cùng của tab, bấm **Lên** để chọn chim rồi **A**; hoặc **SELECT** (tab Dashboard, Chẩn đoán, Công cụ, Thư giãn). Gõ bằng bàn phím ảo (gõ không dấu cũng được) hoặc bấm câu hỏi nhanh. Chat nhớ lịch sử, **Y** xóa, **B** đóng. Cần `guard.conf` (xem `guard.conf.example`).
- **Tổng quản** (`scripts/guard.sh`): quét nền (10 giây sau khi mở, rồi mỗi 10 phút, và ngay sau khi một app thoát) các lỗi: app/game thoát lỗi hoặc crash (ghi `.guard/events.log`), lỗi trong log của app (Traceback, FATAL, ERROR...), hệ thống (hết RAM, đầy thẻ, quá nhiệt) và app cài sai (thiếu launch script). Ghi `BaoCaoLoi_<ngày>_<giờ>.txt`, chỉ tạo file mới khi danh sách lỗi thay đổi, giữ 5 file mới nhất.
- **Thẻ Tổng quản** trên Dashboard (thẻ đầu tiên, cùng cấp thẻ app): số lỗi/cảnh báo và **tên file báo cáo**. **A** mở báo cáo; trong báo cáo: **X** hỏi AI giải thích cách sửa, **Y** đánh dấu đã xem (chỉ báo lỗi mới).
- OTA không ghi đè `guard.conf` và thư mục `.guard`.
- Kiểm thử mới `tests/guard_test.sh` (29 kiểm tra, gồm máy chủ AI giả). Chưa thử trên máy thật.

## v1.7.3
Số phiên bản **1.7.3** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Dashboard cuộn được là mặc định** (không cần file `dashboard.layout`): thẻ Nghe nhạc lớn, thẻ hệ thống, rồi một thẻ cho mọi app (tăng tối đa từ 24 lên 36). Lên/Xuống cuộn, kéo xuống hết cỡ để chọn thẻ, A mở app, B về đầu. Ai đã có `dashboard.layout` thì giữ nguyên bố cục cũ (thêm dòng `auto` để dùng chế độ cuộn).
- **Bỏ đĩa quay** ở thẻ Nghe nhạc: nay là ảnh bìa vuông tĩnh (hoặc ô màu theo bài kèm chữ cái đầu khi không có ảnh). Không còn tính góc xoay mỗi khung hình nên nhẹ CPU hơn.
- Kiểm thử lại toàn bộ; đã dựng native bằng SDL2 và chụp ảnh Dashboard kiểm tra. Chưa thử trên máy thật.

## v1.7.2
Số phiên bản **1.7.2** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

**Sửa lỗi build CI:** `UI::drawMusicCard` được khai báo và gọi (dòng `music ... big`) nhưng chưa có định nghĩa, nên bước link báo `undefined symbol`. Đã viết đầy đủ. Danh sách stub `build/sdl_symbols.txt` bổ sung `SDL_RenderCopyEx`, `SDL_RenderDrawPoints`, `SDL_RenderSetClipRect`. Đã build thật bằng Zig (ELF AArch64, glibc 2.27) và biên dịch/chạy native với SDL2 để chụp ảnh kiểm tra.

**Gộp nốt từ nhánh 1.6.6:**
- **Thẻ Nghe nhạc lớn** (`drawMusicCard`): đĩa than quay có ảnh bìa, màu thẻ theo bài, EQ nhảy, thanh tiến trình mượt, nút Trước/Phát-Dừng/Sau. Co giãn theo khung (khuyến nghị cao 268, tối thiểu ~160). Trái/Phải trên Dashboard = bài trước/sau.
- **Chế độ ô tự động**: thêm dòng `auto` vào `dashboard.layout` để Dashboard cuộn được (thẻ nhạc lớn, thẻ hệ thống, rồi một thẻ cho mọi app, tối đa 24, ★ lên trước, widget sống qua `widget.txt`). Mặc định không đổi; khi có `auto` các dòng `music`/`app` khác bị bỏ qua.
- **App Nghe nhạc ghi ảnh bìa cho widget**: `data/cover.img` (ảnh nhúng ID3/FLAC/M4A, ảnh rời, hoặc ảnh tải về của YouTube/Archive); `now.txt` thêm dòng 6 là dấu hiệu ảnh. Nhận lệnh `next`/`prev` từ Dashboard. JPEG progressive không giải mã được thì giữ đĩa mặc định.
- **Lời bài hát từ lrclib.net** khi không có file `.lrc` cạnh bài; lưu vào `data/lyrics`, mỗi bài chỉ thử một lần. Tắt ở Cài đặt → "Tải lời từ mạng" (mặc định bật; gửi tên bài + ca sĩ tới lrclib.net).
- **LED bằng mpv** (nhảy theo âm thanh thật) là tùy chọn "Công cụ vẽ LED" (mặc định vẫn là Python). Chỉ áp dụng kiểu Sóng/Cột; Vòng/Mưa luôn do Python vẽ. Màu và mật độ dùng chung cài đặt LED (mpv: Thưa 32×24, Vừa 64×48, Dày 128×96).
- Chuỗi i18n của Dashboard.

**Sửa lỗi khác:** `tests/music_ui_test.py` ghi đè `Relax/Music/data/now.txt` thật, làm bản đóng gói có "bài ma" Mưa – Đen Vâu trên widget; test nay ghi vào thư mục tạm, `now.txt` mẫu về trạng thái `none`.

**Kiểm thử:** `music_core` 78/78, `music_player` 39/39, `music_ui` 96/96, `music_merge` mới (kể cả chạy bộ lọc lavfi bằng ffmpeg), `i18n`, `dash_layout_test.cpp`.
**Chưa thử trên máy thật:** tốc độ vẽ đĩa quay/Dashboard cuộn trên Brick, LED mpv với mpv thật của máy, lrclib qua mạng thật, ảnh bìa YouTube/Archive qua mạng thật.

## v1.7.1
Số phiên bản **1.7.1** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Nền LED Nghe nhạc có nhiều lựa chọn** (chỉnh trong Cài đặt → Hiển thị):
  - **Kiểu LED:** Sóng (mặc định, như 1.7.0), Cột (cột cao thấp theo nhịp, từ dưới lên), Vòng (vòng tròn lan ra theo nhịp), Mưa (các hạt chạy xuống).
  - **Màu LED:** Xanh (mặc định), Lửa, Tím, Trắng.
  - **Mật độ LED:** Thưa, Vừa (mặc định), Dày.
- Cài đặt không hợp lệ được đưa về mặc định. Tạm dừng thì nhịp LED thấp hơn.
- Kiểm thử: lõi nhạc 78/78; giao diện 96/96, gồm việc vẽ cả 4 kiểu × 4 màu × 3 mật độ không lỗi. Đã render 4 kiểu và xem ảnh.
- Chưa thử trên máy: tốc độ vẽ kiểu Vòng và Mưa (số chấm cao hơn kiểu Sóng ở mật độ Dày).

## v1.7.0
Số phiên bản **1.7.0** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

Đây là bản gộp đầy đủ nhánh phát triển 1.6.6 vào nhánh 1.6.x. Các quyết định thiết kế (chọn một hướng cho mỗi điểm xung đột):

**Đã gộp (có kiểm thử):**
- Ảnh bìa nhúng trong file: ID3 (mp3), FLAC PICTURE, M4A `covr`. Thứ tự ưu tiên: file ảnh rời (cùng tên, thư mục `covers`, `cover/folder/front/album`), rồi ảnh nhúng.
- Lời bài hát đồng bộ LRC: đọc file `.lrc` cạnh bài (tối đa 512 KB), hiện đúng câu đang hát ở màn "Đang phát". Có thể bật/tắt bằng START hoặc cài đặt "Lời bài hát".
- Kiểu hiển thị "Đang phát": LED (mặc định), đĩa, ảnh bìa lớn. Đổi bằng R1 hoặc cài đặt "Kiểu hiển thị".
- Xóa bài khỏi playlist (L1 khi đang xem playlist) và xóa playlist (R1 ở danh sách playlist).
- Chỉ số dòng lời (`lyric_index`) và cài đặt mới `view`, `lyrics` có kiểm tra giá trị.

**Quyết định không gộp:**
- **LED bằng mpv (`lavfi`)** của nhánh 1.6.6: giữ LED vẽ bằng Python. Lý do: chưa kiểm chứng được trên máy, và cách mpv tốn thêm bước tạo mặt nạ/gradient vào `/tmp`. LED Python đã có kiểm thử render.
- **Dashboard dạng ô** (`drawDashTiles`, `rebuildDashTiles`): giữ mô hình bố cục `dashboard.layout` của nhánh hiện tại, vì các widget ứng dụng và widget nhạc (kể cả chế độ `big`) đã dựa trên mô hình này. Hai mô hình không dùng chung được nên không gộp.
- **Lấy lời từ lrclib** (`lyrics_from_lrclib`, `fetch_lyrics`): cần mạng trên máy, chưa kiểm chứng. Chỉ đọc file `.lrc` cạnh bài.
- **Bộ test viz của nhánh 1.6.6** (`music_visual_test.py`): kiểm thử cho LED mpv, không áp dụng cho LED Python.
- **Chuỗi i18n dashboard** của nhánh 1.6.6: thuộc Dashboard dạng ô, không gộp.

**Sửa lỗi trong quá trình gộp:** các hàm bị bỏ sót khi chép (`_LRC_TS`, `lyric_index`, `remove_from_playlist`) được phát hiện bằng kiểm tra tên chưa định nghĩa và test; đọc `.lrc` không giới hạn kích thước được giới hạn lại.

**Kiểm thử:** `music_core_test` 71/71, `music_ui_test` 93/93, `music_player_test` 39/39, toàn bộ bộ test khác đều đạt; kiểm tra tên chưa định nghĩa 0 lỗi; gói không chứa file bị cấm.

## v1.6.13
Số phiên bản **1.6.13** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

**Gộp từ nhánh 1.6.6 (phần lõi, có kiểm thử):**
- Ảnh bìa nhúng trong file: đọc ảnh ID3 (mp3), FLAC PICTURE và M4A `covr`. Hàm `cover_bytes` ưu tiên file ảnh rời (cùng tên, thư mục `covers`, `cover/folder/front/album`), rồi mới đến ảnh nhúng.
- Lời bài hát: phân tích LRC (`parse_lrc`, `parse_lyrics`, `lyric_index`, `local_lyrics`), đọc tối đa 512 KB.
- Xóa bài khỏi playlist (`remove_from_playlist`) và xóa playlist (`remove_playlist`).
- Kiểm tra an toàn: tag ID3 quá 16 MB bị bỏ qua; atom MP4 kích thước 0 hoặc nhỏ hơn 8 không làm treo.
- Kiểm thử: `music_core_test` 64/64.

**Sửa lỗi trong quá trình gộp:**
- Thiếu hằng `_LRC_TS` và hàm `remove_from_playlist` khi chép; phát hiện nhờ kiểm tra tên chưa định nghĩa và test.
- `widget_status` lệch spec và tạo thư mục rác (đã sửa ở 1.6.12).

**Chưa gộp (cần quyết định thiết kế):**
- Giao diện Nghe nhạc của nhánh 1.6.6 (màn hình lời bài hát, chế độ hiển thị đĩa/LED/sóng/ảnh bìa, cài đặt `view`, `lyrics`, `cover_mode`, `led_palette`, `led_density`, và xóa bài trong playlist từ giao diện).
- LED bằng mpv (`lavfi`) của nhánh 1.6.6. Bản hiện tại vẽ LED bằng Python.
- Dashboard dạng ô của nhánh 1.6.6 (`drawDashTiles`, `rebuildDashTiles`). Bản hiện tại dùng `dashboard.layout`.
- Lấy lời bài hát từ lrclib (`lyrics_from_lrclib`, `fetch_lyrics`), cần phần mạng trong `music_archive`.

Số phiên bản 1.7.0 để dành cho bản gộp đầy đủ.

## v1.6.12
Số phiên bản **1.6.12** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Sửa lỗi lệch spec widget**: `widget_status.py` trước đây ghi 3 dòng văn bản ở thư mục gốc app. Nay ghi đúng spec: `<app>/data/widget.txt`, dạng `key=value` (`title=`, `sub=`, `value=`, `progress=pos/tổng`, `ts=`). TikTok và Giải trí dùng định dạng mới.
- **Widget app đọc key=value** (C++): hiện tên, `sub`, `value`, và thanh tiến trình khi có `progress=`. Không có file thì hiện trạng thái ẩn/hiện như cũ.
- **Không tạo thư mục rác** khi ghi trạng thái cho app không tồn tại.
- Kiểm thử: `widget_status_test` 10/10; `widget_kv_test` (C++) 6/6, đã đưa vào CI cùng `dash_layout_test`.

## Ghi chú gộp v1.6.6 (chưa gộp)
Bản `OneAll_v1_6_6.zip` là một nhánh phát triển khác, không phải bản cũ đơn thuần. Chưa gộp vì hai nhánh khác thiết kế ở các điểm cốt lõi:
- **Nghe nhạc**: nhánh 1.6.6 có LED tính bằng mpv (`lavfi`), các chế độ đĩa/LED/sóng/ảnh bìa, lời bài hát (LRC từ lrclib), ảnh bìa nhúng trong ID3/FLAC/M4A, xóa bài khỏi playlist. Bản hiện tại có LED vẽ bằng Python, ảnh bìa cạnh file, và thư mục `covers`. Hai hướng bổ sung được cho nhau nhưng cần quyết định chọn hướng nào cho LED.
- **Cài đặt Nghe nhạc**: hai schema khác nhau (`view`, `lyrics`, `cover_mode`, `led_palette`, `led_density` chỉ có ở 1.6.6).
- **Dashboard**: nhánh 1.6.6 có Dashboard dạng ô (`drawDashTiles`, `rebuildDashTiles`); bản hiện tại có khung widget đọc `dashboard.layout`. Phải chọn một mô hình.
- **Widget**: nhánh 1.6.6 đã ghi `data/widget.txt` đúng spec; bản này nay cũng đã ghi đúng spec.
- Bản 1.6.6 có lỗi kiểm tra phát hành: dòng đầu `README.md` không ghi phiên bản.

Vì vậy chưa đặt tên 1.7.0. Đề nghị: bạn chọn hướng cho LED, ảnh bìa, và Dashboard; khi đó mình gộp và phát hành 1.7.0.

## v1.6.11
Số phiên bản **1.6.11** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Dashboard – thẻ nhạc lớn kiểu đĩa than** (`music <x> <y> <w> <h> big`, khuyên cao ≥ 220): đĩa than vẽ bằng các hình tròn lồng nhau, nhãn đĩa đổi màu khi tạm dừng, tên bài và ca sĩ, thanh tiến trình, thời gian, nút lùi/phát/tiến. Chỉ dùng `panel` và `text` đã có. Mã kiểm tra cú pháp với khai báo giả; chưa build SDL, chưa xem trên máy.
- **Kiểm tra bộ phân tích bố cục**: thêm kiểm thử cờ `big` (`dash_layout_test`, 9 trường hợp); CI đã có bước biên dịch và chạy test này bằng g++ thật.
- **Rà soát v1.6.10** (file bạn gửi giống hệt bản đang giữ): toàn bộ test Python và shell đều đạt; kiểm tra tên chưa định nghĩa (symtable) không tìm thấy lỗi.
- **Chưa làm theo ảnh tham khảo**: bố cục Dashboard đầy đủ (các thẻ RAM, pin/nhiệt, lưu trữ, RAM ảo, lưới ứng dụng 3 cột, khung chọn widget, thanh gợi ý). Đây là viết lại màn Dashboard, cần thử trên máy trước khi làm tiếp.

## v1.6.10
Số phiên bản **1.6.10** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Nghe nhạc – màn hình đang phát có nền LED**: lưới chấm sáng nhảy theo nhịp (tạm dừng thì nhịp thấp), thời gian ở thanh tiêu đề, tên bài và ca sĩ bên dưới, thanh tiến trình và nút điều khiển ở dưới. Vẽ bằng các chấm tròn có sẵn, không cần ảnh.
- **Ảnh bìa bài hát từ thẻ nhớ**: tìm ảnh `.jpg`/`.jpeg`/`.png` theo thứ tự: cùng tên bài trong cùng thư mục, rồi `<thư mục ảnh bìa>/<tên bài>.jpg`, rồi `cover`/`folder` trong thư mục bài. Thư mục ảnh bìa mặc định là `Music/covers`. Có ảnh thì hiện ở góc màn hình đang phát, không có thì không vẽ khung.
- **Menu "Ảnh bìa bài hát"**: liệt kê từng bài, cho biết đã có ảnh chưa và đặt ảnh vào đâu.
- Kiểm thử: lõi nhạc 46/46 (thứ tự ưu tiên ảnh bìa), giao diện 78/78 (có kiểm tra màn hình LED và màn hình ảnh bìa). Chưa thử trên máy: tốc độ vẽ LED (khoảng 1000 chấm mỗi khung) và ảnh bìa thật (cần pygame trên máy).
- Chưa làm: chọn ảnh bằng trình duyệt tệp trong app (hiện phải chép ảnh vào thẻ bằng máy tính), và album art trên widget Dashboard.

## v1.6.9
Số phiên bản **1.6.9** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Widget app trên Dashboard hiện trạng thái thật của TikTok và Giải trí**: hai app ghi `widget.txt` (3 dòng: tiêu đề, chi tiết, ghi chú) mỗi khi phát video/kênh, qua module chung `Relax/widget_status.py`. Widget app đọc file này: TikTok hiện "Đang xem: video #N / M", Giải trí hiện tên video đang xem. Không có file thì hiện trạng thái ẩn/hiện như cũ.
- Widget app tìm được cả app trong `Relax/` (TikTok, Giải trí, Nghe nhạc), không chỉ trong `Apps/`.
- Sửa lỗi import trong `Relax/GiaiTri/ui.py` (dùng `HERE` trước khi được định nghĩa), phát hiện nhờ test.
- Kiểm thử: `widget_status_test` 7/7; GiaiTri và các bộ test liên quan đều đạt. Phần C++ kiểm tra cú pháp với khai báo giả, chưa build SDL và chưa thử trên máy.
- Chưa làm: album art Nghe nhạc, Dashboard kéo thả, đo khung hình/EQ trên máy, phát hành OTA (cần chữ ký số của bạn).

## v1.6.8
Số phiên bản **1.6.8** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Khung widget Dashboard – bước 1 (chỉ hiển thị)**: bố cục đọc từ `dashboard.layout` cạnh One All, mỗi dòng `music <x> <y> <w> <h>` hoặc `app <thư_mục> <x> <y> <w> <h>`. Không có file thì dùng bố cục mặc định (dải Nghe nhạc như cũ). Tọa độ bị kẹp trong màn hình, cỡ quá nhỏ hoặc dòng sai bị bỏ qua, tối đa 8 widget. File được đọc lại mỗi 2 giây, sửa file là thấy ngay.
- Widget `app` hiện icon, tên và trạng thái ẩn/hiện của app. Chưa có kéo thả, chưa đổi kích thước, chưa nhận nút mới (X và A giữ nguyên).
- Kiểm thử: bộ phân tích bố cục 7/7 (`tests/dash_layout_test.cpp`, chạy tay bằng g++). Mã C++ mới chỉ kiểm tra cú pháp với khai báo giả; chưa build SDL và chưa thử trên máy.
- Mẫu bố cục: `dashboard.layout.example`.

## v1.6.7
Số phiên bản **1.6.7** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Nghe nhạc – Internet Archive không còn lỗi chứng chỉ**: trên mạng có proxy HTTPS tự chèn chứng chỉ, tìm nhạc Internet Archive báo `CERTIFICATE_VERIFY_FAILED` vì `music_archive.py` không dùng `assets/cacert.pem` đi kèm. Nay dùng cùng cách với GiaiTri và ota.sh (vẫn kiểm tra chứng chỉ đầy đủ). Kiểm thử thêm 2 trường hợp.
- Ghi chú (chưa sửa): `ota.sh` in lỗi curl mỗi lần kiểm tra trước khi dùng `cacert.pem`, làm log dài; có thể nhớ chế độ đã chạy được để bỏ bước thử lại.
- Ghi chú: máy báo đang chạy 1.6.5 (`config.json`), nên bản 1.6.6/1.6.7 cần được phát hành lên GitHub thì OTA mới báo cập nhật.

## v1.6.6
Số phiên bản **1.6.6** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Bàn phím tìm kiếm Nghe nhạc sửa lỗi lộn xộn chữ và số**:
  - Bố cục cũ dồn chữ cái và số chung một lưới 10 cột (ví dụ hàng `u v w x y z 0 1 2 3`), các phím điều khiển lẫn vào hàng số. Nay chữ cái (3 hàng), số (1 hàng) và phím điều khiển (CÁCH, XÓA, OK) tách thành hàng riêng.
  - Di chuyển: trước đây kẹp chỉ số theo danh sách phẳng nên xuống hàng ngắn có thể nhảy sang ô sai. Nay di chuyển theo hàng và cột, xuống hàng ngắn thì lấy ô cuối hàng.
  - Chữ hiển thị in hoa; phím cách có nhãn CÁCH thay vì dấu gạch dưới.
  - Ô nhập hiện phần đang gõ (phần cuối), trước đây bị cắt phần cuối nên không thấy chữ vừa gõ.
  - Kiểm thử: mọi phím đều tới được bằng phím hướng, gõ "anh 2" ra đúng chuỗi, XÓA, OK. Đã render và xem ảnh.
- **Chưa làm**: widget cho từng app và Dashboard kéo thả/đổi kích thước.

## v1.6.5
Số phiên bản **1.6.5** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- Gộp các thay đổi của 1.6.4 (Nghe nhạc, widget Dashboard, sửa lỗi biên dịch CI, ẩn app không bị từ chối, lõi lớp hệ thống overlay, báo cáo FW đọc thư mục menu HOME).
- Sửa lỗi kiểm tra gói phát hành trên CI: test lớp hệ thống không còn ghi `sysoverlay.log` vào cây mã nguồn; `.gitignore` chặn thêm `__pycache__`, `*.pyc`, `starts.json`.
- **Nghe nhạc – làm lại giao diện**: nền gradient, danh sách dạng thẻ bo góc với avatar theo nguồn (Thẻ/YouTube/Archive), icon cho menu chính, màn hình đang phát có đĩa nhạc, thanh tiến trình và nút điều khiển bằng hình, cài đặt dạng thẻ có giá trị bên phải. Logic điều hướng không đổi; kiểm thử 40/40, đã render và xem ảnh.
- **Widget Nghe nhạc trên Dashboard làm lại**: thẻ bo góc, avatar tròn (hồng khi phát, xám khi dừng), tên bài và ca sĩ, thời gian, thanh tiến trình cyan, gợi ý X/A. Chỉ dùng các hàm `panel`, `text`, `textWidth` đã có. `now.txt` thêm vị trí và thời lượng (5 dòng). Mã C++ đã kiểm tra cú pháp với khai báo giả; chưa chụp ảnh từ máy thật.
- **Nghe nhạc – giao diện và cài đặt chuyên nghiệp hơn**: màn hình Cài đặt chia nhóm (Phát, Âm thanh, Nguồn nhạc, Thư viện) với công tắc bật/tắt, thanh trượt cho âm lượng và tốc độ, nút chọn kiểu chip cho lặp lại, hẹn giờ và EQ; có cuộn tới mục cuối. Màn hình đang phát có quầng sáng quanh đĩa nhạc. Đã render và xem ảnh từng màn hình.
- **Sửa cài đặt Nghe nhạc**: dòng chip và thanh trượt trước đây không có hành động cho nút A; giá trị hiển thị tính một lần khi mở nên không đổi sau khi bấm. Nay dựng lại danh sách từ trạng thái hiện tại sau mỗi lần đổi, mọi dòng đều đổi được bằng A, trái, phải. Test hồi quy 24 trường hợp.
- **Ẩn app bền qua cập nhật**: One All ghi danh sách app đã ẩn vào `hidden_apps.txt` (tên thư mục). Mỗi lần quét, app trong danh sách mà `config.json` vừa được app cập nhật ghi lại sẽ được ẩn lại; app được bảo vệ bỏ qua; hiện lại thì bỏ khỏi danh sách. Lớp hệ thống Python dùng chung danh sách. Kiểm tra bằng chương trình thử C++ (9/9).
- **Chưa làm**: widget cho từng app và Dashboard kéo thả/đổi kích thước (cần sửa C++ lớn, chưa biên dịch được ở môi trường này).
- Chưa vẽ overlay hệ thống và chưa làm nút HOME; xem các mục ghi chú trong 1.6.4.
- Chưa thử trên máy thật.

## v1.6.4
Số phiên bản **1.6.4** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Nghe nhạc (mục Thư giãn)** – app mới `Relax/Music/`, chạy bằng mpv, dùng chung runtime và module của GiaiTri:
  - Màn hình: menu, Thư viện trong thẻ, Tìm bài hát (bàn phím tay cầm), Nhạc Việt mới nhất theo thể loại, Yêu thích, Playlist (tạo, thêm bài), Đang phát, Cài đặt.
  - Phát: hàng đợi, lặp lại tắt/tất cả/một bài, ngẫu nhiên, bài trước/sau, tạm dừng, tự sang bài khi hết, giữ nút để lặp.
  - Cài đặt (lưu `data/settings.json`): lặp lại, ngẫu nhiên, hẹn giờ tắt, âm lượng, tốc độ 0.5–2x, EQ preset, bật/tắt từng nguồn online.
  - Nguồn: thẻ SD (`Music/`), YouTube (có khóa API thì sắp xếp theo ngày), Internet Archive (lấy file mp3 qua metadata).
  - Thư giãn hiển thị tên "Nghe nhạc" (`src/ui_extra.cpp`).
- **Widget trên Dashboard**: dải dưới các thẻ hiện bài đang phát/tạm dừng; X phát/dừng, A mở Nghe nhạc. Hai bên trao đổi qua file text đơn giản: `Relax/Music/data/now.txt` (app Nghe nhạc ghi) và `control.txt` (Dashboard ghi, app đọc rồi xóa). Khi thoát app, trạng thái được xóa.
- **Sửa khi rà soát** (đều có test):
  - Giữ nút để di chuyển không lặp (`pad.repeats()` trả về `rep`, trước đây bị bỏ qua).
  - Bài Internet Archive không phát được vì không có URL: nay lấy URL mp3 qua metadata khi phát.
  - Tham số `order=date` của YouTube bị truyền nhầm vào `timeout`.
  - `ui.py` của Nghe nhạc bị nạp nhầm thành `ui.py` của GiaiTri do thứ tự `sys.path`.
  - Muc EQ "tự chỉnh" hiển thị nhưng không chỉnh được: đã bỏ khỏi vòng chọn.
  - Mpv không kết nối được bị bỏ qua: nay thoát với mã 3.
  - Ghi trạng thái ra SD chỉ khi có thay đổi; vẽ lại màn hình tối đa 5 lần/giây.
- **Sửa lỗi biên dịch CI (Build ARM64)**: các hàm widget trong `src/ui_extra.cpp` nằm ngoài `namespace oneall`; nay nằm đúng trong namespace.
- **Ẩn app không được nữa bị từ chối**: khi thư mục app có cả `config.json` và `config.json.oneall_hidden` (ví dụ app được cài/cập nhật lại sau lần ẩn trước), trước đây báo "Đích ẩn đã tồn tại" và app vẫn hiện. Nay file ẩn cũ được đổi tên thành `config.json.oneall_hidden.bak` (không xóa), rồi app mới được ẩn. Đã kiểm tra bằng chương trình thử với app giả.
- **Lớp hệ thống (overlay) – phần lõi, chưa vẽ lên màn hình**: `sysoverlay/core.py` (đọc sự kiện tay cầm joydev, nhận tổ hợp Select + Start giữ 600 ms, menu Ẩn/hiện app và Mở One All, chống vòng lặp crash: quá 3 lần khởi động trong 10 phút thì tự tắt), `sysoverlay/daemon.py` (vòng lặp nền). Chỉ chạy khi có file `sysoverlay/enabled`; file `sysoverlay/disable` tắt ngay. Renderer hiện là `NullRenderer` (chỉ ghi log). Kiểm thử `tests/sysoverlay_test.py` 46/46 (đã vào CI).
  - Chưa làm: vẽ overlay lên màn hình firmware, tự khởi động cùng máy, và kiểm tra việc trùng Select + Start với RetroHub. Mỗi việc cần thử trên máy.
- **Báo cáo FW**: in nội dung các file văn bản trong `/usr/trimui/osd` và `scene` (menu HOME của firmware, `trimui_osdd`) để chuẩn bị làm nút HOME cho One All. File nhị phân và file trên 8 KB chỉ ghi tên và kích thước.
- **Nút HOME (chưa làm)**: menu HOME là `trimui_osdd` của firmware, RetroHub sửa bố cục của nó rồi khởi động lại. One All cần định dạng bố cục trước khi sửa, và sẽ sao lưu bản gốc để khôi phục.
- **Kiểm thử**: `music_core_test` 39, `music_player_test` 37, `music_ui_test` 40 (mpv giả, render ra ảnh; có cả đường tìm online và lệnh widget). Đã vào CI. Mã C++ mới chỉ kiểm tra cú pháp với khai báo giả, phép build thật chạy trong GitHub Actions.
- **Chưa thử trên máy thật.** Cần kiểm chứng: vẽ chữ trên overlay, phát YouTube qua relay, Internet Archive, EQ trên đầu ra thật, và widget trên Dashboard.

## v1.6.3
Số phiên bản **1.6.3** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **Intro TikTok và Giải trí – sửa chữ bị khối đặc**: trên máy thật, chữ vẽ bằng font lúc chạy hiện thành khối trắng/hồng. Nay tiêu đề "TikTok", "Giải trí" và phụ đề "By Cau2abc - Trimui Brick Pro" được render sẵn thành ảnh PNG trong suốt (`assets/`), chỉ vẽ ảnh và nhân màu. Icon, thanh sóng và thanh tiến trình giữ nguyên.
- Test: Giải trí 52, Fix FW 83, i18n đạt. Đã render khung hình intro offline để kiểm tra bố cục; chưa thử trên máy thật.
- **Đang phát triển – Nghe nhạc (Thư giãn)**: mới có lõi logic `Relax/Music/music_core.py` (quét nhạc trong thẻ, tìm không dấu, yêu thích/playlist, cài đặt có kiểm tra, hẹn giờ tắt, EQ cho mpv, truy vấn nhạc Việt mới nhất theo thể loại), kiểm thử `tests/music_core_test.py` 39/39. Chưa có giao diện, chưa phát nhạc, chưa có widget Dashboard.

## v1.6.2
Số phiên bản **1.6.2** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`, `README.md`.

- **TikTok Lite – logo mở đầu**: giữ logo TikTok gốc; phụ đề "By Cau2abc - Trimui Brick Pro" vẽ trên canvas (không đậm, cỡ 34).
- **Giải trí – intro**: icon Giải trí tách màu, tiêu đề tách màu, thanh tiến trình, phụ đề; đã bỏ thanh sóng; không còn dòng OSD.
- **TikTok Lite – không chặn chờ Wi-Fi**: launch.sh bật Wi-Fi ở nền, intro hiện ngay; `api.wait_net()` chờ mạng trước khi tải feed. Video vẫn cần mạng.
- **Sửa backend PIL** (Giải trí): giữ kênh alpha khi tải và dán ảnh.
- **TikTok Lite – thông báo (toast)** dùng OSD của mpv thay vì chữ vẽ trên overlay: tránh lỗi ô trắng/xám.
- **TikTok Lite – hiện ngay video đã lưu**: nếu có cache feed "Dành cho bạn" còn tươi (≤ 2 giờ, vì URL video có hạn), hiện ngay khi mở; feed mới tải ở nền và bổ sung.
- Test: Giải trí 52, Fix FW 83, i18n đạt. Chưa kiểm chứng trên máy thật cho phần intro, chờ mạng, toast và cache.
- Chẩn đoán: log lỗi nền của TikTok nay có traceback đầy đủ; Giải trí ghi log bắt đầu/kết thúc intro và traceback nếu intro lỗi.

## v1.6.1
Số phiên bản **1.6.1** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **Sửa lỗi nghiêm trọng**: khi One All nằm ở `Tools/<máy>/OneAll.pak` (NextUI/MinUI), Fix FW từng ghi đè `launch.sh` thật bằng đoạn tự gọi chính nó, khiến app không mở được. Nay không ghi đè khi One All là chính pak đó.
- **Tự nhận diện mỗi lần mở**: `launch.sh` gọi `fw.sh auto`. Lần đầu, khi đổi firmware/thẻ SD, hoặc khi thiếu file (config.json, quyền chạy, CRLF) thì tự Fix FW; còn lại chỉ so dấu vân tay. `install.sh` cũng chạy bước này.
- **Dấu nhận diện**: NextUI (`.system/<máy>`, `Tools/<máy>/X.pak`, biến `PLATFORM`/`SDCARD_PATH` do NextUI xuất); SpruceOS (`App/` đi cùng `.config/` hoặc `Themes/`); CrossMix (`/usr/trimui/crossmix-version.txt`, thấy trên máy thật). Nền máy nhận thêm `tg3040`, `h700`, `my355`.
- **Stock OS Mix**: chưa có dấu xác minh. Nhận diện theo tên chỉ để hiển thị và được ghi rõ là chưa xác minh; cách chạy giống Stock.
- **Tab Ứng dụng quét app `.pak`** của NextUI/MinUI (`Tools/<máy>/*.pak` có `launch.sh`). Ẩn/khôi phục không áp dụng cho pak.
- **Báo cáo FW**: in thêm nội dung `crossmix-version.txt`, `version`, `features.json`, và danh sách/nội dung các thư mục giao diện `osd`, `scene`, `fnkeys`, `apps` trong `/usr/trimui` (để tìm nơi định nghĩa menu nhanh).
- **Thiết bị không phải glibc** (TinaLinux/OpenWrt, không có `getconf`): đổi cảnh báo glibc thành thông tin.
- **Giải trí → Phim Free → tìm YouTube**: bỏ giới hạn 24 video. Cuộn xuống là tải trang kế tiếp (YouTube Data API `pageToken` khi có khóa, hoặc Innertube `continuation` khi không có khóa), lọc video trùng, dừng khi YouTube hết kết quả. Lưu ý: YouTube Data API tự giới hạn khoảng 500 kết quả mỗi lượt tìm; mỗi trang tốn hạn mức khóa.
- Test: `tests/fw_test.sh` 83 test; `giaitri_yt_test` 42, `giaitri_ytplay_test` 51.
- **TikTok Lite**: ghi thời gian lô video đầu vào log (`boot: lô video đầu sau …s`).
- **TikTok Lite – logo mở đầu**: giữ logo TikTok gốc (nốt nhạc + chữ TikTok tách màu, thanh sóng, thanh tiến trình); bỏ chữ nhỏ trên overlay (từng hiện thành ô trắng/xám); phụ đề "By Cau2abc - Trimui Brick Pro" vẽ trên canvas (không đậm, cỡ 34).
- **Giải trí – intro mở đầu giống TikTok**: logo icon Giải trí tách màu (hồng/xanh), tiêu đề "Giải trí" tách màu, thanh tiến trình (đã bỏ thanh equaliser theo yêu cầu), phụ đề "By Cau2abc - Trimui Brick Pro" bằng OSD mpv; chạy 5 giây trước khi vào màn hình chính.
- **Sửa backend PIL**: icon PNG trong suốt không còn ra nền đen (giữ kênh alpha khi tải ảnh và dán ảnh).
- **TikTok Lite – không chặn chờ Wi-Fi**: launch.sh bật Wi-Fi ở nền, intro hiện ngay; `api.wait_net()` chờ mạng (đọc `/proc/net/route`) trước khi tải feed. Video vẫn cần có mạng.
- **Giải trí – intro**: phụ đề vẽ trên canvas, dòng OSD đã bỏ.
- Nguyên nhân tải chậm theo log: chưa có Wi-Fi lúc mở nên TikTok chờ `wifi.sh` (18s) trước khi hiện giao diện.
- **Chưa kiểm chứng trên máy thật** cho bản build này; cần build qua GitHub Actions để có binary 1.6.1.

## v1.6.0
Số phiên bản **1.6.0** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **Fix FW** (mới `scripts/fw.sh`, thuần shell): nhận diện TrimUI Stock, CrossMix-OS, Stock OS Mix, MixOS, NextUI, MinUI, SpruceOS; lệnh `detect | env | check | fix | report | ladder | confirm | giveup`.
- Tab Công cụ thêm 4 mục: nhận diện firmware, kiểm tra khớp firmware, **Fix FW**, báo cáo FW đầy đủ (`tools.sh fwdetect|fwcheck|fwfix|fwreport`).
- `launch.sh`: thẻ SD (`ONEALL_SD`) và thư mục app (`ONEALL_APPS_ROOT`) suy ra từ vị trí One All thay vì cố định `/mnt/SDCARD/Apps` (SpruceOS dùng `App/`, NextUI dùng `Tools/<máy>/OneAll.pak`); nạp hồ sơ `.fw/env.sh` (thư viện thêm, cách vẽ đã thử ổn).
- **Tự sửa khi One All thoát lỗi trong 6 giây đầu**: lần 1 Fix FW, lần 2 `SDL_RENDER_DRIVER=software`; chạy ổn thì lưu cấu hình, vẫn lỗi thì ghi `oneall_fw_report.txt` và dừng (tối đa 2 lần thử, không lặp vô hạn). Lệnh phụ (`--version`...) và thoát rc=0 không kích hoạt.
- `ONE_ALL_RESTORE` ("Khôi phục + Fix FW") chạy thêm Fix FW + kiểm tra cho One All, không cần One All khởi động được.
- Test: `tests/fw_test.sh` (61 test, thẻ SD giả cho từng firmware, vòng tự sửa, báo cáo). Đã thêm vào CI.
- **Tự nhận diện mỗi lần mở**: `launch.sh` gọi `fw.sh auto`. Lần đầu, khi đổi firmware/thẻ SD, hoặc khi thiếu file (config.json, quyền chạy, CRLF) thì tự Fix FW; còn lại chỉ so dấu vân tay, gần như không tốn thời gian. `install.sh` cũng chạy bước này.
- **Dấu nhận diện đối chiếu tài liệu công khai**: NextUI (`.system/<máy>`, `Tools/<máy>/X.pak`, biến `PLATFORM` và `SDCARD_PATH` mà NextUI xuất cho pak, mạnh nhất); SpruceOS (`App/` số ít đi cùng `.config/` hoặc `Themes/`, cộng thư mục `spruce/` nếu có). Nền máy nhận dạng thêm `tg3040`, `h700`, `my355`.
- **Stock OS Mix**: chưa tìm thấy dấu xác nhận trên tài liệu công khai. Nhận diện theo tên/ghi chú chỉ dùng để hiển thị, và báo rõ là CHƯA xác minh; cách chạy giống Stock (Apps/, config.json), nên không phụ thuộc vào việc đoán đúng tên.
- **Sửa lỗi nghiêm trọng**: khi One All nằm ở `Tools/<máy>/OneAll.pak`, Fix FW từng ghi đè `launch.sh` thật bằng một đoạn tự gọi chính nó, khiến app không bao giờ mở được. Nay Fix không ghi đè khi One All đang là chính pak đó.
- **Tab Ứng dụng quét app `.pak` của NextUI/MinUI**: liệt kê `Tools/<máy>/*.pak` có `launch.sh` (trừ chính One All và thư mục ẩn). Ẩn/khôi phục không áp dụng cho pak (chúng không có config.json).
- Test: `tests/fw_test.sh` 80 test (thêm lỗi ghi đè pak, tự nhận diện, SpruceOS không có `spruce/`, NextUI qua biến môi trường, Stock Mix).
- **Chưa kiểm chứng trên máy thật**: cần build lại binary qua GitHub Actions. Nếu một firmware vẫn nhận sai, gửi `oneall_fw_report.txt`.

## v1.5.2
Số phiên bản **1.5.2** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **Xem YouTube ngay trên máy**: tab YouTube của Phim Free (Giải trí), tìm xong bấm **A** là phát bằng mpv. L1/R1 sang video trước/sau trong danh sách kết quả; Trái/Phải tua 10s, L2/R2 tua 60s, A tạm dừng, B thoát (như phim thường).
- **Tìm không cần khóa API**: mã mới `Relax/GiaiTri/ytplay.py` (Innertube `/search`). Có `youtube_key.txt` thì vẫn dùng API chính thức trước; hết hạn mức hoặc khóa sai thì tự chuyển sang tìm không khóa.
- **Lấy link phát**: `ytplay.resolve()` gọi Innertube `/player` lần lượt client ANDROID_VR, ANDROID, IOS; chọn định dạng trộn hình + tiếng có sẵn URL (ưu tiên itag 18, 360p; nếu không có thì độ phân giải cao nhất ≤ 720p). Không dùng yt-dlp / ffmpeg / QuickJS của app YouTube riêng, nên gói OTA vẫn nhỏ.
- **Dự phòng khi YouTube đổi giao thức**: nếu Innertube không ra link, tự dùng `yt-dlp` của app YouTube đã cài sẵn trên máy (tìm ở `/mnt/SDCARD/Apps/youtube/yt-dlp`, `runtime/giaitri/bin/yt-dlp`, RomCloud), kèm `qjs` nếu có. Không đóng gói yt-dlp vào One All. Video đã xóa / riêng tư / giới hạn tuổi / mất mạng thì không thử dự phòng, báo lỗi ngay.
- `relay.py` nhận thêm tham số `ua` để gửi đúng User-Agent của client đã lấy link (chống chèn xuống dòng, giới hạn 200 ký tự).
- Báo lỗi đúng lý do: giới hạn độ tuổi, riêng tư, cần đăng nhập, bị chặn khu vực, đã xóa, chưa phát trực tiếp, mất mạng. Lỗi thì dừng phát, không nhảy sang video khác.
- Log chỉ ghi mã video và client/chất lượng, **không ghi URL luồng hay token**.
- Bỏ màn hình chi tiết "mở link trên điện thoại" của v1.5.0/1.5.1.
- Test: `tests/giaitri_ytplay_test.py` (46 test), `tests/giaitri_yt_test.py` cập nhật (đã bỏ kiểm tra "không phát").
- **Lưu ý**: phần lấy link chưa được thử trên mạng thật (chỉ test giả lập). Nếu cả Innertube lẫn yt-dlp dự phòng đều hỏng, gửi `giaitri_debug.log`.

## v1.5.1
Số phiên bản **1.5.1** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **YouTube kết nối được trên máy thiếu chứng chỉ gốc**: HTTPS có xác minh chứng chỉ, dùng `assets/cacert.pem` đi kèm (cùng cách `ota.sh` xử lý). Không tắt xác minh vì khóa API đi trong URL.
- Lỗi mạng được báo đúng là lỗi kết nối (trước đây có thể bị hiểu là mất WiFi); log ghi loại lỗi kỹ thuật, không ghi khóa.
- Đọc khóa từ file có BOM (Notepad cũ), UTF-16, xuống dòng CRLF. File sai định dạng báo riêng, không nhầm là thiếu file.
- Thông báo màn hình rút ngắn: "Thiếu youtube_key.txt trong thư mục GiaiTri". Tab YouTube có dòng hướng dẫn phím riêng.
- Test: `tests/giaitri_yt_test.py` (39 test).

## v1.5.0
Số phiên bản **1.5.0** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **Tab YouTube (chính thức)**: tìm video bằng YouTube Data API v3, kết quả hiện dạng poster giống Phim Free (ảnh bìa, tên, kênh, năm, nhãn YT). Tối đa 24 video mỗi lần tìm. Lịch sử tìm YouTube lưu riêng (`data/youtube_history.json`).
- Chọn một video: mở màn chi tiết (tên, kênh, ngày đăng, link `youtu.be/...`) để mở trên điện thoại. **Không phát video YouTube trên máy**; không dùng yt-dlp, không lấy luồng video.
- Khóa API đọc từ `/mnt/SDCARD/GiaiTri/youtube_key.txt` (hoặc `data/youtube_key.txt`). Khóa không bao giờ ghi ra log. Thiếu khóa, sai khóa, hết hạn mức đều có thông báo rõ ràng.
- Mã mới: `Relax/GiaiTri/ytapi.py`. Test: `tests/giaitri_yt_test.py`.
- **Lưu ý khi cài**: bản chạy trên máy trước đó có module YouTube dùng yt-dlp (`youtube phat loi`, `runtime/giaitri/bin/yt-dlp-glibc`). Bản 1.5.0 thay thế hoàn toàn; xóa `yt-dlp-glibc` khỏi `runtime/giaitri/bin` nếu còn.

## v1.4.8
Giải trí có ngôn ngữ giao diện. Số phiên bản **1.4.8** ở `VERSION`, `src/common.hpp`, `config.json`, `Relax/GiaiTri/VERSION`.

- **Ngôn ngữ Tiếng Việt / English**: mục **Cài đặt → Ngôn ngữ** (A để đổi). Trên bàn phím ảo có thêm phím cuối ghi tên ngôn ngữ sẽ chuyển sang (chọn bằng D-pad rồi A, hoặc bấm SELECT) để đổi ngay khi đang gõ tìm kiếm. Lựa chọn lưu trong `data/state.json`, mặc định Tiếng Việt.
- Dịch toàn bộ giao diện Giải trí: menu, tiêu đề, gợi ý phím, thông báo, Phim Free, màn phát, màn Thêm kênh và phim. Tên phim và tên kênh lấy từ nguồn nên giữ nguyên.
- Mã mới: `Relax/GiaiTri/lang.py` (chuỗi gốc tiếng Việt, bảng dịch tiếng Anh, hàm `T()`). File này phải có trong gói phát hành.
- Test mới: `tests/giaitri_lang_test.py`.
- **Tìm phim trên Internet Archive chuẩn hơn**: tìm trong tiêu đề, chủ đề và mô tả (như archive.org/search). Từ khóa tiếng Việt được đổi sang tiếng Anh mà kho dùng: hoạt hình → animation/cartoon, kinh dị → horror, hài → comedy, tình cảm → romance, viễn tưởng → science fiction, chiến tranh → war, tài liệu → documentary, phim câm → silent, phim bộ → series... Các nhóm từ được khớp chính xác trước; nếu không có phim nào thì tự động tìm gần đúng và báo "Kết quả gần đúng".
- Cụm chung chung như "phim" hay "phim lẻ" một mình thì duyệt toàn bộ phim của Internet Archive, không còn tìm theo chữ "le".
- **Lịch sử tìm kiếm**: lưu tối đa 20 cầu gần nhất (không trùng, không phân biệt dấu) trong `data/search_history.json`. Mở Tìm phim sẽ thấy màn hình: gõ mới, chọn lại một cầu đã tìm, hoặc xóa lịch sử. Áp dụng cho cả Phim Free và Kênh phim.
- Mã mới: `Relax/GiaiTri/archsearch.py` (dựng truy vấn, dịch từ khóa, lịch sử). Test: `tests/giaitri_search_test.py`.

## v1.4.7
Cập nhật Giải trí (giao diện poster). Số phiên bản **1.4.7** ở `VERSION`, `src/common.hpp` và `config.json`.

- **Kênh TV → Kênh phim**: các mục phim cũ (kênh phim 24/7, phim lẻ, phim bộ, hoạt hình, tài liệu... của Internet Archive) chuyển vào Kênh TV, trong mục mới **Kênh phim**. Hai mục "Phim" và "Phim bộ" của iptv-org cũng chuyển vào đó.
- **Phim Free** (gộp Phim lẻ và Phim bộ) ở màn hình chính, làm lại thành lưới poster 4×2 kiểu PHIM FREE: thanh tab (Yêu thích, Mới cập nhật, Phim lẻ, Phim bộ, Hoạt hình, Tìm kiếm), huy hiệu năm và FREE, tên phim + nguồn trên poster, "Trang x/y". Ảnh tải ngầm, lưu `data/cache/thumbs`.
- Phím: A phát, B thoát, X thích (lưu `data/favs.json`), START tìm, L1/R1 đổi nguồn, L2/R2 sang trang, Y tải lại.
- Thêm nguồn miễn phí: Internet Archive (phim lẻ nổi bật/kinh điển/viễn tưởng-kinh dị/phim câm/phim Việt/tài liệu, phim bộ theo thể loại, hoạt hình), Prelinger, Blender Foundation, Free-TV (kênh). Danh sách M3U của bạn có `tvg-logo` cũng hiện poster.
- **Tìm kiếm trên toàn bộ phim của Internet Archive** (như archive.org/search): khớp tên hoặc chủ đề, cả có dấu lẫn không dấu, bỏ từ chung chung như "phim"; có phân trang và tải thêm khi cuộn; kết quả từ danh sách M3U của bạn nằm đầu. Áp dụng cho cả tab Tìm kiếm của Phim Free và mục Tìm phim trong Kênh phim.
- Cấu hình nguồn poster nằm ở mục `poster` trong `sources.json`. Test mới: `tests/giaitri_poster_test.py`.

## v1.4.6
- Giải trí tách riêng khỏi TikTok: code, font, file tạm (`gt_ov`), cổng 8809, dữ liệu và cache riêng. Runtime python3/mpv/pygame dùng chung với Relax/TikTokLite để gói OTA dưới 40 MB.
- Trang Chẩn đoán: cuộn cố định 7 dòng, bỏ hướng dẫn "Y Zoom" không đúng.
- Trang Thư giãn: D-pad trái/phải/lên/xuống theo lưới 3 cột.
- Giải trí: nguồn kênh TV 12 và phim 9 (iptv-org, Internet Archive, Prelinger, Feature Films); tìm phim quét toàn Internet Archive; lưu cache kết quả khi mạng lỗi.
- Sửa lỗi nạp pygame/Pillow trên máy (`ELF load command address/offset not properly aligned`): thay bằng wheel aarch64 chính thức (pygame 2.6.1, Pillow 10.4.0), cùng phiên bản cũ.
- Giải trí có runtime riêng (python3 CPython 3.11 aarch64, mpv, pygame) trong gói `GiaiTri_runtime.zip` cài riêng, không nằm trong gói OTA. Nếu chưa cài thì dùng runtime của TikTokLite.
- Runtime riêng: Giải trí dùng `One All/runtime/giaitri` (GiaiTri_runtime.zip), TikTok dùng `One All/runtime/tiktok` (TikTok_runtime.zip). Đặt ngoài `Relax/` vì OTA xóa `Relax/` khi cập nhật.
- Gói OTA không còn `Relax/TikTokLite/bin/python3` (lỗi alignment); TikTok dùng runtime riêng, không có thì dùng python của tctmusic như cũ.
- Giải trí: cài đặt **Kiểu hiển thị** (danh sách / lưới) và **Số cột lưới** (2–4), lưu trong state.json; điều hướng trái/phải/lên/xuống theo lưới.
- TikTok: các trang Cài đặt con rộng hơn (540px) để nhãn không bị cắt; có test render `tests/tiktok_settings_render_test.py`.
- Giải trí: tự kiểm tra từng kênh TV khi mở danh sách. Chấm **xanh** = link trả về nội dung phát được, **đỏ** = lỗi (HTTP, trang chặn, rỗng, mất mạng), **xám** = đang kiểm tra. Kết quả lưu `data/probe.json`, hết hạn sau 6 giờ. Tắt được trong Cài đặt → Tự kiểm tra kênh.
- Số phiên bản **1.4.6** ở `VERSION`, `src/common.hpp` và `config.json`.

## v1.4.4
Giải trí: **tìm kiếm phim và kênh**, kèm bài test chạy thật. Số phiên bản **1.4.4** ở `VERSION`, `src/common.hpp` và `config.json`.

- **Tìm phim**: hàng "Tìm phim" đầu mục Phim. Bàn phím ảo trên tay cầm (A nhập, Y xóa, X dấu cách, START tìm, B hủy). Tìm trong danh sách của bạn trước, rồi kho phim Internet Archive (các mục phim lẻ, phim bộ, hoạt hình, viễn tưởng/kinh dị, phim câm, tài liệu). Không phân biệt hoa thường và dấu tiếng Việt. Có "Tải thêm".
- **Tìm kênh**: hàng "Tìm kênh" đầu mục Kênh TV, tìm trong mọi danh sách kênh. Danh sách dài hơn 25 mục có thêm hàng "Tìm trong danh sách này".
- **Bài test mới `tests/giaitri_test.py`** (đã chạy trong workflow): tạo video mp4 và HLS có tiếng bằng ffmpeg, cho đi qua `relay.py`, kiểm tra có hình, có tiếng (không im lặng), tua được (Range), HLS giải mã hết không lỗi; chạy giao diện thật với mpv giả và tay cầm giả: mở kênh, đổi kênh, kênh lỗi tự nhảy, âm lượng, tìm phim, phát phim Internet Archive, tua, dừng, tự sang tập kế, thoát.
- Đã kiểm tra bản FFmpeg đi kèm (libavformat 58): có HLS, MPEG-TS, MP4, MKV, Ogg, AVI; H.264, HEVC, MPEG-4, VP8/VP9, Theora; AAC, MP3, Vorbis, AC-3, FLAC. Tiếng đi qua `--ao=alsa`, giống TikTok.
- Chưa kiểm tra được trên máy thật và với nguồn thật (iptv-org, Internet Archive) vì môi trường build không có mạng tới các nguồn đó.

## v1.4.3
Thêm mục **Giải trí** (xem kênh TV và phim) trong tab Thư giãn, cạnh TikTok. Số phiên bản **1.4.3** ở `VERSION`, `src/common.hpp` và `config.json`.

- **Giải trí** (`Relax/GiaiTri`): trình phát mpv chạy bằng tay cầm. Màn hình chính: Kênh TV, Phim, Thêm kênh và phim của bạn.
- **Kênh TV**: danh sách kênh công khai của iptv-org (Việt Nam, tiếng Việt, tin tức, thể thao, phim, phim bộ, thiếu nhi, hoạt hình, âm nhạc, tài liệu, giải trí). Lên/Xuống hoặc L1/R1 đổi kênh, Trái/Phải chỉnh âm lượng. Kênh lỗi tự nhảy sang kênh kế (tối đa 3 lần).
- **Phim**: phim miễn phí hợp pháp từ Internet Archive (phim lẻ, phim bộ và TV cổ điển, hoạt hình, khoa học viễn tưởng và kinh dị cổ điển, phim câm, tài liệu), có "Tải thêm". Trái/Phải tua 10 giây, L2/R2 tua 60 giây, A dừng/phát, L1/R1 mục trước/sau.
- **Link của bạn**: chép file `.m3u`/`.m3u8` vào `/mnt/SDCARD/GiaiTri/tv` hoặc `/mnt/SDCARD/GiaiTri/phim`, hoặc ghi `Tên | link` vào `Relax/GiaiTri/data/tv_links.txt`, `phim_links.txt`. Danh sách có `group-title` được chia theo nhóm (Phim lẻ, Phim bộ...).
- Cầu nối cục bộ `relay.py` cho mpv không có https, viết lại danh sách HLS (.m3u8). Danh sách tải về được lưu để xem lại khi mất mạng.
- Dùng chung python3, mpv, pygame của TikTok. `data/` của Giải trí được giữ khi cập nhật OTA.
- Chưa thử trên máy thật và chưa thử với nguồn thật (môi trường build không có mạng tới iptv-org / Internet Archive). Nếu lỗi, gửi `/mnt/SDCARD/giaitri_debug.log`.

## v1.4.2
Tab **Thư giãn** riêng, có sẵn **TikTok**. Số phiên bản **1.4.2** ở `VERSION`, `src/common.hpp` và `config.json`.

- **Tab Thư giãn** nằm ngay sau **Công cụ** (Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ, Thư giãn). Mở tab là thấy thẻ **TikTok** (bên trái), bấm A để chạy. L1/R1 đi qua đủ 6 tab.
- **TikTok chạy thẳng từ trong One All** (`Relax/TikTokLite`), đầy đủ chức năng như app TikTok Lite: cài đặt, tìm kiếm, bình luận, tải video, nguồn dự phòng, tải trước video để chuyển nhanh. Không còn chép sang `Apps/`.
- **Bỏ nhóm "Thư giãn" cũ** của v1.4.1: nhóm không còn trong menu X (Nhóm, Lọc nhóm) và `meta.tsv` được dọn.
- **Chuyển từ bản cũ**: lần chạy đầu `scripts/relax.sh` chép `data/` (đã thích, lịch sử, cài đặt) từ `Apps/TikTokLite` cũ sang `Relax/TikTokLite/data`, rồi xóa bản cũ do One All từng cài để không bị trùng. Chỉ xóa thư mục có file `.relax_stamp`.
- **Cập nhật OTA giữ `data/`** của các app trong `Relax/` (trước đây thư mục Relax bị thay nguyên khối).
- TikTokLite 6.6 (`relax-8`): tìm `wifi.sh` của One All đúng ở vị trí mới để tự bật WiFi khi mở.

## v1.4.1
Bản 1.4.1 gồm bốn phần: (1) bản vá TikTokLite, (2) sửa lỗi Tìm kiếm báo HTTP 403, (3) thư viện cho mpv, (4) tab **Thư giãn** riêng. Số phiên bản vẫn là **1.4.1** ở `VERSION`, `src/common.hpp` và `config.json`.
Lưu ý khi phát hành: file `oneall` nằm trong cây mã nguồn là bản cũ (1.2.8). Workflow `.github/workflows/build.yml` build lại bằng Zig và **từ chối đóng gói nếu binary không ghi đúng "One All - v1.4.1"**.

### 4. Tab Thư giãn
- Thanh tab có thêm **Thư giãn**, nằm ngay sau **Công cụ** (Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ, Thư giãn). TikTok và các app nhóm Thư giãn mở từ tab này bằng A.
- Tab Ứng dụng không còn liệt kê app nhóm Thư giãn (muốn xem lại: X > Lọc nhóm > Thư giãn). L1/R1 đi qua đủ 6 tab. Các tab thu hẹp lại để vừa 6 mục.

### 1. Bản vá TikTokLite
- **Nguồn dự phòng**: khi tikwm.com bị chặn (403), tự thử địa chỉ khác (`tikwm.com`) và địa chỉ bạn tự nhập ở Cài đặt > Nguồn video > "Địa chỉ nguồn dự phòng" (hoặc `data/mirror.txt`, mỗi dòng một địa chỉ). Nguồn nào trả lời được sẽ thành nguồn chính.
- **Lý do lỗi bằng tiếng Việt trên màn hình**: "Bị chặn (403)", "Gọi quá nhanh (429)", "Không có mạng", "Quá thời gian chờ"... kèm thông báo khi đang dùng video đã lưu. Log vẫn ghi chi tiết.
- **Lưu nhiều video hơn để xem lại**: Cài đặt > Dữ liệu > "Video lưu để xem lại" 40/100/200 (mặc định 40). Kết quả tìm kiếm cũng được lưu để tìm lại khi bị chặn. Lưu ý: đây là danh sách video (liên kết), liên kết cũ có thể hết hạn và sẽ được lấy mới khi phát.
- **Gợi ý tìm kiếm** từ video đã thích (tính nặng gấp 3) và lịch sử xem: hashtag và tác giả xuất hiện từ 2 lần trở lên, hiện thành chip trên bàn phím tìm kiếm.
- **Nút "Tải lại bằng cách khác"** (Menu Y, Cài đặt > Nguồn video, màn hình "Mất kết nối"): chuyển vòng Tự động → POST/GET với kiểu web hoặc trình duyệt → curl; cách đã chọn được dùng riêng cho các lần gọi sau.
- **Chế độ tiết kiệm pin** (Cài đặt > Video & âm thanh): Tắt / Tự động (≤30%, tắt khi ≥35% hoặc đang sạc) / Luôn bật. Khi bật: ép chất lượng thường, hiệu năng "Mượt nhất", tải trước 2 video với 1 luồng (thay vì 8 video, 3 luồng), hiện "Tiết kiệm pin" trên thanh tiến trình.
- `launch.sh`: nếu chưa có đường ra mạng thì nhờ One All bật WiFi (`scripts/wifi.sh on`, chờ wifi.sh chạy xong, tối đa 30 giây, không chặn nếu thất bại). Thêm `VERSION` (6.5) cho TikTokLite; bỏ `fonts/font.ttf` (bản trùng của Roboto, không dùng).
- **Kèm pygame 2.6.1 (aarch64, Python 3.11)** trong `pylib/pygame` + `pylib/pygame.libs` (đã rút gọn còn 13 MB: bỏ mixer/midi/scrap/docs/tests và các thư viện âm thanh không dùng). Giao diện TikTok tự dùng pygame, nếu không nạp được thì quay về Pillow. Sửa `gfx.py`: thêm `pylib/` vào đường dẫn tìm module (trước đây pygame đặt trong `pylib` sẽ không bao giờ được thấy). Dòng `gfx backend:` trong `tiktok_debug.log` cho biết đang dùng pygame hay pillow.
- Sửa nhãn phiên bản TikTokLite thành 6.5, tăng `.relax_stamp` (relax-7); `data/` vẫn được giữ.
- Không cần biên dịch lại `oneall` (chỉ đổi phần Python). `VERSION`, `common.hpp`, `config.json` giữ 1.4.1.
- Đã kiểm tra bằng server giả lập (403, nguồn dự phòng, cache, pin, proxy); chưa thử trên TrimUI Brick thật và chưa gọi tikwm.com thật.

### 2. Sửa lỗi Tìm kiếm báo HTTP 403
- **Sửa lỗi Tìm kiếm báo HTTP 403** (`api.py`): trước đây `feed/search` chỉ thử đúng một bộ header (UA di động + `X-Requested-With` + `Origin`) nên khi tikwm.com chặn bộ này thì lần nào cũng 403. Nay thử lần lượt POST/GET với 2 bộ header (kiểu trình duyệt web và kiểu trình duyệt thường), rồi tới `curl` của máy (dấu vân TLS khác Python/OpenSSL 1.1). Cách thành công được nhớ để lần sau dùng trước.
- Tìm kiếm gửi thêm `web=1`, `hd=1` như trang tikwm (trước đây là `HD=1`), tương tự cho `user/posts`.
- Log `tiktok_debug.log` nay ghi cả **nội dung phản hồi 403** và cách đã thử (dòng `api: POST/xhr /api/feed/search -> HTTP 403 ...`) để biết chính xác bị chặn vì lý do gì.
- Khi bị chặn cứng: dừng thử lại sau 2 lượt (không bắt chờ lâu) và **tìm trong các video đã lưu** (`feed_cache.json`, khớp không dấu) thay vì hiện trống.
- Tăng `.relax_stamp` (relax-5) để máy đã cài tự cập nhật; `data/` vẫn được giữ.
- Chưa thử trên TrimUI Brick thật và chưa gọi được tikwm.com thật từ môi trường sửa lỗi; đã kiểm tra bằng server giả lập 403.

### 3. Thư viện cho mpv của TikTokLite
- **Thư viện cho mpv của TikTokLite**: thêm `Relax/TikTokLite/lib/` gồm libavcodec/avformat/avfilter/avutil/avdevice/swscale/swresample/postproc, libass, libfreetype, libdav1d, libspeex, libssl/libcrypto 1.1, libbz2, libSDL2, libexpat, libfontconfig, libnghttp2 (aarch64). `bin/mpv` có RPATH `$ORIGIN/../lib` nên tự tìm thấy. Tăng `.relax_stamp` (relax-4) để máy đã cài tự cập nhật; `data/` vẫn được giữ.
- `launch.sh` của TikTokLite ghi lý do mpv không chạy (thiếu .so nào) vào `tiktok.log` / `/mnt/SDCARD/tiktok_debug.log`.
- **Gói Relax kèm TikTokLite**: đặt app trong `OneAll/Relax/<tên app>/`. Lần đầu One All chạy, `scripts/relax.sh` chép app sang `Apps/<tên app>` (One All chỉ quét thư mục trực tiếp trong `Apps/`) và gán nhóm **Thư giãn**. Lần sau chỉ cập nhật code khi `.relax_stamp` trong gói khác bản đã cài; luôn giữ `data/` và `config.json` hiện có, không ghi đè nhóm bạn tự chọn.
- **Nhóm mới "Thư giãn"** (Relax): thêm vào vòng đổi nhóm (menu X), bộ lọc nhóm và nhãn tab Ứng dụng; icon nhóm dùng `icons/default/music.png`; có bản dịch English.
- **TikTokLite**: tải trước 8 video (trước 6), 3 luồng tải song song (trước 2), cache 240 MB, nạp 20 video mỗi lần cuộn (trước 14), lần mở đầu 6 video (trước 4). kèm sẵn `bin/python3` (3.11 aarch64) + `lib/python311.zip` và `bin/mpv` (mpv 0.32).
- **Lưu ý binary**: phần nhóm "Thư giãn" trong giao diện là code C++ mới nên cần biên dịch lại `oneall`. Chưa build thì TikTok vẫn hiện như app thường và nhãn "Thư giãn" vẫn hiện ở dòng mô tả, chỉ chưa có bộ lọc/đổi nhóm riêng.

### Quy trình phát hành (GitHub)
- `.github/workflows/build.yml` làm lại: kiểm tra phiên bản đồng nhất (`tools/check_release.sh`), chạy bộ kiểm thử, build ARM64, đóng gói, kiểm tra gói (ELF AArch64, đúng phiên bản, dung lượng dưới giới hạn tải 40 MB của `ota.sh`), rồi tạo Release kèm `oneall_update.zip`, `oneall_update.zip.sha256`, `latest.txt` và ghi chú lấy từ mục này của CHANGELOG.
- Đẩy tag `v1.4.1` để phát hành; chạy tay trong tab Actions chỉ tạo file tải về, không tạo Release.

## v1.4.0
- **Yêu thích dễ dùng hơn**: ghim/bỏ ghim app đang chọn bằng **R3** (nút bấm cần analog phải) hoặc phím **F**, không cần mở menu X. App ghim có ★ và luôn nằm trên đầu danh sách. Menu X vẫn còn mục Yêu thích và bộ lọc ★.
- **Gợi ý nút ở tab Ứng dụng** có thêm "R3 ★ Yêu thích".
- **Ngôn ngữ Tiếng Việt / English**: Cài đặt → Giao diện → Ngôn ngữ. Lưu trong `settings.conf` (`lang=vi|en`). Hiện dịch các tab, gợi ý nút, các mục Cài đặt, hộp xác nhận và phần lớn thông báo chính. Chuỗi còn lại (đường dẫn, số liệu, một số thông báo động) vẫn tiếng Việt.
- Thêm `src/i18n.cpp` (từ điển 155 cặp) và `tests/i18n_test.py`.
- Đồng bộ phiên bản 1.4.0 ở `VERSION`, `common.hpp`, `config.json`.
- **Lưu ý binary**: binary `oneall` trong gói vẫn cần biên dịch lại (`build_zig.sh` hoặc workflow GitHub). Chưa chạy thử trên TrimUI Brick.

## v1.3.0
- **Kiểu icon cho app** (Cài đặt → Giao diện → Kiểu icon ứng dụng): Gốc, **iOS** (ô bo góc kiểu iOS, có phản chiếu), **3D** (ô nổi có bóng đổ và mép sáng/tối), **Kính** (ô trong mờ, vệt phản chiếu), **Tròn** (icon trong hình tròn). Áp dụng cho icon ở tab Ứng dụng (cả Lưới và Danh sách). Dựng trên CPU, không cần thư viện ngoài.
- **Thư mục `icons/`** để thả icon riêng: `icons/<tên thư mục app>.png` ghi đè icon của đúng app đó; `icons/nhom-<game|tool|fix|other>.png` là icon riêng cho cả nhóm. Xem `icons/README.txt`.
- **Bộ icon mẫu** trong `icons/default/`: 8 icon chủ đề (game, công cụ, fix, khác, nhạc, video, web, terminal) và 4 bản icon launcher One All theo 4 kiểu (`launcher_ios.png`, `launcher_3d.png`, `launcher_glass.png`, `launcher_round.png`). Sinh lại bằng `tools/make_default_icons.py`.
- **Icon mặc định cho app không có icon**: dùng icon nhóm thay vì khung chữ cái (có thể tắt trong Cài đặt).
- **Ảnh nền giao diện**: Cài đặt → Giao diện → Ảnh nền. Chọn ảnh JPG hoặc PNG trong `Pictures`, `Imgs` hoặc `Screenshots` trên thẻ SD. Ảnh được phủ kín khung 4:3 rồi cắt giữa. Mục **Độ che nền ảnh** (Nhẹ → Rất đậm) điều chỉnh độ rõ của ảnh; **Gỡ ảnh nền** để quay về nền mặc định.
- **Bộ giải JPEG baseline mới** (`src/jpegdec.cpp`): đọc JPG thường từ điện thoại/máy ảnh. Không hỗ trợ JPEG progressive (lưu lại dạng baseline nếu gặp lỗi).
- **OTA giữ icon riêng**: khi cài bản mới, file thả trực tiếp trong `icons/` không bị xóa; `icons/default/` được cập nhật. Có test `tests/icons_ota_test.sh`.
- Kiểm thử mới: `tests/image_test.py` (giải mã JPEG so với PIL, phủ kín khung, kiểu icon, độ bền với file hỏng).
- Cài đặt mới lưu trong `settings.conf`: `icon_style`, `icon_fallback`, `bg_dim`, `bg_path`.
- Đồng bộ phiên bản 1.3.0 ở `VERSION`, `common.hpp`, `config.json`.
- **Lưu ý binary**: gói này có phần C++ mới (`ui.cpp`, `ui_bg.cpp`, `ui_settings.cpp`, `iconstyle.cpp`, `jpegdec.cpp`, `imagefile.cpp`). Binary `oneall` trong gói vẫn là bản cũ cho tới khi biên dịch lại (`build_zig.sh` hoặc workflow GitHub). Chưa chạy thử trên TrimUI Brick thật.


## v1.2.9
- **Tự động THÔNG BÁO có bản One All mới (OTA)**: One All tự kiểm tra ~6 giây sau khi mở (cần Wi-Fi đã kết nối), rồi mỗi 30 phút khi đang mở; chưa có mạng thì thử lại sau 15 giây, lỗi mạng thì sau 3 phút. Kiểm tra **chỉ đọc thông tin, KHÔNG tải/cài**. Khi có bản mới: **chấm đỏ nhấp nháy** cạnh tiêu đề (kèm "Có bản mới vX"), trên tab **Cài đặt**, trên mục **Hệ thống** và trên dòng **Cập nhật One All (OTA)**, cộng một thông báo nổi hướng dẫn chỗ bấm. Bấm A ở dòng đó để tải và cài như cũ (có sao lưu, tự hoàn tác nếu lỗi).
- **Chấm đỏ trên icon One All ngoài launcher gốc**: khi có bản mới, `ota.sh` đổi `icon`/`iconsel` trong `config.json` sang `icon_update.png` (icon có chấm đỏ); hết bản mới hoặc cập nhật xong thì trả về `icon.png`. Chấm này cập nhật mỗi lần One All chạy kiểm tra (nên cần mở One All, hoặc để nó mở sẵn, thì launcher gốc mới thấy chấm).
- **Các app trong One All giờ cũng được báo bản mới → chấm đỏ trên chính app đó** (tab Ứng dụng: ở góc icon, cả dạng Lưới và Danh sách, kèm chữ "Có bản mới"; tab **Ứng dụng** cũng có chấm nếu có app nào cần cập nhật). Trước v1.2.9 các app khác KHÔNG có cơ chế này. App cần khai báo nguồn cập nhật bằng 1 trong 2 cách: (1) file `update.conf` trong thư mục app (`UPDATE_URL=https://.../latest.txt`), hoặc (2) khai báo tập trung trong `apps_update.conf` cạnh One All (`TênThưMụcApp=https://.../latest.txt`, xem `apps_update.conf.example`). Phiên bản đang cài lấy từ `<app>/VERSION`, hoặc `"version"` trong `config.json`, hoặc `APP_VERSION=` trong `update.conf`. `latest.txt` của app chỉ cần dòng `version=`. One All chỉ **báo**; việc cài bản mới của app vẫn do bạn làm.
- Mục mới **Cài đặt → Hệ thống → Kiểm tra bản mới của One All và các app** (kiểm tra ngay, báo kết quả).
- **Biểu tượng pin + % ở đầu màn hình, cạnh thanh Wi-Fi** (mọi tab): xanh bình thường, vàng ≤ 30%, đỏ ≤ 15%, xanh kèm tia sét khi đang sạc; firmware không báo pin thì hiện `--%` với pin rỗng.
- `launch.sh`: `OTA_AUTO=1` nay mặc định chỉ **thông báo** (`ota.sh notify`) thay vì tự cài ngầm. Muốn như bản cũ (tự cài ngay khi thấy bản mới) thêm `OTA_AUTO_INSTALL=1` vào `ota.conf`.
- `ota.sh notify` dùng khóa riêng (`.ota/nlock`), file riêng (`notify.txt`, `notify.err`) và không ghi `.ota/progress`, nên không đụng vào hộp OTA đang chạy tay. Mất mạng thì giữ thông báo cũ; app đã được cập nhật tay thì chấm đỏ tự tắt ngay cả khi offline.
- OTA không ghi đè `apps_update.conf` của người dùng.
- Test mới `tests/notify_test.sh` (19 ca, dùng curl giả). Đồng bộ phiên bản 1.2.9 ở `VERSION`, `common.hpp`, `config.json`.
- Lưu ý: phần C++ (`ui.cpp`, `ui.hpp`, `ui_settings.cpp`) cần build lại binary ARM64 (GitHub Actions / `build_zig.sh`); gói zip vẫn chứa binary `oneall` cũ. Đã kiểm tra cú pháp C++ bằng header SDL giả, chưa chạy thử trên máy thật.

## v1.2.8
- **Sửa vòng sáng chạy vuông dù đã chọn bo góc**: vòng sáng nay đi ĐÚNG theo đường viền bo góc của từng khung (khung chính, tab, hộp thoại, menu, báo cáo, OTA, ô xem trước), cùng bán kính với panel và đổi theo **Cài đặt → Giao diện → Bo góc** (Vuông / Vừa / Tròn).
- **Độ sáng có thêm mức “Rực rỡ”** (Mờ · Vừa · Rực · Rực rỡ). Rực rỡ = sáng tối đa, đốm to hơn, lõi trắng nóng, hòa sáng kiểu cộng (nền Sáng thì không cộng sáng để khỏi cháy trắng).
- **Thêm 4 kiểu vòng sáng** (tổng 12): Sao chổi, Đèn LED chạy, Cực quang, Viền sáng tĩnh.
- **Thêm tùy chọn**: Màu vòng sáng (mặc định theo kiểu / theo màu nhấn / 9 màu cố định), Tốc độ 5 mức, Độ dày (mỏng/vừa/dày), Tỏa sáng (tắt/nhẹ/mạnh, quầng tròn mềm), Hướng chạy (thuận/ngược kim đồng hồ).
- **Tùy chọn đúng thực tế**: tùy chọn nào không có tác dụng với kiểu đang chọn thì hiện “Không áp dụng” thay vì cho chỉnh vô ích (VD: Viền tĩnh không có tốc độ/hướng chạy; Neon, Tia điện không có hướng). Khi Tắt vòng sáng, các tùy chọn con báo rõ “Đang tắt”.
- Ô xem trước ở Cài đặt → Vòng sáng vẽ đúng cấu hình hiện tại ở cả cỡ khung thường và cỡ tab.
- Sửa chữ mô tả trong Cài đặt bị cắt sớm với tiếng Việt (trước đây đếm theo byte, nay đếm theo ký tự).
- Đồng bộ phiên bản: tiêu đề trong app, `--version`, `VERSION`, tên hiển thị ngoài launcher (`config.json`) đều là v1.2.8. (Trước đó config.json còn ghi v1.2.5.)
- settings.conf: khóa mới `ring_color`, `ring_speed2`, `ring_bright2`, `ring_thick`, `ring_halo`, `ring_dir`; file v1.2.7 cũ tự đổi sang thang mới.

## v1.2.7
- **Vòng sáng chạy quanh khung của mọi giao diện**: viền ngoài của cả màn hình, các tab, hộp xác nhận, menu app, báo cáo và hộp OTA.
- 7 kiểu để chọn: Ánh sáng chạy, Lửa cháy, Băng giá, Nước chảy, Cầu vồng, Tia điện, Neon thở (hoặc Tắt).
- Mục mới **Cài đặt → Vòng sáng**: chọn kiểu, tốc độ (chậm/vừa/nhanh), độ sáng (mờ/vừa/rực), bật/tắt riêng cho khung chính, tab, hộp thoại; có ô xem trước và nút đặt lại. Tự lưu trong settings.conf.
- OTA không còn ghi đè `settings.conf` và `meta.tsv` của người dùng.

## v1.2.6
- OTA: hộp trạng thái giữ trên màn hình suốt lúc kiểm tra/tải/cài; lỗi hoặc dữ liệu thiếu (version/url/sha256/sig) được báo rõ và giữ đến khi bấm A/B (màu: xanh = xong, xanh dương = đã mới nhất, vàng = chưa có nguồn, đỏ = lỗi).
- OTA: thanh tải % thật khi tải về (dùng `size=` trong latest.txt hoặc Content-Length; không biết kích thước thì hiện KB đã tải).
- OTA: kèm `assets/cacert.pem` — sửa lỗi `curl (60) unable to get local issuer certificate` trên firmware thiếu CA; ota.sh tự dùng khi lỗi chứng chỉ.
- OTA: báo rõ khi OTA_URL còn là mẫu `<user>/<repo>`; `ota.sh check` trả mã thoát 0/2/3/khác cho giao diện.
- Giao diện: viền sáng chạy quanh các tab (tab đang chọn sáng + thở, tab khác mờ chạy chậm).
- Lưu ý: phần C++ (ui.cpp/ui.hpp) cần build lại binary ARM64; chưa chạy thử trên máy thật.

## 1.2.5
- **Nút Tắt máy và Khởi động lại** trong Cài đặt → Bảo trì. Có hộp xác nhận (mặc định KHÔNG). One All đóng giao diện, đồng bộ dữ liệu (`sync`), gọi `scripts/power.sh` (ghi `power.log`). Nếu lệnh không chạy được, One All mở lại và báo lỗi.
- **Mở WPE Browser** trong Cài đặt → Bảo trì, khi thư mục `Apps/WPE` có mặt.
- Các mã xác nhận mới 9 và 10 không đụng mã 8 của công cụ.
- Chưa làm: thiết kế lại giao diện kiểu iOS/Android (cần kiểm tra trên màn hình thật).

## 1.2.4
- **Sửa lỗi Wi-Fi báo TẮT dù máy đang kết nối.** Trước đây `rfkill` báo chặn (soft/hard) là thắng mọi bằng chứng khác, nên firmware có `rfkill` báo sai/cũ khiến One All báo TẮT khi mạng vẫn chạy. Nay: giao diện **down = TẮT** thật; `rfkill` chỉ quyết định khi **không** có bằng chứng đang kết nối (có sóng + có IP). Nếu `rfkill` mâu thuẫn với kết nối thật thì tin kết nối thật (ghi `rfkill_conflict=1`).
- IP link-local `169.254.x.x` không còn được tính là "đã có IP".
- Máy có nhiều `wlan*`: chọn giao diện đang hoạt động tốt nhất thay vì dừng ở `wlan0` theo thứ tự tên.
- **Thanh sóng Wi-Fi ở đầu màn hình (mọi tab):** SÁNG khi bật, TỐI khi tắt. Đã kết nối: xanh, số vạch theo sóng (≥ −55 dBm 4 vạch, ≥ −67 3, ≥ −78 2, còn lại 1); bật nhưng chưa kết nối/chưa IP: 4 vạch vàng; đang bật/tắt: nhấp nháy; tắt/không có wlan: 4 vạch tối; không đọc được: vạch mờ kèm "?".
- `oneall --wifi-status` in thêm `raw_flags`, `raw_operstate`, `raw_carrier`, `rfkill_conflict`; `launch.sh` ghi chúng vào `oneall.log` (và bản sao `oneall_debug.log` ở gốc thẻ SD) mỗi lần mở để chẩn đoán nếu vẫn báo sai.
- `tests/wifi_test.sh`: 35 ca (S6/S7 đổi theo quy tắc mới; thêm S6b/c, S7b, S12–S14).
- **Lưu ý binary:** gói này vẫn kèm binary `oneall` build từ 1.2.2 (không có Zig/SDL2 dev ở môi trường tạo gói). Phải build lại (`sh build_zig.sh` hoặc CI) mới có icon app (1.2.3) và sửa Wi-Fi + thanh sóng (1.2.4).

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
