// dongho - màn hình chờ + khóa cho menu máy (vẽ thẳng /dev/fb0).
// Menu máy: 10s không bấm -> đồng hồ mờ. Nút nguồn -> khóa. Giữ START 3s -> mở khóa.
#define STB_TRUETYPE_IMPLEMENTATION
#include "clockface.hpp"
#include <dirent.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define NDEV 16
static int W = 1024, H = 768, STRIDE = 1024, PAGES = 1;
static uint32_t *fb, *saved, *canvas;
static volatile sig_atomic_t stop;
static void on_sig(int s) { (void)s; stop = 1; }
static double now_s(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

static clk::Face face;
static void present(void) {
  for (int p = 0; p < PAGES; p++)
    for (int y = 0; y < H; y++) memcpy(fb + ((size_t)p * H + y) * STRIDE, canvas + (size_t)y * W, (size_t)W * 4);
}
static void present_icons(void) {   // khung hình động: chỉ chép các ô icon, không chép cả màn hình
  for (const auto &k : face.icons)
    for (int p = 0; p < PAGES && k.x + k.w <= W && k.y + k.h <= H; p++)
      for (int y = k.y; y < k.y + k.h; y++) memcpy(fb + ((size_t)p * H + y) * STRIDE + k.x, canvas + (size_t)y * W + k.x, (size_t)k.w * 4);
}
static int disp(unsigned long cmd, int v) {
  int fd = open("/dev/disp", O_RDWR); if (fd < 0) return -1;
  unsigned long a[4] = {0, (unsigned long)v, 0, 0};
  int r = ioctl(fd, cmd, a); close(fd); return r;
}
// ---- tiến trình menu / One All
static pid_t find_proc(const char *name) {
  DIR *d = opendir("/proc"); if (!d) return 0;
  struct dirent *e; pid_t r = 0;
  while (!r && (e = readdir(d))) {
    int pid = atoi(e->d_name); if (pid <= 0) continue;
    char p[64], b[32] = ""; snprintf(p, sizeof p, "/proc/%d/comm", pid);
    FILE *f = fopen(p, "r"); if (!f) continue;
    if (fgets(b, sizeof b, f)) { b[strcspn(b, "\n")] = 0; if (!strcmp(b, name)) r = pid; }
    fclose(f);
  }
  closedir(d); return r;
}
// ---- nút bấm
static int fds[NDEV], ispower[NDEV], grabbed[NDEV];
static void open_inputs(void) {
  for (int i = 0; i < NDEV; i++) {
    if (fds[i] >= 0) continue;
    char p[32]; snprintf(p, sizeof p, "/dev/input/event%d", i);
    fds[i] = open(p, O_RDONLY | O_NONBLOCK); grabbed[i] = 0; if (fds[i] < 0) continue;
    unsigned char k[KEY_MAX / 8 + 1] = {0}; ioctl(fds[i], EVIOCGBIT(EV_KEY, sizeof k), k);
    ispower[i] = (k[KEY_POWER / 8] >> (KEY_POWER % 8) & 1) && !(k[BTN_START / 8] >> (BTN_START % 8) & 1);
  }
}
static void set_grab(int all, int power) {
  for (int i = 0; i < NDEV; i++) {
    int want = fds[i] >= 0 && (all || (power && ispower[i]));
    if (fds[i] >= 0 && want != grabbed[i]) {
      if (ioctl(fds[i], EVIOCGRAB, want) == 0) grabbed[i] = want;
      else { fprintf(stderr, "grab event%d loi\n", i); }
    }
  }
}

int main(void) {
  int lk = open("/tmp/oneall_dongho.lock", O_CREAT | O_RDWR, 0600);
  if (lk < 0 || flock(lk, LOCK_EX | LOCK_NB)) return 0;
  const char *test = getenv("DONGHO_TEST");
  if (test) {   // thử trên máy tính: xuất ảnh PPM rồi thoát
    canvas = (uint32_t*)calloc((size_t)W * H, 4); face.px = canvas; face.loadFont("../assets/DejaVuSans-Bold.ttf"); face.scan(getenv("SD") ? getenv("SD") : "/mnt/SDCARD"); face.draw(atoi(getenv("BG") ? getenv("BG") : "0"), atoi(getenv("STYLE") ? getenv("STYLE") : "0"), false, 0); face.animate(atof(getenv("T") ? getenv("T") : "0"));
    FILE *f = fopen(test, "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H);
    for (int i = 0; i < W * H; i++) { fputc(canvas[i] >> 16 & 255, f); fputc(canvas[i] >> 8 & 255, f); fputc(canvas[i] & 255, f); }
    return fclose(f);
  }
  int fbfd = open("/dev/fb0", O_RDWR); struct fb_var_screeninfo vi; struct fb_fix_screeninfo fi;
  if (fbfd < 0 || ioctl(fbfd, FBIOGET_VSCREENINFO, &vi) || ioctl(fbfd, FBIOGET_FSCREENINFO, &fi) || vi.bits_per_pixel != 32) { fprintf(stderr, "khong mo duoc fb\n"); return 2; }
  W = vi.xres; H = vi.yres; STRIDE = fi.line_length / 4;
  PAGES = vi.yres_virtual / vi.yres; if (PAGES < 1) PAGES = 1; if (PAGES > 3) PAGES = 3;
  size_t len = (size_t)fi.line_length * H * PAGES;
  fb = (uint32_t*)mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_SHARED, fbfd, 0);
  saved = (uint32_t*)malloc(len); canvas = (uint32_t*)malloc((size_t)W * H * 4);
  if (fb == MAP_FAILED || !saved || !canvas) return 3;
  signal(SIGTERM, on_sig); signal(SIGINT, on_sig); signal(SIGHUP, on_sig);
  for (int i = 0; i < NDEV; i++) fds[i] = -1;
  int show = 0, locked = 0, leaving = 0, bright = -1, bg = 0, style = 0, pwr_armed = 0;
  pid_t menu = 0, app = 0, chim = 0;
  double last = now_s(), scan = 0, drawn = 0, frame = 0, startAt = 0, pwrAt = 0;
  while (!stop) {
    double t = now_s();
    if (!show && t >= scan) {
      scan = t + 1; if (!access("off", F_OK)) break;
      open_inputs();
      pid_t m = find_proc("MainUI"); if (m && !menu) last = t; menu = m;
      app = find_proc("oneall");
      set_grab(0, menu || app);
    }
    int wake = 0, lock = 0, dstyle = 0, dbg = 0;
    for (int i = 0; i < NDEV; i++) {
      struct input_event e; if (fds[i] < 0) continue;
      while (read(fds[i], &e, sizeof e) == (ssize_t)sizeof e) {
        if (e.type != EV_KEY && !(e.type == EV_ABS && (e.code == ABS_HAT0X || e.code == ABS_HAT0Y))) continue;
        last = t;
        if (e.type == EV_KEY && e.code == KEY_POWER) {
          if (e.value == 1) { pwr_armed = grabbed[i]; pwrAt = t; }
          else if (e.value == 0 && pwr_armed && t - pwrAt < 2) lock = 1;
          continue;
        }
        if (e.type == EV_KEY && e.code == BTN_START) startAt = e.value ? (e.value == 1 ? t : startAt) : 0;
        int dv = 0, dh = 0;   // D-pad
        if (e.type == EV_ABS) { if (e.code == ABS_HAT0X) dh = e.value; else dv = e.value; }
        else if (e.code >= BTN_DPAD_UP && e.code <= BTN_DPAD_RIGHT) { if (e.value == 1) { if (e.code <= BTN_DPAD_DOWN) dv = e.code == BTN_DPAD_UP ? -1 : 1; else dh = e.code == BTN_DPAD_LEFT ? -1 : 1; } }
        if (e.type == EV_ABS || (e.code >= BTN_DPAD_UP && e.code <= BTN_DPAD_RIGHT)) { if (show && !locked) { dstyle += dv; dbg += dh; } continue; }
        if (show && e.value == 0) wake = 1;   // thoát khi nhả nút, để menu không nhận nhầm
      }
    }
    int enter = !show && (lock || (menu && t - last >= 10));
    if (enter) {
      face.scan("/mnt/SDCARD"); face.loadFont("../assets/DejaVuSans-Bold.ttf"); face.px = canvas;
      FILE *f = fopen("../clock.cfg", "r"); bg = 0; style = 0; if (f) { if (fscanf(f, "%d %d", &bg, &style) < 1) bg = 0; fclose(f); }
      if (bg < 0 || bg >= face.backgrounds()) bg = 0;
      if (style < 0 || style >= clk::kStyles) style = 0;
      chim = find_proc("chimbay");
      if (chim) kill(chim, SIGSTOP);
      if (menu) kill(menu, SIGSTOP);
      if (app) kill(app, SIGSTOP);
      usleep(50000); memcpy(saved, fb, len);
      bright = disp(0x103, 0); if (bright > 8) disp(0x102, 8);
      show = 1; locked = lock; leaving = 0; drawn = 0; startAt = 0;
      set_grab(1, 1);
      fprintf(stderr, "%s\n", lock ? "khoa" : "cho");
    } else if (show) {
      if (lock && !locked) { locked = 1; drawn = 0; }
      if (dstyle || dbg) {
        int n = face.backgrounds();
        style = (style + (dstyle > 0) - (dstyle < 0) + clk::kStyles) % clk::kStyles;
        bg = (bg + (dbg > 0) - (dbg < 0) + n) % n;
        FILE *f = fopen("../clock.cfg", "w"); if (f) { fprintf(f, "%d %d", bg, style); fclose(f); }
        drawn = 0;
      }
      double hold = locked && startAt ? (t - startAt) / 3.0 : 0;
      if (hold >= 1) { locked = 0; leaving = 1; startAt = startAt ? startAt : t; }
      if ((!locked && !leaving && wake) || (leaving && !startAt)) {
        memcpy(fb, saved, len); if (bright > 8) disp(0x102, bright);
        set_grab(0, 1);
        if (menu) kill(menu, SIGCONT);
        if (app) kill(app, SIGCONT);
        if (chim) kill(chim, SIGCONT);
        show = 0; leaving = 0; last = t;
      } else if (t - drawn >= (hold > 0 ? 0.1 : 1.0)) { drawn = frame = t; face.draw(bg, style, locked, hold); face.animate(t); present(); }
      else if (t - frame >= 0.08) { frame = t; face.animate(t); present_icons(); }   // ~10 khung/giây
    }
    usleep(show ? 50000 : 100000);
  }
  if (show) { memcpy(fb, saved, len); if (bright > 8) disp(0x102, bright); if (menu) kill(menu, SIGCONT); if (app) kill(app, SIGCONT); if (chim) kill(chim, SIGCONT); }
  set_grab(0, 0);
  return 0;
}
