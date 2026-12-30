TikTok By Cau2abc - Trimui Brick Pro   (v6.6)
=============================================
CAI DAT: xoa ban cu, chep thu muc TikTokLite vao /mnt/SDCARD/Apps/ . Can WiFi.
Tu dong tim python3 (Apps/tctmusic/pyruntime) va mpv (RomCloud, WPE...).

KHOI DONG: man hinh mo dau 5 giay "TikTok By Cau2abc - Trimui Brick Pro" (tat/bat trong Cai dat > Giao dien).

DIEU KHIEN
  Can trai/phai      Tua 5s           Can len/xuong, L2/R2  Video truoc/sau
  A  Tam dung/phat   X  Thich (tim)   L1  Binh luan         R1  Tac gia (theo doi, tai, chia se)
  Y  Menu chinh      Start  Tim kiem (ban phim Telex tieng Viet)
  Select  Tro giup   Select+L2 Tai lai   Select+X Theo doi nhanh   Select+A Tat tieng
  Can phai len/xuong Am luong      B hoac Menu (2 lan)  Thoat

CHUC NANG: Danh cho ban, Dang theo doi, Kham pha chu de, Tim kiem (tu khoa / @tacgia / #hashtag),
  Da thich, Lich su xem, Binh luan, Ho so tac gia, Tai video ve /mnt/SDCARD/Downloads/TikTok,
  Chia se link (data/links.txt). Du lieu luu trong thu muc data/.
CAI DAT (Y > Cai dat): Video (xoay, khung hinh, do sang, tuong phan, bao hoa, gamma, toc do, chat luong,
  hieu nang, am luong), Giao dien (mau, che do Toi/Sang/AMOLED, do dam bang, co chu, kieu HUD),
  Nguon video (khu vuc, chu de, xao tron, bo qua da xem), Du lieu.

GHI CHU: mpv tren may khong nap duoc Lua nen toan bo giao dien duoc ve bang Python (pygame hoac Pillow,
  font Roboto kem theo, ho tro day du tieng Viet). Dang nhap QR luu phien vao data/session.json (Thich/Theo doi/Binh luan van luu tren may):
  "Thich" va "Theo doi" luu tren may. Loi: xem /mnt/SDCARD/tiktok_debug.log (dong "ui:" ghi backend ve giao dien).
Ep kieu hinh: tao file vo.txt chua 1 tu: sdl / fbdev / drm / gpu. Nut sai: tao padmap.txt ("btn 1 = a").

v6.2: timeout 30s, thu lai nhieu lan, log loi chi tiet (dong "api:" trong tiktok_debug.log), luu 40 video gan nhat de van xem duoc khi tikwm.com khong phan hoi.
v6.3: viet binh luan - mo Binh luan (L1) roi nhan X (hoac Start): ban phim Telex, A go, Start gui. R1 xoa binh luan cua ban.
  Luu y: khong dang nhap duoc TikTok nen binh luan CHI luu tren may (data/comments.json), hien dau danh sach cua video do.
v6.4: cuon nhanh hon - Cai dat > Video > "Chuyen nhanh sau": tu chuyen sang video ke tiep sau 4/6/10/15 giay (can bat "Tu chuyen video khi het"). Tai truoc 6 video (2 luong song song), nap them danh sach som hon nen khong phai cho khi cuon lien tuc.
v6.5: nguon du phong khi bi chan 403 (Cai dat > Nguon video, hoac data/mirror.txt); ly do loi tieng Viet tren man hinh; luu 40/100/200 video xem lai;
  goi y tim kiem tu video da thich/lich su; nut "Tai lai bang cach khac" (Menu Y); Tiet kiem pin (Cai dat > Video & am thanh, tu bat khi pin <=30%).

v6.7: dang nhap TikTok bang ma QR (Menu > Dang nhap TikTok, quet bang app TikTok tren dien thoai); co chu mac dinh 140% (100-200%) ap dung cho ca menu, ban phim, binh luan va thong tin tren man hinh phat.
v6.6: chay thang tu tab Thu gian cua One All (Relax/TikTokLite), khong chep sang Apps/. data/ (thich, lich su, cai dat) duoc giu khi cap nhat; tim wifi.sh cua One All dung cho vi tri moi.


v6.8: (One All v1.9.8) sau khi dang nhap QR thanh cong app VAO THANG giao dien BrickTok cua tai khoan (video cua toi, dang theo doi, ban be) thay vi quay ve danh sach video cong khai. Menu > TikTok cua toi > 'Mo TikTok cua toi' mo lai bat cu luc nao ma khong dang nhap lai. 'Dang nhap lai' / 'Dang xuat' deu xoa phien nen co buoc xac nhan.

v6.9: (One All v1.9.9) dang nhap lai that bai KHONG con lam mat phien cu (sao luu truoc, that bai thi tra ve); QR sap trong 25 giay dau thi tu thu lai 1 lan; may tat giua luc dang nhap lai thi lan mo sau tu tra phien cu.

v7.0: (One All v2.0.0) MUC MOI 'Video cua toi': xem video cua nick dang nhap ngay trong TikTok Lite (dung resolver + phien QR cua BrickTok, khong qua tikwm.com). Lan dau nhap ten kenh (@ten_kenh); doi o Tai khoan TikTok > Doi ten kenh. Chan doan: data/bricktok/btcore_debug.log.
v7.1: (One All v2.0.1) doi ten NXT_Retro_BrickTok -> TikTok_Cau2abc, chu "BrickTok" -> "TikTok Brick"; "TikTok Brick cua toi" mo bang giao dien TikTok Lite, dang nhap QR xong tu mo video cua toi; bat san resolver de vao nhanh hon.

v7.2: (One All v2.0.4) giao dien kieu TikTok: tab Dang theo doi | Danh cho ban tren dau, cot nut ben phai (avatar +, tim, binh luan, luu, chia se), chu thich goc duoi trai, thanh tab day co nut giua tim kiem. Cai dat gom 6 tab: Hinh anh, Phat, Giao dien, Nguon, Du lieu, Tai khoan. Doi kieu trong Cai dat > Giao dien > Kieu hien thi.

v7.3: (One All v2.0.7, ban va) dieu khien duoc thanh tab: Select+Trai/Phai = Ban be | Dang theo doi | Danh cho ban (Ban be va Dang theo doi la CUA TAI KHOAN dang nhap, lay qua resolver BrickTok nhu giao dien goc); Select+L1/R1 = Trang chu / Ban be / Da thich / Ho so (tab sang theo trang dang xem); Select+Y = Luu (tai video). TikTok Cau2abc (BrickTok) mac dinh mo bang giao dien TikTok Lite nay, dung chung userdata/phien dang nhap/cau hinh cua BrickTok; muon giao dien goc: Cai dat > Tai khoan > "Giao dien khi mo TikTok Cau2abc" = BrickTok goc. Khong co TikTok Lite hoac Lite loi thi tu chay bricktok.elf nhu cu.
