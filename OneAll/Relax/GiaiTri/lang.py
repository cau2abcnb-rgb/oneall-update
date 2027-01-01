# -*- coding: utf-8 -*-
"""Ngon ngu giao dien Giai tri: Tieng Viet (mac dinh) va English.

Chuoi goc trong ui.py la tieng Viet. T(chuoi) tra ban dich theo ngon ngu hien tai
(khong dich thi giu nguyen). Ve man hinh goi T() moi khung, nen doi ngon ngu la
cac man hinh dang mo doi theo ngay, khong can mo lai.
Chuoi co tham so dung L("So %d", n): dich va dien tham so luc ve.
"""

LANG = "vi"
NAMES = {"vi": "Tiếng Việt", "en": "English"}


class L:
    """Chuoi co tham so, dich luc ve."""
    __slots__ = ("tpl", "args")

    def __init__(self, tpl, *args):
        self.tpl, self.args = tpl, args

    def render(self):
        args = tuple(T(a) if isinstance(a, L) else a for a in self.args)
        txt = T(self.tpl)
        return txt % args if args else txt


def set_lang(code):
    global LANG
    LANG = "en" if code == "en" else "vi"


def name_of(code):
    return NAMES.get(code, NAMES["vi"])


PREFIX = [("Của bạn: ", "Yours: ")]     # tien to ghep san (ten nguon cua ban)


def T(s):
    if s is None:
        return ""
    if isinstance(s, L):
        return s.render()
    if callable(s):                       # dong: sub/label tinh tai luc ve
        return T(s())
    if not isinstance(s, str):
        return str(s)
    if LANG == "vi":
        return s
    if s in EN:
        return EN[s]
    for vi_p, en_p in PREFIX:
        if s.startswith(vi_p):
            return en_p + T(s[len(vi_p):])
    return s


