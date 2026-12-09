// Từ điển giao diện Việt -> Anh (v1.4.0). Xem i18n.hpp.
// Khóa phải khớp đúng chuỗi trong mã nguồn; tests/i18n_test.py kiểm tra điều này.
#include "i18n.hpp"
#include <unordered_map>
namespace oneall {
Lang gLang = kLangVi;
namespace {
const char* const kPairs[][2] = {
  {"Ứng dụng","Apps"},{"Chẩn đoán","Diagnostics"},{"Cài đặt","Settings"},{"Công cụ","Tools"},
  {"Đang xử lý — vui lòng đợi, chưa thao tác được...","Working — please wait, input is locked..."},
  {"A / B: đóng","A / B: close"},{"BỘ NHỚ RAM","RAM"},{"NHIỆT ĐỘ · PIN · WI-FI","TEMPERATURE · BATTERY · WI-FI"},
  {"Trong ngưỡng đọc được","Within readable range"},{"Y  Bật/Tắt Wi-Fi","Y  Toggle Wi-Fi"},
  {"Y Bật/Tắt Wi-Fi     B Thoát     L1/R1 Tab     START Cài đặt","Y Toggle Wi-Fi     B Exit     L1/R1 Tab     START Settings"},
  {"Lên/Xuống Cuộn (kéo xuống để chọn widget app)    Trái/Phải Bài trước/sau    X Phát/Dừng    A Mở nhạc    Y Wi-Fi","Up/Down Scroll (keep going down to pick an app widget)    Left/Right Prev/Next track    X Play/Pause    A Open music    Y Wi-Fi"},
  {"Lên/Xuống/Trái/Phải Chọn widget    A Mở app    B Về đầu Dashboard    X Phát/Dừng nhạc    Y Wi-Fi","D-pad Select widget    A Open app    B Back to top    X Play/Pause music    Y Wi-Fi"},
  {"ĐANG PHÁT","NOW PLAYING"},
  {"TẠM DỪNG","PAUSED"},
  {"NGHE NHẠC","MUSIC"},
  {"Chưa phát bài nào","Nothing playing"},
  {"Bấm A để mở Nghe nhạc và chọn bài hát","Press A to open Music and pick a song"},
  {"Trái  Bài trước        X  Phát/Dừng        Phải  Bài sau        A  Mở Nghe nhạc","Left  Previous        X  Play/Pause        Right  Next        A  Open Music"},
  {"App dựng sẵn","Built-in app"},
  {"Lối tắt","Shortcut"},
  {"Chưa có app nào để tạo widget","No apps to make widgets for"},
  {"Đang áp dụng...","Applying..."},{"Vui lòng đợi, không tắt máy.","Please wait, do not power off."},
  {"Đang tắt","Off"},{"Tất cả","All"},{"★ Yêu thích","★ Favorites"},{"Khác","Other"},{"Thư giãn","Relax"},
  {"A  Mở","A  Open"},{"A  Kiểm tra","A  Check"},{"Đã ẩn","Hidden"},{"Đang hiện","Visible"},
  {"ẨN","HIDDEN"},{"HIỆN","VISIBLE"},{"Có bản mới","New version"},{"  [bảo vệ]","  [protected]"},
  {"A chọn     B/X đóng","A select     B/X close"},{"TÌM APP","SEARCH APPS"},
  {"ĐỔI TÊN HIỂN THỊ  (để trống = dùng tên gốc)","RENAME  (empty = original name)"},
  {"A nhập   B xóa lùi (rỗng = hủy)   X Shift   Y Dấu cách   SELECT ký hiệu   START xong",
   "A enter   B backspace (empty = cancel)   X Shift   Y Space   SELECT symbols   START done"},
  {"Giao diện","Display"},{"Màu, bo góc, icon, ảnh nền","Colors, corners, icons, wallpaper"},
  {"Vòng sáng","Light ring"},{"Lửa, băng, nước, cầu vồng, điện...","Fire, ice, water, rainbow, lightning..."},
  {"Hệ thống","System"},{"Wi-Fi, RAM ảo, cập nhật","Wi-Fi, virtual RAM, updates"},
  {"Bảo trì","Maintenance"},{"Khôi phục, ẩn app, nguồn, trình duyệt","Restore, hide apps, power, browser"},
  {"Giới thiệu","About"},{"Phiên bản, tệp cấu hình","Version, config files"},
  {"Ngôn ngữ","Language"},{"Đổi chữ trên toàn bộ One All","Change the language of all One All screens"},
  {"Chế độ nền","Background mode"},{"Tối, siêu tối (tiết kiệm pin màn OLED) hoặc sáng","Dark, pure black (saves OLED battery) or light"},
  {"Màu nhấn","Accent color"},{"Bo góc","Corner radius"},{"Độ bo của thẻ, nút và hộp thoại","Roundness of cards, buttons and dialogs"},
  {"Thanh hướng dẫn phím","Button hint bar"},{"Dòng gợi ý nút bấm ở cuối màn hình","Button hints at the bottom of the screen"},
  {"BẬT","ON"},{"TẮT","OFF"},{"Dạng xem ứng dụng","App view"},{"Lưới hoặc danh sách ở tab Ứng dụng","Grid or list on the Apps tab"},
  {"Lưới","Grid"},{"Danh sách","List"},{"Cỡ hiển thị ứng dụng","App size"},
  {"Số cột/chiều cao hàng ở tab Ứng dụng (-2 đến 3)","Columns / row height on the Apps tab (-2 to 3)"},
  {"Kiểu icon ứng dụng","App icon style"},{"Gốc · iOS · 3D · Kính · Tròn cho icon tab Ứng dụng","Original · iOS · 3D · Glass · Round for Apps tab icons"},
  {"Icon cho app không có icon","Icon for apps without one"},{"Icon mẫu theo nhóm Game, Công cụ, Fix, Khác","Sample icons by group: Game, Tools, Fix, Other"},
  {"Khung trống, hiện chữ cái đầu của tên app","Empty frame showing the first letter of the name"},
  {"Icon nhóm","Group icon"},{"Chữ cái","Letter"},
  {"Ảnh nền giao diện","Wallpaper"},{"Chọn ảnh trong Pictures / Imgs / Screenshots","Pick an image from Pictures / Imgs / Screenshots"},
  {"Đổi ảnh","Change"},{"Chọn ảnh","Pick"},{"Độ che nền ảnh","Wallpaper dimming"},
  {"Lớp khung chính che ảnh nền: Nhẹ (rõ) → Rất đậm","Main panel over the wallpaper: Light (clear) → Very strong"},
  {"Cần đặt ảnh nền trước","Set a wallpaper first"},{"Gỡ ảnh nền","Remove wallpaper"},
  {"Quay về nền mặc định của chế độ đang chọn","Back to the default background of the current mode"},
  {"Đặt lại giao diện","Reset display"},{"Về mặc định: tối, xanh ngọc, bo vừa, icon gốc, dạng lưới","Defaults: dark, teal, medium corners, original icons, grid"},
  {"Kiểu vòng sáng","Light ring style"},{"12 kiểu: lửa, băng, nước, sao chổi, cực quang...","12 styles: fire, ice, water, comet, aurora..."},
  {"Màu vòng sáng","Ring color"},{"Mặc định = màu riêng từng kiểu","Default = each style's own color"},
  {"Tốc độ vòng sáng","Ring speed"},{"Rất chậm → Rất nhanh","Very slow → Very fast"},
  {"Kiểu này đứng yên nên không có tốc độ","This style is static, so no speed"},
  {"Độ sáng vòng sáng","Ring brightness"},{"Mờ · Vừa · Rực · Rực rỡ (cộng sáng, lõi trắng nóng)","Dim · Medium · Bright · Brilliant (additive, hot white core)"},
  {"Độ dày vòng sáng","Ring thickness"},{"Độ dày nét và kích thước đốm sáng","Line thickness and spark size"},
  {"Tỏa sáng (quầng)","Glow (halo)"},{"Quầng sáng mờ lan ra quanh nét sáng","Soft halo spreading around the light"},
  {"Hướng chạy","Direction"},{"Thuận = theo chiều kim đồng hồ","Forward = clockwise"},{"Kiểu này không có hướng chạy","This style has no direction"},
  {"Vòng sáng quanh khung chính","Ring around the main frame"},{"Viền ngoài của mọi màn hình trong One All","Outer border of every One All screen"},
  {"Vòng sáng quanh các tab","Ring around the tabs"},{"Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ","Dashboard, Apps, Diagnostics, Settings, Tools"},
  {"Vòng sáng hộp thoại","Ring around dialogs"},{"Hộp xác nhận, menu app, báo cáo, hộp OTA","Confirm boxes, app menu, reports, OTA box"},
  {"Đặt lại vòng sáng","Reset ring"},{"Về mặc định: ánh sáng chạy, tốc độ vừa, độ sáng rực, bật hết","Defaults: running light, medium speed, bright, all on"},
  {"Tắt RAM ảo","Turn off virtual RAM"},{"Gỡ swap do One All tạo và xóa file swap","Remove the swap One All created and delete the swap file"},
  {"Chậm hơn RAM thật; có xác nhận trước khi bật","Slower than real RAM; asks for confirmation first"},
  {"Kiểm tra cập nhật One All (OTA)","Check One All updates (OTA)"},{"Kiểm tra bản mới của One All và các app","Check new versions of One All and the apps"},
  {"Hiện lại tất cả app đã ẩn (có hộp xác nhận)","Show all hidden apps (with confirmation)"},
  {"Tắt máy","Power off"},{"Khởi động lại","Restart"},{"Mở WPE Browser","Open WPE Browser"},
  {"Trình duyệt WebKit trong thư mục Apps/WPE","WebKit browser in the Apps/WPE folder"},
  {"Phiên bản","Version"},{"Mở Cài đặt nhanh","Quick settings"},
  {"Nhấn START ở bất kỳ tab nào để vào thẳng Cài đặt","Press START on any tab to jump to Settings"},
  {"Tệp cài đặt giao diện","Display settings file"},{"Lối thoát khẩn cấp","Emergency exit"},
  {"App 'One All - Khôi phục' chạy độc lập, không cần One All","'One All - Restore' runs standalone, no One All needed"},
  {"Áp dụng cho toàn bộ One All, tự lưu khi thay đổi.","Applies to all of One All, saved automatically."},
  {"Nhấn A","Press A"},{"XEM TRƯỚC","PREVIEW"},{"Tab đang chọn","Selected tab"},{"Hàng được chọn","Selected row"},
  {"Chữ chính","Main text"},{"Chữ phụ","Secondary text"},{"Mờ","Dim"},
  {"Trái/Phải đổi giá trị · A áp dụng · B về danh mục","Left/Right change value · A apply · B back to menu"},
  {"Lên/Xuống Chọn mục     A / Phải Vào mục     B Về Dashboard     L1/R1 Tab",
   "Up/Down select     A / Right open     B Back to Dashboard     L1/R1 Tab"},
  {"D-pad Di chuyển     A Chạy / Mở     B Quay lại     L1/R1 Tab     START Cài đặt","D-pad move     A Run / Open     B Back     L1/R1 Tab     START Settings"},
  {"D-pad Di chuyển     A Kiểm tra     B Quay lại     L1/R1 Tab     START Cài đặt","D-pad move     A Check     B Back     L1/R1 Tab     START Settings"},
  {"Lên/Xuống Chọn     Trái/Phải Đổi giá trị     A Áp dụng / Đổi     B Về danh mục","Up/Down select     Left/Right change value     A apply / change     B back to menu"},
  {"A Mở    X Tùy chọn    R3 ★ Yêu thích    Y Chọn nhiều    SELECT Ẩn/Hiện    L1/R1 Tab    START Cài đặt",
   "A Open    X Options    R3 ★ Favorite    Y Multi-select    SELECT Hide/Show    L1/R1 Tab    START Settings"},
  {"TẮT MÁY NGAY?","POWER OFF NOW?"},{"KHỞI ĐỘNG LẠI NGAY?","RESTART NOW?"},{"ẨN TẤT CẢ ỨNG DỤNG?","HIDE ALL APPS?"},
  {"KHÔI PHỤC VỀ MẶC ĐỊNH?","RESTORE DEFAULTS?"},{"ÁP DỤNG CHO APP ĐÃ CHỌN?","APPLY TO SELECTED APPS?"},
  {"KIỂM TRA CẬP NHẬT?","CHECK FOR UPDATES?"},{"SỬA LAUNCHER CÓ BACKUP?","REPAIR LAUNCHER (WITH BACKUP)?"},
  {"Đồng bộ dữ liệu rồi đóng One All. Chưa ghi có thể mất.","Sync data and close One All. Unsaved data may be lost."},
  {"Tải về và cài bản mới. Có backup; tự hoàn tác nếu lỗi.","Download and install the new version. Backup kept; auto-undo on failure."},
  {"Trái/Phải: CÓ   ·   A xác nhận   ·   B hủy","Left/Right: YES   ·   A confirm   ·   B cancel"},
  {"Trái/Phải: KHÔNG   ·   A xác nhận   ·   B hủy","Left/Right: NO   ·   A confirm   ·   B cancel"},
  {"BÁO CÁO CHẨN ĐOÁN","DIAGNOSTIC REPORT"},
  {"Lên/Xuống: cuộn     Trái/Phải: nhảy trang     B: đóng","Up/Down: scroll     Left/Right: page     B: close"},
  {"Công cụ sửa lỗi, sao lưu và xem log. Việc thay đổi file đều có hộp xác nhận.","Repair, backup and log tools. Any file change asks for confirmation first."},
  {"CHỌN ẢNH NỀN","PICK WALLPAPER"},{"Lấy từ Pictures, Imgs, Screenshots trên thẻ SD (JPG / PNG)","From Pictures, Imgs, Screenshots on the SD card (JPG / PNG)"},
  {"● đang dùng","● in use"},
  {"Chưa có ảnh nào. Chép ảnh JPG/PNG vào Pictures trên thẻ SD rồi mở lại.","No images yet. Copy JPG/PNG files to Pictures on the SD card, then reopen."},
  {"A  Đặt ảnh     B  Hủy     Lên/Xuống  Chọn","A  Set     B  Cancel     Up/Down  Select"},
  {"Không dùng ảnh nền (nền mặc định)","No wallpaper (default background)"},
  {"(không có app)","(no app)"},
  {"Đã đổi sang tiếng Việt","Switched to English"},
  {"★ Đã ghim yêu thích","★ Pinned to favorites"},{"Đã bỏ yêu thích","Removed from favorites"},
  {"Mở tab Ứng dụng để ghim yêu thích","Open the Apps tab to pin a favorite"},
  {"Đã gỡ ảnh nền, dùng nền mặc định","Wallpaper removed, using default background"},
  {"Chưa đặt ảnh nền","No wallpaper set"},
};
const std::unordered_map<std::string, std::string>& table() {
  static const std::unordered_map<std::string, std::string> m = [] {
    std::unordered_map<std::string, std::string> t;
    for (const auto& p : kPairs) t.emplace(p[0], p[1]);
    return t;
  }();
  return m;
}
}  // namespace
std::string tr(const std::string& vi) {
  if (gLang != kLangEn) return vi;
  const auto& m = table();
  auto it = m.find(vi);
  return it == m.end() ? vi : it->second;
}
}  // namespace oneall
