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
T = ['Suy nghĩ cuộc đời' + '.' * n for n in range(1, 5)] + MUSE
F = ImageFont.truetype('assets/DejaVuSans.ttf', 21)
W, H = int(max(F.getlength(l) for t in T for l in t.split('\n'))) + 36, 68
# v2.0.7: NỀN TRONG SUỐT THẬT (kính mờ) - app/icon phía sau vẫn thấy rõ. chimbay còn nhân thêm BUB_ALPHA (0.78) lúc vẽ.
BG = (8, 16, 34, 100)          # nền tối, chỉ ~39% đặc (~30% sau khi nhân BUB_ALPHA)
EDGE = (255, 255, 255, 190)    # viền sáng mảnh cho khung nhìn rõ
INK, OUT = (255, 255, 255, 255), (0, 0, 0, 235)   # chữ trắng có viền đen mảnh: đọc được trên mọi nền
sheet = Image.new('RGBA', (W, H * len(T)), (0, 0, 0, 0))
x0 = (W - int(F.getlength(T[3]))) // 2          # khung "suy nghĩ": chữ đứng yên, chỉ thêm chấm
for i, t in enumerate(T):
    y = i * H
    plate = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((1, 1, W - 2, H - 2), 20, fill=BG, outline=EDGE, width=2)
    txt = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
    L = t.split('\n')
    for n, l in enumerate(L):
        x = x0 if i < 4 else (W - int(F.getlength(l))) // 2
        d.text((x, H // 2 + (n * 2 - len(L) + 1) * 14), l, font=F, fill=INK, anchor='lm', stroke_width=2, stroke_fill=OUT)
    sheet.paste(Image.alpha_composite(plate, txt), (0, y))      # alpha_composite: giữ đúng độ trong suốt của nền
open('chimbay/bubble.raw', 'wb').write(struct.pack('<II', *sheet.size) + sheet.tobytes('raw', 'BGRA'))
print(sheet.size)
