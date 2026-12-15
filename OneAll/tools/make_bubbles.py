# Dựng chimbay/bubble.raw. Sửa câu gợi ý ở TIPS rồi chạy: python3 tools/make_bubbles.py  (cần Pillow)
# Đổi SỐ câu thì sửa TIP_N trong chimbay/chimbay.c và dịch lại.
import os, struct
from PIL import Image, ImageDraw, ImageFont
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
MUSE = [   # mỗi câu hai dòng; đổi SỐ câu thì sửa MUSE_N trong chimbay.c
    'Đời người vội quá,\nchim đậu một chút thôi', 'Bay mãi rồi cũng\nmuốn về tổ ấm',
    'Sống chậm một chút\ncũng đâu có sao', 'Cánh mỏi thì nghỉ,\nđừng cố quá mà',
    'Ít thóc mà vui\ncòn hơn nhiều mà lo', 'Gió ngược mới biết\ncánh mình khỏe',
    'Chuyện hôm qua,\nthả theo gió đi', 'Trời rộng thế kia,\nbuồn làm chi lâu',
    'Được mất ở đời\nnhư lông rụng lại mọc', 'Có chỗ để đậu\nlà vui rồi',
]
T = ['Suy nghĩ' + '.' * n for n in range(1, 5)] + MUSE
F = ImageFont.truetype('assets/DejaVuSans.ttf', 21)
W, H = int(max(F.getlength(l) for t in T for l in t.split('\n'))) + 36, 68
sheet = Image.new('RGBA', (W, H * len(T)), (0, 0, 0, 0))
x0 = (W - int(F.getlength(T[3]))) // 2          # khung "suy nghĩ": chữ đứng yên, chỉ thêm chấm
for i, t in enumerate(T):
    d = ImageDraw.Draw(sheet); y = i * H
    d.rounded_rectangle((1, y + 1, W - 2, y + H - 2), 20, fill=(255, 255, 255, 255), outline=(40, 60, 90, 255), width=2)
    L = t.split('\n')
    for n, l in enumerate(L):
        x = x0 if i < 4 else (W - int(F.getlength(l))) // 2
        d.text((x, y + H // 2 + (n * 2 - len(L) + 1) * 14), l, font=F, fill=(25, 35, 55, 255), anchor='lm')
open('chimbay/bubble.raw', 'wb').write(struct.pack('<II', *sheet.size) + sheet.tobytes('raw', 'BGRA'))
print(sheet.size)
