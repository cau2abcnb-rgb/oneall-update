// chimbay - chim AThu đậu trên ô One All ở menu máy (MainUI) của TrimUI Brick. Vẽ thẳng vào /dev/fb0.
// v1.9.1: chim CHỈ hiện khi nhìn thấy icon One All trên màn hình (mục Apps), đậu yên ngay trên ô đó.
// Sang mục Game hay tab khác (không còn thấy icon) thì chim ẩn. Không bay, không bong bóng chữ.
// Dịch: sh chimbay/build.sh  (cần: pip install ziglang)
//
// Chống nhấp nháy: vẽ lại chim ở mọi trang framebuffer mỗi nhịp, không xóa rồi vẽ lại,
// chỉ trả nền nếu điểm ảnh còn đúng giá trị mình vẽ.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <time.h>
#include <dirent.h>
#include <errno.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <linux/fb.h>

#ifndef FBIO_WAITFORVSYNC
#define FBIO_WAITFORVSYNC _IOW('F', 0x20, uint32_t)
#endif

#define PI 3.14159265358979323846

// ------------------------------------------------------------------ ảnh (BGRA, đã nhân sẵn alpha)
typedef struct { int w, h; uint8_t *p; } Img;

static int load_raw(const char *path, Img *im) {
  FILE *f = fopen(path, "rb"); if (!f) return 0;
  uint32_t hd[2];
  if (fread(hd, 4, 2, f) != 2 || hd[0] < 1 || hd[1] < 1 || hd[0] > 2048 || hd[1] > 2048) { fclose(f); return 0; }
  im->w = (int)hd[0]; im->h = (int)hd[1];
  size_t n = (size_t)im->w * im->h * 4;
  im->p = (uint8_t *)malloc(n);
  if (!im->p || fread(im->p, 1, n, f) != n) { fclose(f); free(im->p); im->p = NULL; return 0; }
  fclose(f);
  for (size_t i = 0; i < n; i += 4) {                       // nhân sẵn alpha để nội suy không bị viền tối
    unsigned a = im->p[i + 3];
    im->p[i] = (uint8_t)((im->p[i] * a + 127) / 255);
    im->p[i + 1] = (uint8_t)((im->p[i + 1] * a + 127) / 255);
    im->p[i + 2] = (uint8_t)((im->p[i + 2] * a + 127) / 255);
  }
  return 1;
}

// lấy mẫu song tuyến tính (premultiplied), ngoài ảnh = trong suốt. out = b,g,r,a (0..255, float)
static void sample_bl(const Img *s, double x, double y, float out[4]) {
  x -= 0.5; y -= 0.5;
  int x0 = (int)floor(x), y0 = (int)floor(y);
  float fx = (float)(x - x0), fy = (float)(y - y0);
  out[0] = out[1] = out[2] = out[3] = 0;
  for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
    int xx = x0 + i, yy = y0 + j;
    if (xx < 0 || yy < 0 || xx >= s->w || yy >= s->h) continue;
    float wgt = (i ? fx : 1 - fx) * (j ? fy : 1 - fy);
    const uint8_t *q = s->p + ((size_t)yy * s->w + xx) * 4;
    out[0] += q[0] * wgt; out[1] += q[1] * wgt; out[2] += q[2] * wgt; out[3] += q[3] * wgt;
  }
}

// ------------------------------------------------------------------ khung vỗ cánh
// fly.raw là chim dang cánh 161x128. Cắt thành 3 lớp: cánh trái, cánh phải (xoay quanh vai), thân (đứng yên).
#define NFR 35                 // góc cánh -34..+34 độ, bước 2 (dương = cánh giơ lên)
#define PAD 16
#define FR_STEP 2
#define FR_MIN (-34)
static const double PIV_LX = 50, PIV_RX = 111, PIV_Y = 50;
static double ramp(double v, double a, double b) { double t = (v - a) / (b - a); return t < 0 ? 0 : t > 1 ? 1 : t; }

typedef struct { Img fr[NFR]; } Flap;

