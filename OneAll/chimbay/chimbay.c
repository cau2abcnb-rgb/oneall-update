// chimbay - chim AThu bay trên menu máy (MainUI) của TrimUI Brick. Vẽ thẳng vào /dev/fb0.
// Viết lại từ v1.9.0 (bản cũ không kèm mã nguồn). Dịch: sh chimbay/build.sh  (cần: pip install ziglang)
//
// Vòng đời (mỗi chu kỳ = FLY_S + PERCH_S giây, mặc định 10 + 30):
//   * 10 giây đầu : chim cất cánh khỏi ô One All, bay vòng quanh khu vực ứng dụng, VỖ CÁNH liên tục.
//   * hạ cánh     : đậu trên ô One All, xếp cánh, ĐỨNG YÊN 30 giây (có bong bóng báo kết quả quét vài giây đầu).
//   * hết 30 giây : bay tiếp.
//
// Chống nhấp nháy (lỗi ở bản cũ):
//   1. Vẽ lại chim ở MỌI trang framebuffer (MainUI đổi trang liên tục) mỗi nhịp ~60 Hz, kể cả khi chim đứng yên.
//   2. Không xóa rồi vẽ lại: điểm ảnh nào vẫn thuộc chim thì ghi thẳng giá trị mới; chỉ điểm ảnh chim vừa rời
//      mới được trả về nền. Nền không bao giờ "lộ" giữa hai khung hình.
//   3. Chỉ trả nền nếu điểm ảnh còn đúng giá trị mình vẽ; nếu MainUI đã vẽ đè thì giữ nền mới của MainUI.
//   4. Đồng bộ vsync (FBIO_WAITFORVSYNC) nếu driver hỗ trợ.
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

// ------------------------------------------------------------------ đường bay
typedef struct {
  double fly_s, perch_s;        // 10 và 30 giây
  double px, py;                // chỗ chân chim chạm (giữa mép trên ô One All)
  int W, H;
} Cfg;

typedef struct { double cx, cy, sc, ang, ff; } Pose;   // ff: 0 = đang đậu, 1 = bay hết cỡ

static const double kTO = 0.9, kLD = 1.3, kLoops = 2.0;          // cất cánh, hạ cánh (giây), số vòng
static const double kFlyScale = 0.85, kPerchScale = 0.65, kSprH = 128.0;
static const double kFlapHz = 6.5, kFlapAmp = 30.0, kRestDeg = -30.0;

static double ease(double u) { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * (3 - 2 * u); }
static void ellipse(const Cfg *c, double tf, double *x, double *y) {
  double tl = c->fly_s - kTO - kLD; if (tl < 1) tl = 1;
  double phi = PI + 2 * PI * kLoops * (tf - kTO) / tl;
  double ecx = c->W * 0.5, ecy = c->H * 0.43, rx = c->W * 0.37, ry = c->H * 0.20;
  *x = ecx + rx * cos(phi); *y = ecy + ry * sin(phi);
}
static Pose pose_flight_raw(const Cfg *c, double tf) {
  Pose p; double ex, ey; ellipse(c, tf, &ex, &ey);
  double hx = c->px, hy = c->py - 0.5 * kSprH * kPerchScale + 4;      // tâm chim khi đậu
  double ff = 1;
  p.cx = ex; p.cy = ey; p.sc = kFlyScale;
  if (tf < kTO) {
    double e = ease(tf / kTO); ff = e;
    p.cx = hx + (ex - hx) * e; p.cy = hy + (ey - hy) * e; p.sc = kPerchScale + (kFlyScale - kPerchScale) * e;
  } else if (tf > c->fly_s - kLD) {
    double w = ease((tf - (c->fly_s - kLD)) / kLD); ff = 1 - w;
    p.cx = ex + (hx - ex) * w; p.cy = ey + (hy - ey) * w; p.sc = kFlyScale + (kPerchScale - kFlyScale) * w;
  }
  p.ff = ff; p.ang = 0;
  return p;
}
static Pose pose_at(const Cfg *c, double t) {          // t = giây trong chu kỳ [0, fly_s + perch_s)
  Pose p;
  if (t < c->fly_s) {
    p = pose_flight_raw(c, t);
    Pose q = pose_flight_raw(c, t + 0.02);                           // nghiêng theo hướng bay
    double vx = (q.cx - p.cx) / 0.02;
    double a = vx / 450.0; if (a > 1) a = 1; if (a < -1) a = -1;
    p.ang = 10.0 * a * p.ff;
    p.cy += -4.0 * p.ff * cos(2 * PI * kFlapHz * t);                 // thân nhấp nhô theo nhịp cánh
  } else {
    p.cx = c->px; p.cy = c->py - 0.5 * kSprH * kPerchScale + 4; p.sc = kPerchScale; p.ang = 0; p.ff = 0;
  }
  return p;
}
static double wing_deg(const Pose *p, double t) {
  return kRestDeg * (1 - p->ff) + p->ff * kFlapAmp * sin(2 * PI * kFlapHz * t);
}

