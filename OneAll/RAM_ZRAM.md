# Tối ưu RAM và ZRAM an toàn trên máy 1 GB RAM

## 1. “RAM ảo” không làm tăng RAM vật lý

RAM vật lý vẫn là 1 GB. Linux có thể dùng một phần RAM làm **ZRAM**: các trang bộ nhớ được nén trong chính RAM rồi đưa vào thiết bị block ảo, thường dùng làm swap. ZRAM có thể làm hệ thống chứa được nhiều trang ít hoạt động hơn, nhưng dung lượng nén tùy dữ liệu; không thể bảo đảm tỷ lệ nén hoặc hiệu năng. ZRAM cũng tiêu tốn RAM thật để lưu dữ liệu nén và CPU để nén/giải nén. Game đang xử lý liên tục, texture/audio đã nén, video hoặc dữ liệu entropy cao thường nén kém.

**ZRAM không phải RAM nhanh hơn.** Khi hệ thống phải đọc một trang đã swap trong ZRAM, CPU phải giải nén nó; nếu liên tục swap-in/swap-out (thrashing), game có thể khựng mạnh. Con số `disksize=12G` chỉ là dung lượng logic của thiết bị swap, không phải 12 GB RAM thật sẵn có.

## 2. Phân biệt MemFree, MemAvailable và page cache

- `/proc/meminfo: MemFree` là RAM hoàn toàn chưa dùng; Linux thường dùng RAM nhàn rỗi làm page cache nên `MemFree` thấp không đồng nghĩa sắp hết RAM.
- `MemAvailable` là ước lượng kernel về dung lượng có thể cấp thêm mà không cần swap đáng kể; đây là chỉ số tốt hơn cho dashboard.
- `Cached`, `Buffers` và page cache có thể được thu hồi khi chương trình cần. Xóa cache thủ công thường chỉ làm chậm lần đọc file kế tiếp, không chữa được app leak hay thiếu working set.
- Không nên chạy `echo 3 > /proc/sys/vm/drop_caches` định kỳ. Nó không giải phóng bộ nhớ đang bị ứng dụng sử dụng và có thể làm game/app tải asset chậm hơn.

## 3. Thứ tự lựa chọn an toàn

1. Đo trước khi chỉnh: ghi nhận `MemAvailable`, OOM log, mức swap, nhiệt độ và hiện tượng khựng trong cùng một game/app.
2. Giảm nhu cầu RAM: đóng app nền không cần thiết, không giữ ảnh/ROM trùng lặp trong RAM, giới hạn cache, tránh nạp trước ROM lớn.
3. Nếu kernel đã có ZRAM và firmware đã cấu hình, **giữ cấu hình của firmware** trước tiên; không khởi tạo lại `zram0`, không `swapoff` thiết bị đang dùng khi RAM thấp.
4. Chỉ thử ZRAM bổ sung nếu kernel thực sự hỗ trợ (`/sys/block/zram0`, `/sys/block/zram0/comp_algorithm`, `zramctl`, `swapon --show`) và có đường quay lui. Trên máy 1 GB nên bắt đầu thận trọng, chẳng hạn thử 256–512 MiB logical size trong phiên kiểm thử; con số phù hợp phụ thuộc workload/kernel, không phải mức mặc định đảm bảo cho mọi máy.
5. Đo CPU/độ trễ sau thay đổi. Nếu CPU nóng hơn, âm thanh rè, game stutter hoặc swap-in/out liên tục thì tắt cấu hình thử nghiệm và khôi phục trạng thái trước đó.
6. Chỉ dùng swap trên SD như phương án dự phòng cuối: tốc độ thấp, độ trễ cao, ghi nhiều có thể tăng hao mòn. Không tạo swapfile 12 GB tự động trên thẻ người dùng.

Không áp dụng `vm.swappiness` theo con số chung cho mọi firmware. Giá trị tác dụng phụ thuộc kernel và workload. One All v1.0 chỉ **đọc trạng thái**, không ghi sysctl, không bật/tắt swap/ZRAM và không thay governor.

## 4. Vì sao nạp ROM vào “RAM ảo” thường không tăng tốc

- `read()` một ROM từ SD vào RAM tạo bản sao chiếm RAM vật lý; nếu memory pressure cao, các trang có thể bị đẩy vào swap/ZRAM rồi phải giải nén lại, khiến kết quả chậm hơn đọc file trực tiếp.
- Kernel đã dùng RAM trống làm page cache; lần đọc lại ROM có thể đã được cache tự nhiên.
- Nạp trước chỉ hợp lý khi file nhỏ và `MemAvailable` còn dư rõ rệt sau khi dành headroom cho launcher, core, framebuffer, audio và save state. Phải giới hạn theo kích cỡ file, kiểm tra dung lượng trước khi cấp phát, hủy preload khi thiếu bộ nhớ và benchmark từng core.
- ROM disc lớn (PS1/PSP/Dreamcast) nên thường để core đọc trực tiếp từ filesystem; không giữ toàn bộ ảnh đĩa trong RAM chỉ vì có swap.

## 5. Cách quan sát thủ công (chỉ đọc)

```sh
cat /proc/meminfo | grep -E 'MemTotal|MemAvailable|MemFree|Cached|SwapTotal|SwapFree'
cat /proc/swaps
cat /sys/block/zram0/disksize 2>/dev/null
cat /sys/block/zram0/mm_stat 2>/dev/null
cat /sys/block/zram0/comp_algorithm 2>/dev/null
```

Nếu các node không tồn tại, điều đó không chứng minh máy hỏng; kernel/firmware có thể không cung cấp ZRAM. Không chạy lệnh `swapon`, `swapoff`, ghi vào sysfs hoặc tạo file swap trên máy thật trước khi xác minh recovery và sao lưu dữ liệu.

## 6. Đo mức dùng của One All

`<10 MB RAM` không thể cam kết chỉ từ ngôn ngữ C++. SDL2, SDL_ttf, font glyph cache, renderer và framebuffer đều có footprint. Hãy đo RSS thực tế sau khi UI ổn định bằng `/proc/<pid>/status` (`VmRSS`) trên đúng build ARM64/firmware; ghi riêng mức idle và lúc quét app. Bản này cache dashboard 1 giây và danh sách app 2 giây, giảm I/O lặp, nhưng vẫn phải benchmark trên thiết bị mục tiêu.