static int flap_build(const Img *src, Flap *fl) {
  int cw = src->w + 2 * PAD, ch = src->h + 2 * PAD;
  for (int k = 0; k < NFR; k++) {
    Img *o = &fl->fr[k]; o->w = cw; o->h = ch;
    o->p = (uint8_t *)calloc((size_t)cw * ch, 4);
    if (!o->p) return 0;
    double th = (FR_MIN + k * FR_STEP) * PI / 180.0, c = cos(th), s = sin(th);
    for (int y = 0; y < ch; y++) for (int x = 0; x < cw; x++) {
      double dx = x - PAD + 0.5, dy = y - PAD + 0.5;         // toạ độ trong hệ sprite gốc
      float acc[4] = {0, 0, 0, 0}, t[4];
      // cánh trái: giơ lên = xoay thuận chiều kim đồng hồ quanh vai trái (đỉnh cánh nằm bên trái vai)
      { double rx = dx - PIV_LX, ry = dy - PIV_Y;
        double sx = PIV_LX + rx * c + ry * s, sy = PIV_Y - rx * s + ry * c;
        double w = 1.0 - ramp(sx, 56, 66);
        if (w > 0) { sample_bl(src, sx, sy, t); for (int q = 0; q < 4; q++) acc[q] += t[q] * (float)w; } }
      // cánh phải: đối xứng
      { double rx = dx - PIV_RX, ry = dy - PIV_Y;
        double sx = PIV_RX + rx * c - ry * s, sy = PIV_Y + rx * s + ry * c;
        double w = ramp(sx, 95, 105);
        if (w > 0) {
          sample_bl(src, sx, sy, t);
          float ia = 1.0f - acc[3] / 255.0f;                  // cánh phải nằm dưới/ngoài cánh trái: chồng "over"
          for (int q = 0; q < 4; q++) acc[q] += t[q] * (float)w * (q == 3 ? 1.0f : 1.0f) * ia; } }
      // thân: nằm trên cùng
      { double wb = ramp(dx, 46, 56) * (1.0 - ramp(dx, 105, 115));
        if (wb > 0) {
          sample_bl(src, dx, dy, t);
          float ba = t[3] * (float)wb;
          for (int q = 0; q < 4; q++) acc[q] = t[q] * (float)wb + acc[q] * (1.0f - ba / 255.0f); } }
      uint8_t *d = o->p + ((size_t)y * cw + x) * 4;
      float a = acc[3] > 255 ? 255 : acc[3];
      for (int q = 0; q < 3; q++) { float v = acc[q] > a ? a : acc[q]; d[q] = (uint8_t)(v + 0.5f); }
      d[3] = (uint8_t)(a + 0.5f);
    }
  }
  return 1;
}
static const Img *flap_frame(const Flap *fl, double deg) {
  int k = (int)floor((deg - FR_MIN) / FR_STEP + 0.5);
  if (k < 0) k = 0; if (k >= NFR) k = NFR - 1;
  return &fl->fr[k];
}

// ------------------------------------------------------------------ cảnh (một hình chữ nhật BGRA premultiplied chứa chim + bong bóng)
typedef struct { int x0, y0, w, h; uint32_t *px; size_t cap; } Scene;