// ------------------------------------------------------------------ bong bóng nói
enum { BUB_NONE = 0, BUB_GO = 1, BUB_WAIT = 2, BUB_BAD = 3, BUB_OK = 4, BUB_SCAN = 5 };
typedef struct { Img fly, talk, b[6]; Flap flap, flapTalk; int talkOk; } Assets;     // b[1]=b1 ... b[5]=b5

static int file_nonempty(const char *p) { struct stat st; return stat(p, &st) == 0 && st.st_size > 0; }
static int file_exists(const char *p) { return access(p, F_OK) == 0; }

// chọn bong bóng theo thời điểm trong chu kỳ; alpha 0..1
static int pick_bubble(const Cfg *c, double t, int scan_done, int prey, double *alpha) {
  *alpha = 1;
  if (t < c->fly_s) {
    if (t < 3.2) { *alpha = ease(t / 0.3) * ease((3.2 - t) / 0.4); return BUB_GO; }   // b1: "Đi tìm lỗi, tìm mồi đây!"
    return BUB_NONE;
  }
  double tp = t - c->fly_s;
  if (tp < 2.5) { *alpha = ease(tp / 0.3); return BUB_WAIT; }                         // b3: "Đậu đây quest thẻ game đã..."
  if (tp < 9.0) {
    if (!scan_done && tp < 8.0) return BUB_SCAN;
    *alpha = ease((9.0 - tp) / 0.5);
    return prey ? BUB_BAD : BUB_OK;
  }
  return BUB_NONE;
}

// ------------------------------------------------------------------ dựng cảnh
static void build_scene(Scene *sc, const Assets *as, const Cfg *c, const Pose *p, double tsec, int bub, double balpha) {
  double wd = wing_deg(p, tsec);
  const Img *bird = flap_frame((bub == BUB_BAD && as->talkOk) ? &as->flapTalk : &as->flap, wd);
  // hộp bao của chim
  double hw = bird->w * p->sc * 0.5, hh = bird->h * p->sc * 0.5, rad = fabs(p->ang) * PI / 180.0;
  double ex = hw * cos(rad) + hh * sin(rad) + 2, ey = hw * sin(rad) + hh * cos(rad) + 2;
  int x0 = (int)floor(p->cx - ex), y0 = (int)floor(p->cy - ey), x1 = (int)ceil(p->cx + ex), y1 = (int)ceil(p->cy + ey);
  const Img *bi = NULL; int bx = 0, by = 0;
  if (bub != BUB_NONE && balpha > 0.01) {
    int idx = bub == BUB_GO ? 1 : bub == BUB_BAD ? 4 : bub == BUB_OK ? 5 : 3;   // b1 đi tìm, b3 đang quét, b4 có lỗi, b5 sạch lỗi (b2 để dành)
    bi = &as->b[idx]; if (!bi->p) bi = NULL;
    if (bi) {
      if (p->ff < 0.5) {                                        // đậu: bong bóng bên phải đầu chim, hết chỗ thì sang trái
        bx = (int)(p->cx + hw * 0.55 + 6); by = (int)(p->cy - bi->h * 0.5 - 14);
        if (bx + bi->w > c->W - 6) bx = (int)(p->cx - hw * 0.55 - 6 - bi->w);
      } else {                                                  // bay: bong bóng ngay dưới chim
        bx = (int)(p->cx - bi->w / 2.0); by = (int)(p->cy + hh - 6);
      }
      if (bx < 6) bx = 6; if (bx + bi->w > c->W - 6) bx = c->W - 6 - bi->w;
      if (by < 6) by = 6; if (by + bi->h > c->H - 6) by = c->H - 6 - bi->h;
      if (bx < x0) x0 = bx; if (by < y0) y0 = by; if (bx + bi->w > x1) x1 = bx + bi->w; if (by + bi->h > y1) y1 = by + bi->h;
    }
  }
  if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > c->W) x1 = c->W; if (y1 > c->H) y1 = c->H;
  if (x1 <= x0 || y1 <= y0) { scene_begin(sc, 0, 0, 0, 0); return; }
  scene_begin(sc, x0, y0, x1 - x0, y1 - y0);
  if (bi) draw_xf(sc, bi, bx + bi->w / 2.0, by + bi->h / 2.0, 1.0, 0.0, balpha);
  draw_xf(sc, bird, p->cx, p->cy, p->sc, p->ang, 1.0);
}

