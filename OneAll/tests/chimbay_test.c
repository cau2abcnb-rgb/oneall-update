// Kiểm thử chimbay.c trên máy tính (khung hình giả, MainUI giả vẽ đè): không nhấp nháy, trả nền đúng, đường bay/đậu đúng.
// Chạy: cd chimbay && gcc -O2 -DCHIM_LIB -I. ../tests/chimbay_test.c -o /tmp/chimbay_test -lm && /tmp/chimbay_test [thư_mục_ảnh_xuất]
#ifndef CHIM_LIB
#define CHIM_LIB
#endif
#include "chimbay.c"
static int fails = 0, passes = 0;
#define CK(c, msg) do { if (c) ++passes; else { ++fails; printf("FAIL: %s\n", msg); } } while (0)

enum { W = 1024, H = 768, PG = 3 };
static uint32_t menu[PG][W * H];                              // "sự thật": nội dung MainUI đã vẽ lên từng trang
static uint32_t menu_px(int x, int y, int frame) {            // nền giả có chi tiết (lưới ô app + nhiễu), đổi theo khung
  uint32_t r = (uint32_t)(20 + (x * 7 + frame * 17) % 40), g = (uint32_t)(30 + (y * 5) % 50), b = (uint32_t)(60 + ((x ^ y) + frame * 17) % 90);
  int tx = (x - 85) / 107, ty = (y - 160) / 120;
  if (x >= 85 && y >= 160 && tx < 7 && ty < 3 && (x - 85) % 107 < 96 && (y - 160) % 120 < 100) { r += 60; g += 60; b += 40; }
  // byte alpha của fb đổi theo từng lần MainUI vẽ: một giá trị MainUI vẽ mới không thể trùng giá trị chim đã vẽ (tránh trùng ngẫu nhiên làm sai phép kiểm)
  return (uint32_t)((frame * 37) & 0xFF) << 24 | (r << 16) | (g << 8) | b;
}
static void menu_paint(Eng *e, int page, int frame, int x0, int y0, int w, int h) {
  for (int y = y0; y < y0 + h && y < H; y++) for (int x = x0; x < x0 + w && x < W; x++) {
    uint32_t v = menu_px(x, y, frame); menu[page][y * W + x] = v; ((uint32_t *)(e->fb + (size_t)page * H * e->stride))[y * (e->stride / 4) + x] = v;
  }
}
static void dump(Eng *e, int page, const char *dir, const char *name) {
  if (!dir) return;
  char pth[256]; snprintf(pth, sizeof pth, "%s/%s.ppm", dir, name);
  FILE *f = fopen(pth, "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H);
  uint32_t *b = (uint32_t *)(e->fb + (size_t)page * H * e->stride);
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { uint32_t v = b[y * (e->stride / 4) + x]; fputc((v >> 16) & 255, f); fputc((v >> 8) & 255, f); fputc(v & 255, f); }
  fclose(f);
}

int main(int argc, char **argv) {
  const char *outdir = argc > 1 ? argv[1] : NULL;
  Assets as; memset(&as, 0, sizeof as);
  static const char *nm[6] = {"", "b1.raw", "b2.raw", "b3.raw", "b4.raw", "b5.raw"};
  CK(load_raw("fly.raw", &as.fly) && load_raw("talk.raw", &as.talk), "doc fly/talk");
  for (int i = 1; i <= 5; i++) CK(load_raw(nm[i], &as.b[i]), "doc bong bong");
  CK(flap_build(&as.fly, &as.flap) && flap_build(&as.talk, &as.flapTalk), "dung khung vo canh");

  Eng e; memset(&e, 0, sizeof e);
  e.W = W; e.H = H; e.stride = W * 4; e.pages = PG; e.rs = 16; e.gs = 8; e.bs = 0; e.rgbmask = 0x00FFFFFFu;
  e.fb = (uint8_t *)calloc((size_t)e.stride * H * PG, 1);
  for (int p = 0; p < PG; p++) menu_paint(&e, p, 0, 0, 0, W, H);

  Cfg cfg; memset(&cfg, 0, sizeof cfg); cfg.W = W; cfg.H = H; cfg.fly_s = 10; cfg.perch_s = 30; cfg.px = 210; cfg.py = 274;
  const double cyc = cfg.fly_s + cfg.perch_s;

  // ---- 1. đường bay: liên tục, trong màn hình, đúng 10 giây bay rồi đậu đúng chỗ 30 giây, cánh vỗ khi bay và xếp khi đậu
  Pose prev = pose_at(&cfg, 0); int contOk = 1, inScr = 1, perchOk = 1, flyFlap = 0, restOk = 1; double maxStep = 0, startDist = 0;
  double hx = cfg.px, hy = cfg.py - 0.5 * kSprH * kPerchScale + 4;
  startDist = hypot(prev.cx - hx, prev.cy - hy);
  double lo = 1e9, hi = -1e9, wprev = wing_deg(&prev, 0);
  for (int i = 1; i <= (int)(cyc * 100); i++) {
    double t = i * 0.01; Pose p = pose_at(&cfg, t);
    double st = hypot(p.cx - prev.cx, p.cy - prev.cy); if (st > maxStep) maxStep = st;
    if (st > 7.5 || fabs(p.sc - prev.sc) > 0.02 || fabs(p.ang - prev.ang) > 1.5) contOk = 0;
    double w = wing_deg(&p, t);
    if (t < cfg.fly_s - 1.4 && t > 1.0) { if (w < lo) lo = w; if (w > hi) hi = w; }
    if (fabs(w - wprev) > 13.0) restOk = 0;                   // cánh không giật nhảy giữa hai khung 10 ms
    wprev = w;
    double hw = as.fly.w * p.sc * 0.5, hh = as.fly.h * p.sc * 0.5;
    if (p.cx - hw < 0 || p.cx + hw > W || p.cy - hh < 0 || p.cy + hh > H) inScr = 0;
    if (t >= cfg.fly_s + 0.001) { if (hypot(p.cx - hx, p.cy - hy) > 1e-6 || p.ff != 0 || fabs(wing_deg(&p, t) - kRestDeg) > 1e-9) perchOk = 0; }
    prev = p;
  }
  (void)flyFlap;
  CK(startDist < 1e-6, "bat dau tai cho dau (chim cat canh tu o)");
  CK(contOk, "duong bay lien tuc (khong nhay vi tri/co/goc)");
  CK(maxStep < 7.5, "toc do toi da hop ly (<750 px/s)");
  CK(inScr, "chim luon nam trong man hinh");
  CK(perchOk, "tu giay 10 den het chu ky chim dau yen dung cho va xep canh");
  CK(restOk, "canh khong giat");
  CK(hi - lo > 40.0, "khi bay canh vo bien do lon (>40 do)");
  Pose at10 = pose_at(&cfg, cfg.fly_s - 0.001); CK(hypot(at10.cx - hx, at10.cy - hy) < 3.0, "het 10 giay chim vua ha canh xuong dung o One All");
  Pose a5 = pose_at(&cfg, 5.0); CK(a5.ff > 0.99 && (fabs(a5.cx - W / 2.0) > 100 || fabs(a5.cy - H * 0.43) > 50), "giua pha bay dang vong quanh khu app");
  Pose pe = pose_at(&cfg, cfg.fly_s + 29.9); CK(!(pe.ff > 0), "giay thu 39.9 van dang dau");
  Pose nx = pose_at(&cfg, fmod(cyc + 0.5, cyc)); CK(nx.ff > 0, "sau 30 giay dau thi bay tiep");

  // ---- 2. không nhấp nháy dưới MainUI giả vẽ đè (đổi trang, vẽ lại từng phần, vẽ cả màn hình)
  Scene sc; memset(&sc, 0, sizeof sc);
  int pbx0 = 0, pby0 = 0, pbx1 = 0, pby1 = 0; double vt = 0; int frame = 0; long bad_cov = 0, bad_out = 0, checks = 0, bgflash = 0; unsigned rng = 12345;
  const char *names[] = {"t00_cat_canh", "t02_bay", "t05_bay", "t09_ha_canh", "t12_dau", "t20_dau"};
  double dumpAt[] = {0.35, 2.0, 5.0, 9.4, 12.0, 20.0}; int di = 0;
  for (int step = 0; step < (int)(cyc * 2 * 60); step++) {
    vt += 1.0 / 60; frame++;
    // MainUI giả: trang (frame%PG) vẽ lại toàn bộ mỗi 2 khung; thỉnh thoảng vẽ đè một vùng ngay chỗ chim
    if (frame % 2 == 0) menu_paint(&e, (frame / 2) % PG, frame, 0, 0, W, H);
    rng = rng * 1664525u + 1013904223u;
    if ((rng >> 24) % 5 == 0) { int p = (rng >> 8) % PG; menu_paint(&e, p, frame, (int)((rng >> 4) % 700), (int)((rng >> 12) % 500), 300, 200); }
    double t = fmod(vt, cyc); Pose p = pose_at(&cfg, t); int scan_done = t > 4, prey = 0; double ba; int bub = pick_bubble(&cfg, t, scan_done, prey, &ba);
    build_scene(&sc, &as, &cfg, &p, t, bub, ba);
    eng_present(&e, &sc);
    // kiểm: mọi điểm ảnh có chim = blend(nền thật, chim); điểm ảnh còn lại = nền thật
    // mỗi khung chỉ soi vùng quanh chim (hộp hiện tại + hộp trước); cứ 20 khung soi toàn màn hình
    int ux0 = 0, uy0 = 0, ux1 = W, uy1 = H;
    if (step % 20) { ux0 = sc.x0 < pbx0 ? sc.x0 : pbx0; uy0 = sc.y0 < pby0 ? sc.y0 : pby0; ux1 = sc.x0 + sc.w > pbx1 ? sc.x0 + sc.w : pbx1; uy1 = sc.y0 + sc.h > pby1 ? sc.y0 + sc.h : pby1;
      if (ux0 < 0) ux0 = 0; if (uy0 < 0) uy0 = 0; if (ux1 > W) ux1 = W; if (uy1 > H) uy1 = H; }
    pbx0 = sc.x0; pby0 = sc.y0; pbx1 = sc.x0 + sc.w; pby1 = sc.y0 + sc.h;
    for (int pg = 0; pg < PG; pg++) {
      uint32_t *b = (uint32_t *)(e.fb + (size_t)pg * H * e.stride);
      for (int y = uy0; y < uy1; y++) for (int x = ux0; x < ux1; x++) {
        uint32_t got = b[y * (e.stride / 4) + x], truth = menu[pg][y * W + x], exp = truth;
        if (sc.w > 0 && x >= sc.x0 && y >= sc.y0 && x < sc.x0 + sc.w && y < sc.y0 + sc.h) {
          uint32_t s = sc.px[(size_t)(y - sc.y0) * sc.w + (x - sc.x0)];
          if (s >> 24) { exp = blend_px(&e, truth, s); if (got != exp) { if (0) printf("dbg cov step %d pg %d x %d y %d got %08x exp %08x truth %08x s %08x\n", step, pg, x, y, got, exp, truth, s); bad_cov++; } checks++; continue; }
        }
        if (got != exp) { if (0) printf("dbg out step %d pg %d x %d y %d got %08x truth %08x box %d,%d %dx%d\n", step, pg, x, y, got, truth, sc.x0, sc.y0, sc.w, sc.h); bad_out++; }
      }
    }
    if (di < 6 && t >= dumpAt[di] && t < dumpAt[di] + 0.1) { dump(&e, (frame / 2) % PG, outdir, names[di]); di++; }
  }
  (void)bgflash;
  CK(bad_cov == 0, "diem anh co chim luon dung = blend(nen that, chim) tren moi trang, moi khung");
  CK(bad_out == 0, "diem anh ngoai chim luon bang nen that (khong de lai dau chim, khong lam hong nen MainUI)");
  CK(checks > 1000000, "da kiem tra du so diem anh");

  // ---- 3. ẩn chim: trả sạch nền
  eng_present(&e, NULL); long dirty = 0;
  for (int pg = 0; pg < PG; pg++) { uint32_t *b = (uint32_t *)(e.fb + (size_t)pg * H * e.stride); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (b[y * (e.stride / 4) + x] != menu[pg][y * W + x]) dirty++; }
  CK(dirty == 0, "an chim: tra sach nen o moi trang");

  // ---- 4. định dạng điểm ảnh khác (RGBA: đỏ ở bit 0) vẫn đúng màu
  Eng e2 = e; e2.rs = 0; e2.gs = 8; e2.bs = 16; e2.rgbmask = 0x00FFFFFFu; uint32_t bg = 0xFF102030u; uint32_t sp = 0xFF0000FFu;   // sp: đỏ đặc (premult BGRA: B=FF? -> thử đúng kênh)
  uint32_t o = blend_px(&e2, bg, sp); CK(((o >> e2.bs) & 255) == 0xFF && ((o >> e2.rs) & 255) == 0, "doi kenh mau theo shift cua fb");
  printf("chimbay_test: %d dat, %d loi (toc do toi da %.1f px/khung 10ms, vo canh %.0f..%.0f do, MainUI ve de %ld lan)\n", passes, fails, maxStep, lo, hi, e.overwritten);
  return fails != 0;
}