static void scene_begin(Scene *sc, int x0, int y0, int w, int h) {
  sc->x0 = x0; sc->y0 = y0; sc->w = w; sc->h = h;
  size_t n = (size_t)w * h;
  if (n > sc->cap) { free(sc->px); sc->px = (uint32_t *)malloc(n * 4); sc->cap = n; }
  memset(sc->px, 0, n * 4);
}
static inline uint32_t over_px(uint32_t dst, uint32_t src) {      // premultiplied "over"
  unsigned a = src >> 24; if (a == 255) return src; if (a == 0) return dst;
  unsigned ia = 255 - a, r = 0;
  for (int sh = 0; sh < 32; sh += 8) {
    unsigned s = (src >> sh) & 255, d = (dst >> sh) & 255, v = s + (d * ia + 127) / 255; if (v > 255) v = 255;
    r |= v << sh;
  }
  return r;
}
// vẽ ảnh có phóng to + xoay (độ, thuận chiều kim đồng hồ) quanh tâm (cx,cy); alpha toàn cục ga (0..1)
// Nội suy song tuyến tính bằng số nguyên (nhanh trên ARM), bỏ qua sớm các điểm trong suốt.
static void draw_xf(Scene *sc, const Img *im, double cx, double cy, double scale, double ang, double ga) {
  double rad = ang * PI / 180.0, c = cos(rad), s = sin(rad);
  double hw = im->w * scale / 2, hh = im->h * scale / 2;
  double ex = fabs(hw * c) + fabs(hh * s), ey = fabs(hw * s) + fabs(hh * c);
  int xa = (int)floor(cx - ex) - 1, xb = (int)ceil(cx + ex) + 1, ya = (int)floor(cy - ey) - 1, yb = (int)ceil(cy + ey) + 1;
  if (xa < sc->x0) xa = sc->x0; if (ya < sc->y0) ya = sc->y0;
  if (xb > sc->x0 + sc->w) xb = sc->x0 + sc->w; if (yb > sc->y0 + sc->h) yb = sc->y0 + sc->h;
  const double inv = 1.0 / scale, dudx = c * inv, dvdx = -s * inv;
  const int iw = im->w, ih = im->h, g256 = (int)(ga * 256.0 + 0.5);
  for (int y = ya; y < yb; y++) {
    double dx = xa + 0.5 - cx, dy = y + 0.5 - cy;
    double u = (dx * c + dy * s) * inv + iw / 2.0 - 0.5, v = (-dx * s + dy * c) * inv + ih / 2.0 - 0.5;
    uint32_t *drow = &sc->px[(size_t)(y - sc->y0) * sc->w + (xa - sc->x0)];
    for (int x = xa; x < xb; x++, u += dudx, v += dvdx, drow++) {
      if (u < -1.0 || v < -1.0 || u >= iw || v >= ih) continue;
      int fu = (int)floor(u * 256.0), fv = (int)floor(v * 256.0);
      int x0 = fu >> 8, y0 = fv >> 8, wx = fu & 255, wy = fv & 255;
      const uint8_t *q00 = NULL, *q10 = NULL, *q01 = NULL, *q11 = NULL;
      if (y0 >= 0 && y0 < ih) { const uint8_t *r = im->p + (size_t)y0 * iw * 4; if (x0 >= 0 && x0 < iw) q00 = r + x0 * 4; if (x0 + 1 >= 0 && x0 + 1 < iw) q10 = r + (x0 + 1) * 4; }
      if (y0 + 1 >= 0 && y0 + 1 < ih) { const uint8_t *r = im->p + (size_t)(y0 + 1) * iw * 4; if (x0 >= 0 && x0 < iw) q01 = r + x0 * 4; if (x0 + 1 >= 0 && x0 + 1 < iw) q11 = r + (x0 + 1) * 4; }
      if (!((q00 && q00[3]) || (q10 && q10[3]) || (q01 && q01[3]) || (q11 && q11[3]))) continue;   // cả 4 điểm trong suốt
      int w00 = (256 - wx) * (256 - wy), w10 = wx * (256 - wy), w01 = (256 - wx) * wy, w11 = wx * wy;   // tổng 65536
      unsigned ch[4];
      for (int k = 0; k < 4; k++) {
        unsigned acc = (q00 ? q00[k] * w00 : 0) + (q10 ? q10[k] * w10 : 0) + (q01 ? q01[k] * w01 : 0) + (q11 ? q11[k] * w11 : 0);
        acc = (acc + 32768) >> 16;
        if (g256 != 256) acc = (acc * g256 + 128) >> 8;
        ch[k] = acc > 255 ? 255 : acc;
      }
      unsigned A = ch[3]; if (A == 0) continue;
      if (ch[0] > A) ch[0] = A; if (ch[1] > A) ch[1] = A; if (ch[2] > A) ch[2] = A;
      *drow = over_px(*drow, ch[0] | (ch[1] << 8) | (ch[2] << 16) | (A << 24));
    }
  }
}

// ------------------------------------------------------------------ framebuffer + chống nhấp nháy
typedef struct { int x0, y0, w, h; uint32_t *drawn, *saved; uint8_t *mask; size_t cap; } Set;
typedef struct { Set s[2]; int cur; } PageSt;
typedef struct {
  uint8_t *fb; int W, H, stride, pages;
  int rs, gs, bs; uint32_t rgbmask;
  PageSt pg[4];
  long overwritten;                                  // số điểm ảnh MainUI đã vẽ đè lên chim (thống kê)
} Eng;

static inline unsigned div255(unsigned x) { x += 128; return (x + (x >> 8)) >> 8; }
static inline uint32_t blend_px(const Eng *e, uint32_t bg, uint32_t sp) {
  unsigned a = sp >> 24, ia = 255 - a;
  unsigned sb = sp & 255, sg = (sp >> 8) & 255, sr = (sp >> 16) & 255;
  unsigned bb = (bg >> e->bs) & 255, bgc = (bg >> e->gs) & 255, br = (bg >> e->rs) & 255;
  unsigned ob = sb + div255(bb * ia), og = sg + div255(bgc * ia), orr = sr + div255(br * ia);
  if (ob > 255) ob = 255; if (og > 255) og = 255; if (orr > 255) orr = 255;
  return (bg & ~e->rgbmask) | (ob << e->bs) | (og << e->gs) | (orr << e->rs);
}
static void set_fit(Set *s, int w, int h) {
  size_t n = (size_t)w * h;
  if (n > s->cap) {
    free(s->drawn); free(s->saved); free(s->mask);
    s->drawn = (uint32_t *)malloc(n * 4); s->saved = (uint32_t *)malloc(n * 4); s->mask = (uint8_t *)malloc(n); s->cap = n;
  }
}