EN = {
    # --- man hinh chinh
    "GIẢI TRÍ": "ENTERTAINMENT",
    "Kênh TV": "TV channels",
    "Kênh Việt Nam, tin tức, thể thao, kênh phim...": "Vietnamese channels, news, sports, movie channels...",
    "Phim Free": "Free movies",
    "Phim lẻ, phim bộ, hoạt hình: poster, nguồn miễn phí": "Movies, series, animation: posters, free sources",
    "Phim thuyết minh": "Dubbed movies",
    "Không tải lại được": "Could not refresh",
    "Mở bộ phim rồi thêm từng tập": "Open the series, then add single episodes",
    "Đây là tập đầu": "This is the first episode",
    "Hết phim": "End of series",
    "A Xem | B Về danh sách phim | X Thích | Y Tải lại": "A Watch | B Back to series | X Like | Y Reload",
    "Phát tiếp từ %s": "Resuming from %s",
    "Đã xem": "Watched",
    "Đang xem dở": "In progress",
    "Phim bộ, phim lẻ, hoạt hình 3D, phim ngắn, phim Việt Nam": "Series, movies, 3D animation, short films, Vietnamese films",
    "Xem lại tập gần nhất": "Resume last episode",
    "Chưa xem phim nào": "Nothing watched yet",
    "Hoạt hình 3D": "3D animation",
    "Phim ngắn": "Short films",
    "Việt Nam": "Vietnam",
    "Tìm phim thuyết minh...": "Search dubbed movies...",
    "A Xem | B Thoát | X Thích | START Tìm | L1/R1 Thể loại | Y Tải lại": "A Watch | B Exit | X Like | START Search | L1/R1 Genre | Y Reload",
    "Thêm kênh và phim của bạn": "Add your own channels and movies",
    "Cách thêm link M3U hoặc file danh sách": "How to add M3U links or playlist files",
    "Cài đặt": "Settings",
    "Thoát": "Exit",
    "A Chọn    B Thoát": "A Select    B Exit",
    "A Chọn    B Quay lại": "A Select    B Back",
    "A Mở    B Quay lại": "A Open    B Back",
    "A Phát    B Quay lại": "A Play    B Back",
    "B Quay lại": "B Back",
    "Quay lại": "Back",
    # --- cai dat
    "CÀI ĐẶT": "SETTINGS",
    "Kiểu hiển thị danh sách hoặc lưới": "List or grid display",
    "Kiểu hiển thị": "Display style",
    "Lưới": "Grid",
    "Danh sách": "List",
    "Số cột lưới": "Grid columns",
    "Tự kiểm tra kênh": "Auto-check channels",
    "Bật": "On",
    "Tắt": "Off",
    "Ngôn ngữ": "Language",
    "Đã đổi sang ": "Switched to ",
    "danh sách": "list",
    "lưới": "grid",
    "Tự kiểm tra kênh: ": "Auto-check channels: ",
    "bật": "on",
    "tắt": "off",
    "Lưới %d cột": "%d grid columns",
    "Đã chuyển sang %s": "Switched to %s",
    # --- nguon, tim kiem
    "Tìm phim": "Search movies",
    "Gõ tên phim": "Type a movie name",
    "Tìm kênh": "Search channels",
    "Gõ tên kênh": "Type a channel name",
    "Kênh phim": "Movie channels",
    "Phim lẻ, phim bộ, hoạt hình, kênh phim 24/7": "Movies, series, animation, 24/7 movie channels",
    "của bạn": "yours",
    "Của bạn": "Yours",
    "Internet Archive": "Internet Archive",
    "kênh công khai": "public channel",
    "M3U": "M3U",
    "Danh sách của bạn": "Your playlist",
    "Của bạn: %s": "Yours: %s",
    "KÊNH TV": "TV CHANNELS",
    "KÊNH PHIM": "MOVIE CHANNELS",
    "Chưa có nguồn nào.": "No sources yet.",
    "TÌM PHIM": "SEARCH MOVIES",
    "TÌM KÊNH": "SEARCH CHANNELS",
    "TÌM TRONG DANH SÁCH": "SEARCH THIS LIST",
    "TÌM PHIM: %s": "MOVIE SEARCH: %s",
    "TÌM KÊNH: %s": "CHANNEL SEARCH: %s",
    "Tìm trong danh sách này": "Search this list",
    "Gõ ít nhất một chữ hoặc số": "Type at least one letter or number",
    "Không thấy kết quả.": "No results.",
    "Không tìm được. Kiểm tra WiFi rồi thử lại.": "Search failed. Check Wi-Fi and try again.",
    "Không kết nối được kho phim. Kiểm tra WiFi.": "Cannot reach the movie library. Check Wi-Fi.",
    "Kho phim không phản hồi": "Movie library not responding",
    "Không tải được danh sách kênh. Kiểm tra WiFi.": "Cannot load the channel list. Check Wi-Fi.",
    "Không tải được danh sách. Kiểm tra WiFi rồi thử lại.": "Cannot load the list. Check Wi-Fi and try again.",
    "Không có mục nào.": "No items.",
    "Đang dùng bản đã lưu (không có mạng)": "Using saved copy (offline)",
    "Tất cả": "All",
    "%d mục": "%d items",
    "Kênh này đang lỗi, vẫn thử phát": "This channel has errors, trying anyway",
    "Đang tải thêm...": "Loading more...",
    "Đã hết phim": "No more films",
    "Tải thêm...": "Load more...",
    "Hết danh sách": "End of list",
    "Đã bỏ khỏi Yêu thích": "Removed from Favorites",
    "Đã thêm vào Yêu thích": "Added to Favorites",
    "Không tải được. Kiểm tra WiFi rồi bấm Y để thử lại.": "Load failed. Check Wi-Fi, then press Y to retry.",
    "Mất kết nối, bấm Y để tải tiếp": "Connection lost, press Y to load more",
    "Nguồn này chưa có phim nào.": "This source has no movies yet.",
    "Mục này chỉ có một nguồn": "This section has only one source",
    "Nguồn: %s": "Source: %s",
    "Tìm \"%s\" trên Internet Archive": "Search \"%s\" on Internet Archive",
    "Không thấy phim nào cho \"%s\".": "No movies found for \"%s\".",
    "Đang mở: %s": "Opening: %s",
    "Không tìm thấy file video": "Video file not found",
    "Kênh lỗi, thử kênh kế tiếp...": "Channel error, trying the next one...",
    "Không phát được. Thử mục khác.": "Cannot play. Try another item.",
    "Âm lượng %d": "Volume %d",
    "Đang tải danh sách...": "Loading list...",
    "Trống": "Empty",
    "Gõ tên cần tìm...": "Type a name to search...",
    "Hoạt động %d  ·  Lỗi %d  ·  Đang kiểm tra %d": "Working %d  ·  Errors %d  ·  Checking %d",
    # --- ban phim ao
    "A Nhập    Y Xóa    X Dấu cách    L1 Telex    START Tìm    SELECT Ngôn ngữ    B Hủy":
        "A Type    Y Delete    X Space    L1 Telex    START Search    SELECT Language    B Cancel",
    "Telex BẬT": "Telex ON",
    "Telex TẮT": "Telex OFF",
    "Xóa": "Delete",
    "Dấu cách": "Space",
    "Tìm": "Search",
    # --- Phim Free
    "Yêu thích": "Favorites",
    "Mới cập nhật": "Recently added",
    "Phim lẻ": "Movies",
    "Phim bộ": "Series",
    "Hoạt hình": "Animation",
    "Tìm kiếm": "Search",
    "Yêu thích (%d)": "Favorites (%d)",
    "Tìm: %s": "Search: %s",
    "Tìm tên phim...": "Search movie titles...",
    "Toàn bộ Internet Archive + danh sách của bạn": "All of Internet Archive + your playlists",
    "Đang tải phim...": "Loading movies...",
    "Chưa có phim yêu thích. Bấm X ở một phim để thêm.": "No favorite movies yet. Press X on a movie to add it.",
    "Bấm A hoặc START để gõ tên phim cần tìm.": "Press A or START to type a movie name.",
    "Không có phim nào.": "No movies.",
    "Trái/Phải Tab | Lên/Xuống Phim | A Xem | B Thoát | START Tìm":
        "Left/Right Tab | Up/Down Movie | A Watch | B Exit | START Search",
    "A Chọn | B Thoát | X Thích | START Tìm | L1/R1 Nguồn | L2/R2 Trang | Y Tải lại":
        "A Select | B Exit | X Favorite | START Search | L1/R1 Source | L2/R2 Page | Y Reload",
    "Trang %d/%d · %d/%d%s": "Page %d/%d · %d/%d%s",
    "  ·  Đang tải thêm...": "  ·  Loading more...",
    # --- phat
    "TRỰC TIẾP": "LIVE",
    "Đang đệm...": "Buffering...",
    "◀▶ Tua 10s   ▲▼ Âm lượng   A Dừng/Phát   L1 R1 Tập trước sau   B Danh sách":
        "< > Seek 10s   ^ v Volume   A Pause/Play   L1 R1 Previous/Next   B List",
    "Lên/Xuống Đổi kênh    Trái/Phải Âm lượng    L1 R1 Đổi kênh    B Danh sách":
        "Up/Down Change channel    Left/Right Volume    L1 R1 Change channel    B List",
    # --- them kenh va phim
    "THÊM KÊNH VÀ PHIM": "ADD CHANNELS AND MOVIES",
    "Cách 1: chép file danh sách .m3u hoặc .m3u8 vào một trong các thư mục:":
        "Method 1: copy .m3u or .m3u8 playlist files into one of these folders:",
    "  /mnt/SDCARD/GiaiTri/tv     (kênh TV)": "  /mnt/SDCARD/GiaiTri/tv     (TV channels)",
    "  /mnt/SDCARD/GiaiTri/phim   (phim: hiện trong Kênh TV > Kênh phim, Phim lẻ, Phim bộ)":
        "  /mnt/SDCARD/GiaiTri/phim   (movies: shown in TV channels > Movie channels, Movies, Series)",
    "Cách 2: tạo file văn bản, mỗi dòng một danh sách:  Tên | https://link...":
        "Method 2: create a text file, one playlist per line:  Name | https://link...",
    "  data/tv_links.txt  và  data/phim_links.txt  (trong thư mục Relax/GiaiTri)":
        "  data/tv_links.txt  and  data/phim_links.txt  (in the Relax/GiaiTri folder)",
    "Danh sách M3U có group-title sẽ được chia theo nhóm (ví dụ Phim lẻ, Phim bộ).":
        "M3U playlists with group-title are split into groups (e.g. Movies, Series).",
    "Có tvg-logo trong M3U thì Phim lẻ / Phim bộ hiện poster; nhóm tên có 'phim bộ', 'series', 'tập' vào Phim bộ.":
        "If the M3U has tvg-logo, Movies and Series show posters; groups named 'phim bộ', 'series' or 'tập' go to Series.",
    "Mở lại mục là thấy danh sách mới.": "Reopen the item to see the new list.",
    "Chỉ thêm nguồn mà bạn có quyền xem.": "Only add sources you have the right to watch.",
    # --- tim phim: lich su va ket qua gan dung
    "Gõ tên phim mới": "Type a new movie name",
    "Nhập từ khóa": "Enter keywords",
    "Tìm lại": "Search again",
    "Xóa lịch sử tìm kiếm": "Clear search history",
    "Đã xóa lịch sử tìm kiếm": "Search history cleared",
    "Kết quả gần đúng": "Approximate results",

    # --- YouTube (tim + phat tren may, v1.5.2)
    "YouTube": "YouTube",
    "TÌM VIDEO YOUTUBE": "SEARCH YOUTUBE VIDEOS",
    "YOUTUBE": "YOUTUBE",
    "Bấm A hoặc START để tìm video YouTube.": "Press A or START to search YouTube videos.",
    "Tối đa %d video mỗi lần tìm": "Up to %d videos per search",
    "Cuộn xuống để tải thêm video": "Scroll down to load more videos",
    "A Xem | B Thoát | START Tìm | L2/R2 Trang | Y Tải lại": "A Watch | B Exit | START Search | L2/R2 Page | Y Reload",
    "Không phát được video YouTube. Kiểm tra WiFi.": "Cannot play the YouTube video. Check Wi-Fi.",
    "Mã video không hợp lệ.": "Invalid video ID.",
    "Video giới hạn độ tuổi, máy không phát được.": "Age-restricted video, this device cannot play it.",
    "Video riêng tư.": "Private video.",
    "Video cần đăng nhập, máy không phát được.": "This video needs sign-in, the device cannot play it.",
    "Video bị chặn ở khu vực của bạn.": "This video is blocked in your region.",
    "Video không phát được (bản quyền hoặc bị chặn).": "Video cannot be played (copyright or blocked).",
    "Video không tồn tại hoặc đã bị xóa.": "Video does not exist or was removed.",
    "Buổi phát trực tiếp chưa bắt đầu.": "The live stream has not started yet.",
    "Không lấy được luồng video. Thử video khác.": "Could not get the video stream. Try another video.",
    "Không thấy video nào.": "No videos found.",
    "Hết hạn mức YouTube trong ngày. Thử lại sau.": "YouTube daily quota reached. Try again later.",
    "Khóa YouTube API không hợp lệ. Kiểm tra youtube_key.txt.": "Invalid YouTube API key. Check youtube_key.txt.",
    "Khóa chưa được bật cho YouTube Data API v3 hoặc bị chặn.": "Key is not enabled for YouTube Data API v3 or is blocked.",
    "YouTube lỗi. Thử lại sau.": "YouTube error. Try again later.",
    "Không kết nối được YouTube. Kiểm tra WiFi.": "Cannot reach YouTube. Check Wi-Fi.",
    "YouTube trả dữ liệu không đọc được.": "YouTube returned unreadable data.",
    "Tìm video YouTube...": "Search YouTube videos...",
}
