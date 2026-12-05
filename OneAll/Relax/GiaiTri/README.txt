Giai tri - xem kenh TV va phim (One All v1.4.9)
Tim phim: go ten (hoac tu khoa: hoat hinh, kinh di, hai, tinh cam...). Lich su tim kiem luu 20 cau gan nhat: chon de tim lai, hoac xoa.
Ngon ngu: Cai dat > Ngon ngu (Tieng Viet / English), hoac bam SELECT / chon phim ngon ngu tren ban phim ao.
Mo: One All > tab Thu gian > Giai tri.  Can WiFi.

KENH TV: danh sach kenh cong khai (iptv-org, Free-TV). Len/Xuong hoac L1/R1 doi kenh, Trai/Phai am luong, B ve danh sach.
  KENH TV > KENH PHIM: kenh phim 24/7 (iptv-org) va cac kho phim Internet Archive dang danh sach (phim le, phim bo, hoat hinh, tai lieu...).
PHIM FREE (o man hinh chinh, gop Phim le + Phim bo): luoi poster 4x2 kieu PHIM FREE. Tab: Yeu thich, Moi cap nhat, Phim le, Phim bo, Hoat hinh, Tim kiem.
  D-pad di chuyen (len o hang dau -> thanh tab, Trai/Phai doi tab), A phat, X them/bo Yeu thich, START tim, L1/R1 doi NGUON, L2/R2 sang trang, Y tai lai.
  Nguon mien phi: Internet Archive (nhieu bo suu tap), Prelinger, Blender open movies + danh sach M3U cua ban (co tvg-logo thi hien poster).
  Khi phat: Trai/Phai tua 10s, L2/R2 tua 60s, A dung/phat, L1/R1 muc truoc/sau (phim bo tu sang tap ke).

YOUTUBE (v1.4.8): o man hinh chinh, muc YouTube: "Tim video YouTube" (go bang ban phim ao) hoac "Thinh hanh". A phat, B thoat, Trai/Phai tua 10s, L2/R2 tua 60s, A dung/phat. Video khong tu sang video ke. Can file yt-dlp-glibc trong runtime/giaitri/bin (hoac Apps/YouTube/bin); tim kiem khong can file nay.

TIM KIEM: hang "Tim phim" / "Tim kenh" o dau moi muc. Ban phim ao: A nhap, Y xoa, X dau cach, START tim, B huy.

THEM LINK CUA BAN
  1) Chep file .m3u / .m3u8 vao /mnt/SDCARD/GiaiTri/tv (kenh TV) hoac /mnt/SDCARD/GiaiTri/phim (phim)
  2) Hoac ghi vao data/tv_links.txt, data/phim_links.txt, moi dong:  Ten | https://link-danh-sach.m3u
  Danh sach co group-title duoc chia theo nhom. Chi them nguon ban co quyen xem.

Loi: xem /mnt/SDCARD/giaitri_debug.log. Doi nguon mac dinh: sua sources.json (se bi cap nhat de len khi OTA).

v1.4.6 (tach rieng): Giai tri KHONG dung chung voi TikTok nua. Tu chua du gfx.py, pad.py, mpvipc.py,
python3/mpv/pylib/font/error.jpg (trong thu muc Relax/GiaiTri). File overlay tam dung tien to gt_ov
(TikTok dung tt_ov), nen moi app chi don dep file cua minh. Du lieu va cache van nam trong Relax/GiaiTri/data.