// sc == NULL: ẩn chim (trả nền). Gọi mỗi nhịp, kể cả khi cảnh không đổi.
static void eng_present(Eng *e, const Scene *sc) {
  for (int p = 0; p < e->pages; p++) {
    uint32_t *base = (uint32_t *)(e->fb + (size_t)p * e->H * e->stride);
    int sp = e->stride / 4;
    PageSt *ps = &e->pg[p];
    Set *prev = &ps->s[ps->cur], *next = &ps->s[1 - ps->cur];
    next->w = next->h = 0;
    if (sc && sc->w > 0 && sc->h > 0) {
      int nx = sc->x0, ny = sc->y0, nw = sc->w, nh = sc->h;
      if (nx < 0) { nw += nx; nx = 0; } if (ny < 0) { nh += ny; ny = 0; }
      if (nx + nw > e->W) nw = e->W - nx; if (ny + nh > e->H) nh = e->H - ny;
      if (nw > 0 && nh > 0) {
        set_fit(next, nw, nh); next->x0 = nx; next->y0 = ny; next->w = nw; next->h = nh;
        for (int y = 0; y < nh; y++) {
          uint32_t *row = base + (size_t)(ny + y) * sp + nx;
          const uint32_t *srow = sc->px + (size_t)(ny + y - sc->y0) * sc->w + (nx - sc->x0);
          for (int x = 0; x < nw; x++) {
            size_t ni = (size_t)y * nw + x;
            uint32_t s = srow[x];
            if ((s >> 24) == 0) { next->mask[ni] = 0; continue; }
            uint32_t cur = row[x], bg = cur;
            int ax = nx + x - prev->x0, ay = ny + y - prev->y0;
            if (ax >= 0 && ay >= 0 && ax < prev->w && ay < prev->h) {
              size_t pi = (size_t)ay * prev->w + ax;
              if (prev->mask[pi]) { if (cur == prev->drawn[pi]) bg = prev->saved[pi]; else e->overwritten++; }
            }
            uint32_t out = blend_px(e, bg, s);
            if (cur != out) row[x] = out;
            next->drawn[ni] = out; next->saved[ni] = bg; next->mask[ni] = 1;
          }
        }
      }
    }
    // điểm ảnh chim vừa rời đi: trả nền (chỉ khi còn đúng giá trị mình vẽ)
    for (int y = 0; y < prev->h; y++) for (int x = 0; x < prev->w; x++) {
      size_t pi = (size_t)y * prev->w + x;
      if (!prev->mask[pi]) continue;
      int ax = prev->x0 + x - next->x0, ay = prev->y0 + y - next->y0;
      if (ax >= 0 && ay >= 0 && ax < next->w && ay < next->h && next->mask[(size_t)ay * next->w + ax]) continue;
      uint32_t *q = base + (size_t)(prev->y0 + y) * sp + prev->x0 + x;
      if (*q == prev->drawn[pi]) *q = prev->saved[pi];
    }
    ps->cur = 1 - ps->cur;
  }
}

// ------------------------------------------------------------------ nhận diện icon One All trên màn hình
#define MAXPT 110
#define NSC 60
typedef struct { int16_t x, y; uint8_t r, g, b; } Pt;
typedef struct { int w, h, n, top, cx; Pt pt[MAXPT]; uint8_t *img; uint8_t bg[3]; const uint8_t *src; int iw, ih; } Tpl;     // top/cx: mép trên và giữa của phần icon nhìn thấy
typedef struct { Tpl t[NSC]; int n; } TplSet;
typedef struct { int x, y; const Tpl *t; } Hit;

