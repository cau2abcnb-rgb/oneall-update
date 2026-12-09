# Chim tổng quản (v1.7.4)

Icon chim nằm trên thanh đầu, giữa tên One All và pin/Wi-Fi.

## 1. Chim báo lỗi
- Cứ 15 giây One All đọc phần log mới của từng app và của chính One All (`*.log`, `*.out`, `*.err`, hoặc `.txt` có chữ err/crash, cả trong thư mục `logs/`).
- Mỗi lỗi được phân loại: thiếu thư viện `.so`, thiếu file, crash (segfault), lỗi Python, hết RAM, quá thời gian, không có quyền, lỗi chung.
- Báo cáo chi tiết nằm trong thư mục của từng app: `Apps/<Tên app>/ERROR_REPORT.txt`. Thẻ app trong tab Ứng dụng hiện dòng `⚠ n lỗi · ERROR_REPORT.txt`.
- Chim buồn khi có lỗi đang chờ. Lỗi được coi là đang chờ trong 30 phút sau khi phát hiện, trừ khi bạn đã mở báo cáo.

## 2. Cách dùng chim
- Trên trang bất kỳ, nhấn **Lên** khi đang ở đầu danh sách (hoặc đầu trang Dashboard). Chim được khoanh vàng.
- **A**: mở màn hình chat với chim.
- **X**: mở báo cáo lỗi của app đang chọn (hoặc app lỗi đầu tiên). Mở báo cáo là đã xem.
- **B** hoặc phím hướng: thoát chọn chim.

Trong màn hình chat: **A** nhắn tin (bàn phím ảo), **Lên/Xuống** cuộn, **X** xóa hội thoại, **B** thoát.

## 3. Nối chat AI (tùy chọn)
Máy Brick không giữ API key. Bạn chạy một proxy nhỏ trên PC hoặc máy khác trong cùng Wi-Fi.

1. Trên máy chạy proxy:
   ```
   ANTHROPIC_API_KEY=sk-ant-... python3 proxy_example.py 8787
   ```
2. Trên thẻ SD, tạo file `Apps/ONE_ALL/ai.conf` (dựa theo `ai.conf.example`):
   ```
   PROXY_URL=http://192.168.1.10:8787/chat
   MAX_TURNS_PER_DAY=30
   ```
   `MAX_TURNS_PER_DAY` là số tin nhắn tối đa mỗi ngày. Số lượt đã dùng nằm trong `Apps/ONE_ALL/.ai/usage.txt`.
3. Máy Brick cần có `curl` và `python3`. Nếu thiếu, chat sẽ báo rõ lỗi thay vì treo.

### Giao thức proxy
Máy Brick gửi `POST /chat` với JSON:
```json
{"system": "...", "max_tokens": 700, "messages": [{"role": "user", "content": "..."}]}
```
Proxy trả về `{"reply": "..."}` khi thành công, hoặc `{"error": "..."}` khi lỗi. Bạn có thể thay `proxy_example.py` bằng server của riêng mình miễn đúng giao thức này.

## 4. Các file liên quan
- `src/guard.cpp`: bộ quét và phân loại lỗi.
- `src/bird_logic.cpp`, `src/ui_bird.cpp`: cảm xúc và hình vẽ chim.
- `src/ui_ai.cpp`: chat, nối với bộ quét lỗi, và lối vào bằng nút.
- `scripts/ai_chat.sh`: gọi proxy, ghi kết quả vào `.ai/resp.txt`.
