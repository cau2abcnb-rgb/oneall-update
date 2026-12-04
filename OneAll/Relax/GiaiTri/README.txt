Giai tri - xem kenh TV va phim (One All v1.4.5)
Mo: One All > tab Thu gian > Giai tri.  Can WiFi.

KENH TV: danh sach kenh cong khai (iptv-org). Len/Xuong hoac L1/R1 doi kenh, Trai/Phai am luong, B ve danh sach.
PHIM: phim mien phi hop phap tu Internet Archive. Trai/Phai tua 10s, L2/R2 tua 60s, A dung/phat, L1/R1 muc truoc/sau.

TIM KIEM: hang "Tim phim" / "Tim kenh" o dau moi muc. Ban phim ao: A nhap, Y xoa, X dau cach, START tim, B huy.

THEM LINK CUA BAN
  1) Chep file .m3u / .m3u8 vao /mnt/SDCARD/GiaiTri/tv (kenh TV) hoac /mnt/SDCARD/GiaiTri/phim (phim)
  2) Hoac ghi vao data/tv_links.txt, data/phim_links.txt, moi dong:  Ten | https://link-danh-sach.m3u
  Danh sach co group-title duoc chia theo nhom. Chi them nguon ban co quyen xem.

Loi: xem /mnt/SDCARD/giaitri_debug.log. Doi nguon mac dinh: sua sources.json (se bi cap nhat de len khi OTA).

v1.4.5 (tach rieng): Giai tri KHONG dung chung voi TikTok nua. Tu chua du gfx.py, pad.py, mpvipc.py,
python3/mpv/pylib/font/error.jpg (trong thu muc Relax/GiaiTri). File overlay tam dung tien to gt_ov
(TikTok dung tt_ov), nen moi app chi don dep file cua minh. Du lieu va cache van nam trong Relax/GiaiTri/data.
