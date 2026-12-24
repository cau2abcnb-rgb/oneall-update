# Vẽ chim dạng rồng / phượng (161x128, cánh ngoài vùng x 56..105 để chimbay xoay được). python3 tools/make_skins.py
import os, struct
from PIL import Image, ImageDraw
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
for name,body,wing,tip,out in (('rong',(46,170,96),(28,120,88),(250,205,70),(10,50,35)),('phuong',(232,70,40),(250,140,30),(255,214,70),(100,20,10))):
    S=4; im=Image.new('RGBA',(161*S,128*S)); d=ImageDraw.Draw(im)
    P=lambda pts,c: d.polygon([(x*S,y*S) for x,y in pts],fill=c,outline=out,width=2*S)
    E=lambda b,c: d.ellipse([v*S for v in b],fill=c,outline=out,width=2*S)
    L=[(58,52),(34,18),(4,14),(18,38),(8,48),(28,56),(22,70),(58,68)] if name=='rong' else [(58,54),(36,24),(2,12),(12,28),(4,34),(18,44),(10,52),(30,62),(58,68)]
    P(L,wing); P([(161-x,y) for x,y in L],wing)
    if name=='rong':
        P([(74,90),(92,92),(100,108),(116,112),(112,100),(126,116),(108,122),(84,112)],body)
        P([(66,30),(54,6),(76,24)],tip); P([(95,30),(107,6),(85,24)],tip)
    else:
        for x,y in ((58,122),(80,127),(103,122)): P([(74,86),(87,86),(x+5,y-8),(x,y),(x-5,y-8)],wing); E((x-4,y-12,x+4,y-4),tip)
        for x,y in ((68,4),(80,0),(92,4)): P([(77,28),(x,y),(84,28)],tip)
    E((60,46,101,98),body); E((69,60,92,96),tip); E((59,18,102,60),body)
    for x in (70,91): E((x-6,30,x+6,43),(255,255,255)); E((x-2,33,x+3,40),(20,20,20))
    P([(73,45),(88,45),(80.5,56)],tip)
    b=im.resize((161,128),Image.LANCZOS); b.save(f'/tmp/{name}.png')
    open(f'chimbay/fly_{name}.raw','wb').write(struct.pack('<II',161,128)+b.tobytes('raw','BGRA'))
