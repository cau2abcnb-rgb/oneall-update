// Kiểm thử chimbay.c trên máy tính (v1.9.2): chỉ hiện khi thấy icon One All, ẩn ở màn khác, trả nền đúng từng điểm ảnh;
// chu kỳ bay 10-15 giây rồi đậu 30 giây; đường bay liền mạch, cất/hạ cánh đúng chỗ đậu; icon vẫn nhận ra khi chim bay đè lên.
// Chạy: cd chimbay && gcc -O2 -DCHIM_LIB -I. ../tests/chimbay_test.c -o /tmp/chimbay_test -lm && /tmp/chimbay_test
#ifndef CHIM_LIB
#define CHIM_LIB
#endif
#include "chimbay.c"
static int fails = 0, passes = 0;
#define CK(c, msg) do { if (c) ++passes; else { ++fails; printf("FAIL: %s\n", msg); } } while (0)
enum { W = 1024, H = 768, IW = 256, IH = 192 };
static uint32_t fb[W * H], clean[W * H];
static uint8_t icon[IW * IH * 4];
static void rect(int x0, int y0, int x1, int y1, int r, int g, int b) {
  for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) { uint8_t *p = icon + (y * IW + x) * 4; p[0] = r; p[1] = g; p[2] = b; p[3] = 255; }
}
static void menu(int with, int ix, int iy, int w) {          // menu giả: các ô cùng tông màu + (tùy chọn) ô One All
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    uint32_t v = 0xFF101830u + (uint32_t)(y / 12);
    if ((x % 250) > 40 && (x % 250) < 220 && (y % 210) > 60 && (y % 210) < 190) v = 0xFF0E1A3Au;
    fb[y * W + x] = v;
  }
  if (with) {
    int h = w * IH / IW;
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
      const uint8_t *q = icon + ((y * IH / h) * IW + x * IW / w) * 4;
      if (q[3]) fb[(iy + y) * W + ix + x] = 0xFF000000u | ((uint32_t)q[0] << 16) | ((uint32_t)q[1] << 8) | q[2];
    }
  }
  memcpy(clean, fb, sizeof fb);
}
int main(void) {
  rect(0, 0, IW, IH, 70, 170, 255); rect(8, 8, IW - 8, IH - 8, 14, 26, 58);
  rect(50, 30, 100, 140, 60, 150, 255); rect(120, 60, 200, 100, 255, 255, 255); rect(70, 150, 190, 172, 110, 190, 255);
  Img fly; memset(&fly, 0, sizeof fly); static Flap flap; static TplSet ts;
  CK(load_raw("fly.raw", &fly) && flap_build(&fly, &flap), "doc fly.raw");
  tpl_set_add(&ts, icon, IW, IH); CK(ts.n > 20, "dung mau icon");
  Eng e; memset(&e, 0, sizeof e); e.fb = (uint8_t *)fb; e.W = W; e.H = H; e.stride = W * 4; e.pages = 1; e.rs = 16; e.gs = 8; e.bs = 0; e.rgbmask = 0xFFFFFFu;
  Scene sc; memset(&sc, 0, sizeof sc);
  const int cases[][3] = {{300, 300, 180}, {77, 203, 96}, {640, 420, 224}};
  for (int i = 0; i < 3; i++) {
    Hit h; memset(&h, 0, sizeof h);
    menu(1, cases[i][0], cases[i][1], cases[i][2]);
    int found = tpl_find(&e, fb, &ts, &h); CK(found, "tim thay o One All");
    if (!found) continue;
    CK(abs(h.x - cases[i][0]) <= 4 && abs(h.y - cases[i][1]) <= 4, "dung vi tri");
    build_perch(&sc, &flap, &e, &h); eng_present(&e, &sc);
    CK(memcmp(fb, clean, sizeof fb) != 0, "co ve chim");
    CK(tpl_still_there(&e, fb, &h), "chim khong che mat dau hieu nhan dien");
    eng_present(&e, NULL); CK(memcmp(fb, clean, sizeof fb) == 0, "an chim: nen y nguyen");
    menu(0, 0, 0, 0); CK(!tpl_still_there(&e, fb, &h), "doi tab: bao mat icon");
    Hit n; memset(&n, 0, sizeof n); CK(!tpl_find(&e, fb, &ts, &n), "tab khong co One All: khong nhan nham");
  }

  // ---- Chu kỳ (v1.9.4): bay ĐÚNG 10 giây -> đậu đúng 30 giây -> bay lại
  {
    int exact = 1;
    for (uint32_t seed = 1; seed <= 500; seed++) {
      Cycle c; memset(&c, 0, sizeof c); c.rng = seed * 2654435761u; cyc_fly(&c, 0.0);
      if (fabs(c.len - 10.0) > 1e-9) exact = 0;
    }
    CK(exact, "moi luot bay dung 10 giay (khong ngau nhien)");
    Cycle c; memset(&c, 0, sizeof c); c.rng = 12345; cyc_fly(&c, 100.0);
    double flen = c.len, t1 = -1, t2 = -1; int phase = 0;
    for (double now = 100.0; now < 200.0 && phase < 2; now += 0.01) {
      if (cyc_tick(&c, now)) {
        if (phase == 0) { t1 = now - 100.0; CK(!c.flying, "het bay thi chuyen sang dau"); }
        else { t2 = now - 100.0; CK(c.flying, "het dau thi bay lai"); }
        phase++;
      }
    }
    CK(phase == 2, "chu ky chay du bay -> dau -> bay");
    CK(fabs(t1 - flen) < 0.02, "bay dung do dai da boc");
    CK(fabs((t2 - t1) - 30.0) < 0.02, "dau dung 30 giay");
  }

  // ---- Đường bay: cất cánh/hạ cánh đúng chỗ đậu, liền mạch, trong màn hình, có vỗ cánh
  {
    menu(1, 300, 300, 180);
    Hit h; memset(&h, 0, sizeof h); CK(tpl_find(&e, fb, &ts, &h), "tim o One All cho duong bay");
    Pose home; perch_pose(&h, &home);
    for (int li = 100; li <= 100; li += 25) for (int d = -1; d <= 1; d += 2) {
      double len = li / 10.0, worst = 0, dmin = 99, dmax = -99; int n = 0, inside = 1; Pose pr; memset(&pr, 0, sizeof pr);
      for (double t = 0; t <= len + 1e-9; t += 1.0 / 60.0) {
        Pose p; fly_pose(&e, &h, t, len, d, &p);
        if (n) { double st = hypot(p.x - pr.x, p.y - pr.y); if (st > worst) worst = st; }
        if (p.x < 40 || p.x > W - 40 || p.y < 40 || p.y > H - 40) inside = 0;
        if (t > 3.0 && t < len - 3.0) { if (p.deg < dmin) dmin = p.deg; if (p.deg > dmax) dmax = p.deg; }
        pr = p; n++;
      }
      Pose a, b; fly_pose(&e, &h, 0.0, len, d, &a); fly_pose(&e, &h, len, len, d, &b);
      CK(fabs(a.x - home.x) < 0.01 && fabs(a.y - home.y) < 0.01 && fabs(a.scale - home.scale) < 1e-9 && a.deg == kRestDeg && a.ang == 0.0, "cat canh: dung tu the dau");
      CK(fabs(b.x - home.x) < 0.01 && fabs(b.y - home.y) < 0.01 && fabs(b.scale - home.scale) < 1e-9 && b.deg == kRestDeg && b.ang == 0.0, "ha canh: dung cho dau, canh xep");
      CK(worst < 12.0, "duong bay lien mach (khong nhay vot)");
      CK(inside, "chim bay trong man hinh");
      { Pose m; double far = 0; for (double t = 0; t <= len; t += 0.05) { fly_pose(&e, &h, t, len, d, &m); double q = hypot(m.x - (h.x + h.t->cx), m.y - (h.y + h.t->h * 0.5)); if (q > far) far = q; }
        CK(far < 420.0, "chim luon quanh icon One All"); }
      CK(dmax - dmin >= 40.0, "co vo canh khi bay");
    }
  }

  // ---- Bay trên menu có MainUI thỉnh thoảng vẽ đè: ẩn chim xong thì nền phải y nguyên từng điểm ảnh
  {
    menu(1, 300, 300, 180);
    Hit h; memset(&h, 0, sizeof h); CK(tpl_find(&e, fb, &ts, &h), "tim o One All cho bay tren menu");
    Scene s2; memset(&s2, 0, sizeof s2); uint32_t rs = 99; int frames = 0, icon_ok = 1;
    for (double t = 0; t <= 12.5; t += 1.0 / 60.0, frames++) {
      Pose p; fly_pose(&e, &h, t, 12.5, 1.0, &p);
      build_bird(&s2, &flap, &e, &p); eng_present(&e, &s2);
      if (!tpl_still_there_u(&e, fb, &h, &e.pg[0].s[e.pg[0].cur])) icon_ok = 0;
      if (frames % 7 == 0) {                                   // MainUI vẽ đè một khối ngay quanh chim (ngoài vùng icon)
        int bx = (int)p.x - 30 + (int)(rnd01(&rs) * 60), by = (int)p.y - 30 + (int)(rnd01(&rs) * 60);
        uint32_t col = 0xFF000000u | ((uint32_t)(rnd01(&rs) * 16777215.0) & 0xFFFFFFu);
        for (int y = by; y < by + 14; y++) for (int x = bx; x < bx + 14; x++) {
          if (x < 0 || y < 0 || x >= W || y >= H) continue;
          if (x >= h.x - 4 && x < h.x + h.t->w + 4 && y >= h.y - 4 && y < h.y + h.t->h + 4) continue;   // không đè lên icon
          fb[y * W + x] = col; clean[y * W + x] = col;
        }
      }
    }
    CK(frames > 700, "bay du so khung");
    CK(icon_ok, "suot luot bay (ke ca luc de len icon) van nhan ra icon");
    eng_present(&e, NULL); CK(memcmp(fb, clean, sizeof fb) == 0, "bay xong an chim: nen y nguyen tung diem anh");
  }

  // ---- Chim đè kín giữa icon: vẫn thấy icon. Rồi MainUI đổi sang tab khác: phải báo mất icon dù chim vẫn đang đè lên chỗ đó
  {
    menu(1, 300, 300, 180);
    Hit h; memset(&h, 0, sizeof h); CK(tpl_find(&e, fb, &ts, &h), "tim o One All cho chim de len");
    Pose p; perch_pose(&h, &p); p.x = h.x + h.t->w / 2.0; p.y = h.y + h.t->h / 2.0; p.scale = 0.9; p.deg = 2.0; p.ang = 8.0;
    Scene s3; memset(&s3, 0, sizeof s3); build_bird(&s3, &flap, &e, &p); eng_present(&e, &s3);
    CK(memcmp(fb, clean, sizeof fb) != 0, "chim da ve de len icon");
    CK(tpl_still_there_u(&e, fb, &h, &e.pg[0].s[e.pg[0].cur]), "chim de len icon: van thay icon");
    menu(0, 0, 0, 0);                                           // MainUI vẽ lại cả màn hình (sang mục Game)
    CK(!tpl_still_there_u(&e, fb, &h, &e.pg[0].s[e.pg[0].cur]), "doi tab luc chim dang de len icon: bao mat icon");
    eng_present(&e, NULL); CK(memcmp(fb, clean, sizeof fb) == 0, "doi tab roi an chim: man hinh moi y nguyen");
  }

  printf("chimbay: %d dat, %d loi\n", passes, fails);
  return fails ? 1 : 0;
}
