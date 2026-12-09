#!/bin/sh
# Chim tổng quản (bước 4): gửi .ai/req.json tới proxy AI, ghi câu trả lời vào .ai/resp.txt.
# Máy không giữ API key: key nằm trên proxy của bạn (xem CHIM_TONG_QUAN.md).
# Thoát 0 khi có phản hồi; nội dung bắt đầu bằng "LOI:" nếu có lỗi.
HOME_DIR="${ONEALL_HOME:-$(cd "$(dirname "$0")/.." && pwd)}"
AI="$HOME_DIR/.ai"
OUT="$AI/resp.txt"
mkdir -p "$AI"

URL=$(sed -n 's/^PROXY_URL=//p' "$HOME_DIR/ai.conf" 2>/dev/null | tr -d '\r' | head -n 1)
if [ -z "$URL" ]; then
  echo "LOI: chưa đặt PROXY_URL trong ai.conf" > "$OUT"; exit 2
fi
if [ ! -f "$AI/req.json" ]; then
  echo "LOI: thiếu yêu cầu .ai/req.json" > "$OUT"; exit 2
fi
if ! command -v curl >/dev/null 2>&1; then
  echo "LOI: máy chưa có curl" > "$OUT"; exit 3
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "LOI: máy chưa có python3 để đọc phản hồi" > "$OUT"; exit 3
fi

RAW="$AI/raw.json"
curl -s -m 90 -X POST -H "Content-Type: application/json" --data-binary @"$AI/req.json" "$URL" > "$RAW" 2>/dev/null
RC=$?
if [ "$RC" -ne 0 ]; then
  echo "LOI: không kết nối được proxy (curl mã $RC)" > "$OUT"; exit 4
fi

python3 - "$RAW" > "$OUT" 2>/dev/null <<'PYEOF'
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as f:
        d = json.load(f)
    r = d.get("reply")
    if isinstance(r, str) and r.strip():
        sys.stdout.write(r.strip())
    else:
        sys.stdout.write("LOI: " + str(d.get("error", "proxy không trả lời"))[:300])
except Exception:
    sys.stdout.write("LOI: phản hồi của proxy không hợp lệ")
PYEOF
exit 0
