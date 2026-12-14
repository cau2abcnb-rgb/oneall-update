# Dựng chimbay/bubble.raw. Sửa câu gợi ý ở TIPS rồi chạy: python3 tools/make_bubbles.py  (cần Pillow)
# Đổi SỐ câu thì sửa TIP_N trong chimbay/chimbay.c và dịch lại.
import os, struct
from PIL import Image, ImageDraw, ImageFont
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TIPS = [
    'Gợi ý: mở One All xem báo cáo lỗi',
    'Gợi ý: máy chậm? Kiểm tra RAM nhé',
    'Gợi ý: thẻ sắp đầy thì dọn bớt nhé',
    'Gợi ý: nhớ lưu game trước khi thoát',
    'Gợi ý: sao lưu thẻ nhớ định kỳ nhé',
    'Chơi lâu rồi, nghỉ mắt chút nha!',
]
T = ['Đang suy nghĩ' + '.' * n for n in range(1, 5)] + ['Mọi thứ đều ổn!', 'Đã sửa lỗi nhỏ xong!', 'Lỗi khó: báo chủ nhân!'] + TIPS
F = ImageFont.truetype('assets/DejaVuSans.ttf', 26)
W, H = max(380, int(max(F.getlength(t) for t in T)) + 44), 60
sheet = Image.new('RGBA', (W, H * len(T)), (0, 0, 0, 0))
x0 = (W - int(F.getlength(T[3]))) // 2          # khung "suy nghĩ": chữ đứng yên, chỉ thêm chấm
for i, t in enumerate(T):
    d = ImageDraw.Draw(sheet); y = i * H
    d.rounded_rectangle((2, y + 2, W - 3, y + H - 3), 24, fill=(255, 255, 255, 245), outline=(40, 60, 90, 255), width=3)
    d.text((x0 if i < 4 else (W - int(F.getlength(t))) // 2, y + H // 2), t, font=F, fill=(25, 35, 55, 255), anchor='lm')
open('chimbay/bubble.raw', 'wb').write(struct.pack('<II', *sheet.size) + sheet.tobytes('raw', 'BGRA'))
print(sheet.size)
