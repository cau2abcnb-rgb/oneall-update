// Kiểm thử chimbay.c trên máy tính: chỉ đậu khi thấy icon One All, ẩn ở màn khác, trả nền đúng từng điểm ảnh.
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
  printf("chimbay: %d dat, %d loi\n", passes, fails);
  return fails ? 1 : 0;
}