// thu nhỏ icon (RGBA) về rộng w bằng trung bình vùng, rồi lấy ở mỗi ô lưới điểm "phẳng" nhất (ít lệch khi MainUI co giãn khác mình)
static int tpl_make(Tpl *t, const uint8_t *rgba, int iw, int ih, int w) {
  int h = (int)((double)ih * w / iw + 0.5); if (w < 24 || h < 24) return 0;
  uint8_t *s = (uint8_t *)calloc((size_t)w * h, 4); if (!s) return 0;
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    int x0 = x * iw / w, x1 = (x + 1) * iw / w, y0 = y * ih / h, y1 = (y + 1) * ih / h;
    if (x1 <= x0) x1 = x0 + 1; if (y1 <= y0) y1 = y0 + 1;
    unsigned long r = 0, g = 0, b = 0, a = 0, n = 0;
    for (int j = y0; j < y1; j++) for (int i = x0; i < x1; i++) {
      const uint8_t *q = rgba + ((size_t)j * iw + i) * 4;
      r += (unsigned long)q[0] * q[3]; g += (unsigned long)q[1] * q[3]; b += (unsigned long)q[2] * q[3]; a += q[3]; n++;
    }
    uint8_t *d = s + ((size_t)y * w + x) * 4;
    if (a) { d[0] = (uint8_t)(r / a); d[1] = (uint8_t)(g / a); d[2] = (uint8_t)(b / a); d[3] = (uint8_t)(a / n); }
  }
  t->src = rgba; t->iw = iw; t->ih = ih;
  t->w = w; t->h = h; t->n = 0; t->top = h; int lx = w, rx = 0;
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (s[((size_t)y * w + x) * 4 + 3] > 128) {
    if (y < t->top) t->top = y; if (x < lx) lx = x; if (x > rx) rx = x; }
  t->cx = (lx + rx) / 2;
  const int gx = 11, gy = 9;
  for (int cy = 0; cy < gy; cy++) for (int cx = 0; cx < gx; cx++) {
    int best = 1 << 30, bx = -1, by = -1;
    for (int y = cy * h / gy; y < (cy + 1) * h / gy; y++) for (int x = cx * w / gx; x < (cx + 1) * w / gx; x++) {
      if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) continue;
      const uint8_t *c = s + ((size_t)y * w + x) * 4; if (c[3] < 250) continue;
      int v = 0;
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
        const uint8_t *q = s + ((size_t)(y + j) * w + x + i) * 4;
        if (q[3] < 250) v += 1000;
        v += abs(q[0] - c[0]) + abs(q[1] - c[1]) + abs(q[2] - c[2]);
      }
      if (v < best) { best = v; bx = x; by = y; }
    }
    if (bx >= 0 && best < 900 && t->n < MAXPT) {
      const uint8_t *c = s + ((size_t)by * w + bx) * 4; Pt *p = &t->pt[t->n++];
      p->x = (int16_t)bx; p->y = (int16_t)by; p->r = c[0]; p->g = c[1]; p->b = c[2];
    }
  }
  if (t->n < 30) { free(s); return 0; }
  t->img = s;
  { // màu nền chủ đạo của icon (nhóm màu đông nhất)
    static int hist[512]; memset(hist, 0, sizeof hist); int bi = 0;
    for (int i = 0; i < w * h; i++) if (s[i * 4 + 3] >= 250) hist[(s[i * 4] >> 5) << 6 | (s[i * 4 + 1] >> 5) << 3 | (s[i * 4 + 2] >> 5)]++;
    for (int k = 1; k < 512; k++) if (hist[k] > hist[bi]) bi = k;
    t->bg[0] = (uint8_t)(((bi >> 6) << 5) + 16); t->bg[1] = (uint8_t)((((bi >> 3) & 7) << 5) + 16); t->bg[2] = (uint8_t)(((bi & 7) << 5) + 16);
  }
  // điểm có màu khác màu trung bình nhất xếp trước để loại nhanh chỗ không phải icon
  int mr = 0, mg = 0, mb = 0; for (int i = 0; i < t->n; i++) { mr += t->pt[i].r; mg += t->pt[i].g; mb += t->pt[i].b; }
  mr /= t->n; mg /= t->n; mb /= t->n;
  for (int i = 1; i < t->n; i++) {
    Pt k = t->pt[i]; int dk = abs(k.r - mr) + abs(k.g - mg) + abs(k.b - mb), j = i - 1;
    while (j >= 0 && abs(t->pt[j].r - mr) + abs(t->pt[j].g - mg) + abs(t->pt[j].b - mb) < dk) { t->pt[j + 1] = t->pt[j]; j--; }
    t->pt[j + 1] = k;
  }
  return 1;
}
// so dày đặc: các nét KHÁC màu nền (số 1, chữ ALL, viền) phải trùng, để không nhận nhầm ô cùng tông màu
static int tpl_dense(const Eng *e, const uint32_t *scr, const Tpl *t, int x, int y, int ymin) {
  int sp = e->stride / 4; long n = 0, ok = 0, dn = 0, dok = 0, sum = 0;
  for (int j = ymin; j < t->h; j++) for (int i = 0; i < t->w; i++) {
    const uint8_t *c = t->img + ((size_t)j * t->w + i) * 4; if (c[3] < 250) continue;
    uint32_t v = scr[(size_t)(y + j) * sp + x + i];
    int d = (abs((int)((v >> e->rs) & 255) - c[0]) + abs((int)((v >> e->gs) & 255) - c[1]) + abs((int)((v >> e->bs) & 255) - c[2])) / 3;
    n++; sum += d; ok += d < 60;
    if (abs(c[0] - t->bg[0]) + abs(c[1] - t->bg[1]) + abs(c[2] - t->bg[2]) > 130) { dn++; dok += d < 70; }
  }
  if (!(n > 100 && ok * 100 >= n * 86 && (dn < 50 || dok * 100 >= dn * 72))) return -1;
  return (int)(sum * 16 / n);
}
static void tpl_set_add(TplSet *ts, const uint8_t *rgba, int iw, int ih) {
  for (double w = 72; w <= 300 && ts->n < NSC; w *= 1.05) if (tpl_make(&ts->t[ts->n], rgba, iw, ih, (int)(w + 0.5))) ts->n++;
}