// ------------------------------------------------------------------ hệ thống
static volatile sig_atomic_t g_stop = 0;
static void on_sig(int s) { (void)s; g_stop = 1; }
static double now_s(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }

static int menu_running(void) {                          // MainUI đang chạy (chỉ vẽ khi ở menu máy)
  DIR *d = opendir("/proc"); if (!d) return 1;
  struct dirent *de; int found = 0;
  while ((de = readdir(d))) {
    if (de->d_name[0] < '0' || de->d_name[0] > '9') continue;
    char path[64], buf[64]; snprintf(path, sizeof path, "/proc/%s/comm", de->d_name);
    FILE *f = fopen(path, "r"); if (!f) continue;
    if (fgets(buf, sizeof buf, f) && strncmp(buf, "MainUI", 6) == 0) found = 1;
    fclose(f); if (found) break;
  }
  closedir(d); return found;
}
static void start_scan(void) {                           // như bản cũ: Tổng quản quét lỗi game nền, kết quả vào prey.away
  FILE *f = fopen("../.guard/away", "w"); if (f) { fputs("1\n", f); fclose(f); }   // One All đọc cờ này để báo cáo khi mở
  unlink("../.guard/scan.done");
  if (!file_exists("../scripts/guard.sh")) { FILE *g = fopen("../.guard/scan.done", "w"); if (g) fclose(g); return; }
  if (system("(sh ../scripts/guard.sh scan; cat ../.guard/prey.tsv >>../.guard/prey.away; touch ../.guard/scan.done) >/dev/null 2>&1 &")) {}
}