// độ lệch trung bình (0..255) của icon đặt tại (x,y); -1 = không khớp. ymin: bỏ phần trên (chim che)
static int tpl_score(const Eng *e, const uint32_t *scr, const Tpl *t, int x, int y, int ymin, int limit) {
  if (x < 0 || y < 0 || x + t->w > e->W || y + t->h > e->H) return -1;
  int sp = e->stride / 4, sum = 0, n = 0, bad = 0;
  for (int i = 0; i < t->n; i++) {
    const Pt *p = &t->pt[i]; if (p->y < ymin) continue;
    uint32_t v = scr[(size_t)(y + p->y) * sp + x + p->x];
    int d = (abs((int)((v >> e->rs) & 255) - p->r) + abs((int)((v >> e->gs) & 255) - p->g) + abs((int)((v >> e->bs) & 255) - p->b)) / 3;
    sum += d; n++; if (d > 48) bad++;
    if (n == 4 && sum > 4 * (limit + 45)) return -1;          // loại sớm cho nhanh
    if (n == 10 && sum > 10 * (limit + 14)) return -1;
    if (n >= 20 && sum > n * (limit + 8)) return -1;
  }
  if (n < 20 || sum > n * limit || bad * 100 > n * (ymin ? 24 : 14)) return -1;
  return sum / n;
}
static int tpl_find(const Eng *e, const uint32_t *scr, const TplSet *ts, Hit *h) {
  if (h->t && h->t->img && tpl_score(e, scr, h->t, h->x, h->y, 0, 24) >= 0 && tpl_dense(e, scr, h->t, h->x, h->y, 0) >= 0) return 1;   // vẫn chỗ cũ: hiện lại ngay
  int best = 1 << 30, bx = 0, by = 0, bi = -1;
  for (int i = 0; i < ts->n; i++) {
    const Tpl *t = &ts->t[i];
    for (int y = 0; y + t->h <= e->H; y += 2) for (int x = 0; x + t->w <= e->W; x += 2) {
      int s = tpl_score(e, scr, t, x, y, 0, 34);
      if (s >= 0 && s < best && tpl_dense(e, scr, t, x, y, 0) >= 0) { best = s; bx = x; by = y; bi = i; }
    }
  }
  if (bi < 0) return 0;
  // tinh chỉnh: dựng mẫu đúng từng điểm ảnh quanh cỡ vừa thấy, dò lại vị trí ±4
  static Tpl keep, tmp; int fb = 1 << 30, fx = 0, fy = 0;
  const Tpl *base = &ts->t[bi];
  free(keep.img); keep.img = NULL;
  for (int w = base->w - 4; w <= base->w + 4; w++) {
    if (!tpl_make(&tmp, base->src, base->iw, base->ih, w)) continue;
    int better = 0;
    for (int y = by - 5; y <= by + 5; y++) for (int x = bx - 5; x <= bx + 5; x++) {
      int sc = tpl_score(e, scr, &tmp, x, y, 0, 24);
      int q = sc >= 0 ? tpl_dense(e, scr, &tmp, x, y, 0) : -1;
      if (q >= 0 && q < fb) { fb = q; fx = x; fy = y; better = 1; }
    }
    if (better) { free(keep.img); keep = tmp; } else free(tmp.img);
    tmp.img = NULL;
  }
  if (!keep.img) return 0;
  h->x = fx; h->y = fy; h->t = &keep; return 1;
}
static int tpl_still_there(const Eng *e, const uint32_t *scr, const Hit *h) {
  return tpl_score(e, scr, h->t, h->x, h->y, h->t->h / 8 + 3, 36) >= 0 && tpl_dense(e, scr, h->t, h->x, h->y, h->t->h / 4) >= 0;
}

// ------------------------------------------------------------------ dựng chim đậu trên ô
static const double kRestDeg = -30.0;
static void build_perch(Scene *sc, const Flap *fl, const Eng *e, const Hit *h) {
  const Img *bird = flap_frame(fl, kRestDeg);
  double scale = h->t->w * 0.50 / 161.0; if (scale < 0.42) scale = 0.42; if (scale > 0.75) scale = 0.75;
  double cx = h->x + h->t->cx, feet = h->y + h->t->top + 5;
  double cy = feet - 0.5 * 128.0 * scale;
  double hw = bird->w * scale / 2 + 2, hh = bird->h * scale / 2 + 2;
  int x0 = (int)floor(cx - hw), y0 = (int)floor(cy - hh), x1 = (int)ceil(cx + hw), y1 = (int)ceil(cy + hh);
  if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > e->W) x1 = e->W; if (y1 > e->H) y1 = e->H;
  if (x1 <= x0 || y1 <= y0) { scene_begin(sc, 0, 0, 0, 0); return; }
  scene_begin(sc, x0, y0, x1 - x0, y1 - y0);
  draw_xf(sc, bird, cx, cy, scale, 0.0, 1.0);
}

// ------------------------------------------------------------------ hệ thống
static volatile sig_atomic_t g_stop = 0;
static void on_sig(int s) { (void)s; g_stop = 1; }
static double now_s(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }
static int file_exists(const char *p) { return access(p, F_OK) == 0; }

static int menu_running(void) {                          // MainUI đang chạy (chỉ vẽ khi ở menu máy)
  DIR *d = opendir("/proc"); if (!d) return 1;
  struct dirent *de; int found = 0;
  while ((de = readdir(d))) {
    if (de->d_name[0] < '0' || de->d_name[0] > '9') continue;
    char path[64], buf[64]; snprintf(path, sizeof path, "/proc/%.20s/comm", de->d_name);
    FILE *f = fopen(path, "r"); if (!f) continue;
    if (fgets(buf, sizeof buf, f) && strncmp(buf, "MainUI", 6) == 0) found = 1;
    fclose(f); if (found) break;
  }
  closedir(d); return found;
}
// Chẩn đoán: có file "chup" thì lưu ảnh màn hình (screen0..2.ppm, xoay vòng) mỗi 5 giây.
static void save_screen(const Eng *e, const uint32_t *scr, int idx) {
  char name[32]; snprintf(name, sizeof name, "screen%d.ppm", idx);
  FILE *f = fopen(name, "wb"); if (!f) return;
  fprintf(f, "P6\n%d %d\n255\n", e->W, e->H);
  uint8_t row[4096 * 3];
  for (int y = 0; y < e->H && e->W <= 4096; y++) {
    for (int x = 0; x < e->W; x++) { uint32_t v = scr[(size_t)y * (e->stride / 4) + x]; row[x * 3] = (uint8_t)(v >> e->rs); row[x * 3 + 1] = (uint8_t)(v >> e->gs); row[x * 3 + 2] = (uint8_t)(v >> e->bs); }
    fwrite(row, 3, (size_t)e->W, f);
  }
  fclose(f);
}
static uint32_t screen_hash(const Eng *e, const uint32_t *scr) {
  uint32_t h = 2166136261u;
  for (int y = 0; y < e->H; y += 8) for (int x = 0; x < e->W; x += 8) h = (h ^ (scr[(size_t)y * (e->stride / 4) + x] & e->rgbmask)) * 16777619u;
  return h;
}