#ifndef CHIM_LIB
int main(void) {
  Assets as; memset(&as, 0, sizeof as);
  static const char *nm[6] = {"", "b1.raw", "b2.raw", "b3.raw", "b4.raw", "b5.raw"};
  if (!load_raw("fly.raw", &as.fly)) { fprintf(stderr, "thieu fly.raw\n"); return 3; }
  if (!load_raw("talk.raw", &as.talk)) { fprintf(stderr, "thieu talk.raw\n"); return 3; }
  for (int i = 1; i <= 5; i++) if (!load_raw(nm[i], &as.b[i])) { fprintf(stderr, "thieu %s\n", nm[i]); return 3; }
  if (as.fly.w != 161 || as.fly.h != 128) fprintf(stderr, "canh bao: fly.raw khong phai 161x128, vo canh co the lech\n");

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
  fprintf(stderr, "chimbay 1.9.0: fb %dx%d stride %d trang %d that=%d rgb-shift %d/%d/%d\n", e.W, e.H, e.stride, e.pages, real, e.rs, e.gs, e.bs);

  if (!flap_build(&as.fly, &as.flap)) { fprintf(stderr, "het bo nho\n"); return 6; }   // khung cánh chim "báo lỗi" dựng khi cần (xem vòng lặp)

  Cfg cfg; memset(&cfg, 0, sizeof cfg);
  cfg.W = e.W; cfg.H = e.H; cfg.fly_s = 10; cfg.perch_s = 30;
  // Chân chim chạm giữa mép trên ô One All. Mặc định ứng với ô One All ở hàng 2, cột 2 của tab Ứng dụng (1024x768).
  cfg.px = 210; cfg.py = 274;
  { FILE *f = fopen("perch.conf", "r"); if (f) { int a, b; if (fscanf(f, "%d %d", &a, &b) == 2 && a >= 0 && b >= 0 && a < e.W && b < e.H) { cfg.px = a; cfg.py = b; } fclose(f); } }
  { FILE *f = fopen("timing.conf", "r"); if (f) { int a, b; if (fscanf(f, "%d %d", &a, &b) == 2 && a >= 4 && a <= 120 && b >= 1 && b <= 600) { cfg.fly_s = a; cfg.perch_s = b; } fclose(f); } }
  const int always = getenv("CHIM_ALWAYS") != NULL;
  fprintf(stderr, "chim: bay %.0fs, dau %.0fs, chan chim tai %.0f,%.0f\n", cfg.fly_s, cfg.perch_s, cfg.px, cfg.py);

  Scene sc; memset(&sc, 0, sizeof sc);
  double cyc = cfg.fly_s + cfg.perch_s, vt = 0, last = now_s(), nextchk = 0;
  long cycle_idx = -1, last_cyc = -2; int have_scene = 0, last_wing = -99, last_bub = -1, last_ba = -1; int visible = 0, scan_done = 0, prey = 0, vsync_ok = 1, shown = 0;
  while (!g_stop) {
    double now = now_s(), dt = now - last; last = now; if (dt > 0.25) dt = 0.25;
    const double tick0 = now;
    if (now >= nextchk) {                                  // mỗi 0.5 giây: còn ở menu máy không, có cờ tắt không
      nextchk = now + 0.5;
      if (file_exists("off")) break;
      visible = always || menu_running();
    }
    if (!visible) {                                        // đang ở game/app khác: không vẽ, trả nền, nghỉ
      if (shown) { eng_present(&e, NULL); shown = 0; }
      usleep(200000); last = now_s(); continue;
    }
    vt += dt;
    long k = (long)floor(vt / cyc);
    if (k != cycle_idx) { cycle_idx = k; start_scan(); scan_done = 0; }
    double t = vt - k * cyc;
    if (!scan_done) { scan_done = file_exists("../.guard/scan.done"); if (scan_done) prey = file_nonempty("../.guard/prey.away"); }
    Pose p = pose_at(&cfg, t);
    double ba; int bub = pick_bubble(&cfg, t, scan_done, prey, &ba);
    if (bub == BUB_BAD && !as.talkOk) as.talkOk = flap_build(&as.talk, &as.flapTalk);
    // Chim đứng yên và bong bóng không đổi thì dùng lại cảnh cũ (vẫn vẽ lại mỗi nhịp để chống MainUI vẽ đè)
    const int key_wing = (int)floor((wing_deg(&p, t) - FR_MIN) / FR_STEP + 0.5), key_ba = (int)(ba * 255.0);
    if (!(p.ff == 0 && have_scene && key_wing == last_wing && bub == last_bub && key_ba == last_ba && last_cyc == cycle_idx && sc.w > 0)) {
      build_scene(&sc, &as, &cfg, &p, t, bub, ba);
      last_wing = key_wing; last_bub = bub; last_ba = key_ba; last_cyc = cycle_idx; have_scene = (p.ff == 0);
    }
    eng_present(&e, &sc); shown = 1;
    if (vsync_ok) { uint32_t z = 0; if (ioctl(fd, FBIO_WAITFORVSYNC, &z) != 0) vsync_ok = 0; }
    double spent = now_s() - tick0;                       // vsync trả về ngay (driver giả) thì vẫn nghỉ đủ ~16ms, không ngốn CPU
    if (!vsync_ok || spent < 0.008) usleep(vsync_ok ? 8000 : 16000);
  }
  eng_present(&e, NULL);                                   // thoát: trả sạch nền
  fprintf(stderr, "xong, diem anh bi menu ve de: %ld\n", e.overwritten);
  return 0;
}
#endif