#ifndef CHIM_LIB
int chim_load_png(const char *path, uint8_t **rgba, int *w, int *h);   // pngload.cpp
int main(void) {
  Img fly; memset(&fly, 0, sizeof fly);
  static Flap flap; static TplSet ts;
  if (!load_raw("fly.raw", &fly)) { fprintf(stderr, "thieu fly.raw\n"); return 3; }
  static const char *icons[2] = {"../icon.png", "../icon_update.png"};
  for (int i = 0; i < 2; i++) {
    uint8_t *rgba = NULL; int w = 0, h = 0;
    if (!chim_load_png(icons[i], &rgba, &w, &h)) { fprintf(stderr, "khong doc duoc %s\n", icons[i]); continue; }
    if (i == 0) tpl_set_add(&ts, rgba, w, h);
    else {                                                    // icon có chấm đỏ: chỉ thêm nửa số cỡ còn chỗ
      for (double s = 72; s <= 300 && ts.n < NSC; s *= 1.1) if (tpl_make(&ts.t[ts.n], rgba, w, h, (int)(s + 0.5))) ts.n++;
    }
  }   // giữ rgba: cần để dựng mẫu đúng cỡ khi tinh chỉnh
  if (!ts.n) { fprintf(stderr, "khong co mau icon\n"); return 3; }

  signal(SIGTERM, on_sig); signal(SIGINT, on_sig); signal(SIGHUP, on_sig); signal(SIGPIPE, SIG_IGN);
#ifndef FB_PATH
#define FB_PATH "/dev/fb0"
#endif
  int fd = open(FB_PATH, O_RDWR);
  if (fd < 0) { perror("open fb"); return 2; }
  struct fb_var_screeninfo vi; struct fb_fix_screeninfo fi; memset(&vi, 0, sizeof vi); memset(&fi, 0, sizeof fi);
  Eng e; memset(&e, 0, sizeof e);
  int real = (ioctl(fd, FBIOGET_VSCREENINFO, &vi) == 0 && ioctl(fd, FBIOGET_FSCREENINFO, &fi) == 0);
  size_t maplen;
  if (real) {
    if (vi.bits_per_pixel != 32) { fprintf(stderr, "fb %d bpp, khong ho tro\n", vi.bits_per_pixel); return 5; }
    e.W = (int)vi.xres; e.H = (int)vi.yres; e.stride = (int)fi.line_length;
    int vp = vi.yres_virtual >= vi.yres && vi.yres ? (int)(vi.yres_virtual / vi.yres) : 1;
    int mp = fi.smem_len && e.stride && e.H ? (int)(fi.smem_len / ((size_t)e.stride * e.H)) : 1;
    e.pages = vp < mp ? vp : mp; if (e.pages < 1) e.pages = 1; if (e.pages > 4) e.pages = 4;
    e.rs = vi.red.length ? (int)vi.red.offset : 16; e.gs = vi.green.length ? (int)vi.green.offset : 8; e.bs = vi.blue.length ? (int)vi.blue.offset : 0;
    maplen = (size_t)e.stride * e.H * e.pages;
  } else {
    e.W = 1024; e.H = 768; e.stride = 4096; e.pages = 1; e.rs = 16; e.gs = 8; e.bs = 0; maplen = (size_t)e.stride * e.H;
  }
  e.rgbmask = (0xFFu << e.rs) | (0xFFu << e.gs) | (0xFFu << e.bs);
  e.fb = (uint8_t *)mmap(NULL, maplen, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
  if (e.fb == MAP_FAILED) { perror("mmap"); return 4; }
  fprintf(stderr, "chimbay 1.9.1: fb %dx%d stride %d trang %d, %d co icon\n", e.W, e.H, e.stride, e.pages, ts.n);
  if (!flap_build(&fly, &flap)) { fprintf(stderr, "het bo nho\n"); return 6; }

  const int always = getenv("CHIM_ALWAYS") != NULL;
  Scene sc; memset(&sc, 0, sizeof sc);
  Hit hit; memset(&hit, 0, sizeof hit);
  int visible = 0, perched = 0, shot = 0, vsync_ok = 1;
  uint32_t last_hash = 0; double nextchk = 0, nextlook = 0, nextshot = 0;
  while (!g_stop) {
    double now = now_s();
    if (now >= nextchk) { nextchk = now + 0.5; if (file_exists("off")) break; visible = always || menu_running(); }
    if (!visible) {                                        // đang ở game/app khác: không vẽ, trả nền, nghỉ
      if (perched) { eng_present(&e, NULL); perched = 0; }
      last_hash = 0; usleep(300000); continue;
    }
    int page = 0;
    if (real && ioctl(fd, FBIOGET_VSCREENINFO, &vi) == 0 && vi.yres) page = (int)(vi.yoffset / vi.yres);
    if (page < 0 || page >= e.pages) page = 0;
    const uint32_t *scr = (const uint32_t *)(e.fb + (size_t)page * e.H * e.stride);
    if (now >= nextshot && file_exists("chup")) { nextshot = now + 5; save_screen(&e, scr, shot++ % 3); }
    if (now >= nextlook) {
      if (perched) {                                       // icon không còn ở chỗ cũ (đổi tab, cuộn): ẩn ngay
        nextlook = now + 0.08;
        if (!tpl_still_there(&e, scr, &hit)) { eng_present(&e, NULL); perched = 0; last_hash = 0; nextlook = now + 0.15; }
      } else {                                             // chỉ tìm lại khi màn hình đã đổi và đang đứng yên
        nextlook = now + 0.25;
        uint32_t hs = screen_hash(&e, scr);
        if (hs != last_hash) {
          usleep(120000);
          if (screen_hash(&e, scr) == hs) {
            last_hash = hs;
            if (tpl_find(&e, scr, &ts, &hit)) { build_perch(&sc, &flap, &e, &hit); perched = 1; fprintf(stderr, "dau tai o %d,%d rong %d\n", hit.x, hit.y, hit.t->w); fflush(stderr); }
          }
        }
      }
    }
    if (!perched) { usleep(80000); continue; }
    eng_present(&e, &sc);
    double t0 = now_s();
    if (vsync_ok) { uint32_t z = 0; if (ioctl(fd, FBIO_WAITFORVSYNC, &z) != 0) vsync_ok = 0; }
    if (!vsync_ok || now_s() - t0 < 0.008) usleep(16000);
  }
  eng_present(&e, NULL);                                   // thoát: trả sạch nền
  return 0;
}
#endif
