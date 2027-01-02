// dongho - màn hình chờ + khóa cho menu máy (vẽ thẳng /dev/fb0).
// Menu máy: 10s không bấm -> khóa, hiện đồng hồ và thời tiết. Nút nguồn (mọi nơi) -> khóa. Giữ START 3s -> mở khóa.
#define STB_TRUETYPE_IMPLEMENTATION
#include "clockface.hpp"
#include "sleep.hpp"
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
#include <string>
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
    if (!r) {   // có firmware chạy chương trình qua tên khác: so thêm tên file trong cmdline
      snprintf(p, sizeof p, "/proc/%d/cmdline", pid); char c[256] = "";
      if ((f = fopen(p, "r"))) {
        size_t n = fread(c, 1, sizeof c - 1, f); c[n] = 0; fclose(f);
        const char *s = strrchr(c, '/'); if (!strcmp(s ? s + 1 : c, name)) r = pid;
      }
    }
  }
  closedir(d); return r;
}
// ---- tạm dừng mọi chương trình đang giữ màn hình (game, app) khi khóa
#define STOPFILE "/tmp/oneall_dongho.stopped"
#define NSTOP 64
static pid_t held[NSTOP]; static int nheld;
static int is_screen(const char *p) {
  return !strcmp(p, "/dev/fb0") || !strncmp(p, "/dev/mali", 9) || !strncmp(p, "/dev/pvr", 8) || !strncmp(p, "/dev/dri/", 9);
}
static void stop_screen_apps(void) {
  // dịch vụ hệ thống: không được dừng (dừng trình đọc nút thì không mở khóa được)
  static const char *keep[] = {"trimui_inputd", "keymon", "hardwareservice", "trimui_scened", "trimui_btmanager", "dongho"};
  DIR *d = opendir("/proc"); if (!d) return;
  struct dirent *e; nheld = 0;
  while (nheld < NSTOP && (e = readdir(d))) {
    pid_t pid = atoi(e->d_name); if (pid <= 1 || pid == getpid()) continue;
    char p[320], name[32] = ""; snprintf(p, sizeof p, "/proc/%d/comm", (int)pid);
    FILE *f = fopen(p, "r"); if (!f) continue;
    if (fgets(name, sizeof name, f)) name[strcspn(name, "\n")] = 0;
    fclose(f);
    int skip = 0; for (const char *k : keep) if (!strncmp(name, k, 15)) skip = 1;
    { char cp[64], cl[256] = ""; snprintf(cp, sizeof cp, "/proc/%s/cmdline", e->d_name); if (FILE *cf = fopen(cp, "r")) { size_t n = fread(cl, 1, sizeof cl - 1, cf); fclose(cf); for (size_t i = 0; i < n; i++) if (!cl[i]) cl[i] = ' '; } if (strstr(cl, "cast.py")) skip = 1; }
    if (skip) continue;
    snprintf(p, sizeof p, "/proc/%d/fd", (int)pid);
    DIR *fdir = opendir(p); if (!fdir) continue;
    struct dirent *x;
    while ((x = readdir(fdir))) {
      char l[320], to[128]; snprintf(l, sizeof l, "/proc/%d/fd/%s", (int)pid, x->d_name);
      ssize_t n = readlink(l, to, sizeof to - 1); if (n <= 0) continue;
      to[n] = 0;
      if (is_screen(to)) { if (!kill(pid, SIGSTOP)) { held[nheld++] = pid; fprintf(stderr, "dung %s (%d)\n", name, (int)pid); } break; }
    }
    closedir(fdir);
  }
  closedir(d);
  FILE *f = fopen(STOPFILE, "w"); if (f) { for (int i = 0; i < nheld; i++) fprintf(f, "%d\n", (int)held[i]); fclose(f); }
}
static void resume_screen_apps(void) {
  for (int i = 0; i < nheld; i++) kill(held[i], SIGCONT);
  nheld = 0; unlink(STOPFILE);
}
// ---- nhạc / truyện đang phát
static int media_kind;   // 1 nhạc, 2 truyện
static std::string slurp(const char *p) {
  std::string r; if (FILE *f = fopen(p, "r")) { char b[4096]; size_t n; while ((n = fread(b, 1, sizeof b, f)) > 0) r.append(b, n); fclose(f); } return r;
}
static void read_media(void) {
  media_kind = 0; face.media.clear();
  if (pid_alive("../Relax/RetroBooks/data/listen.pid")) {
    std::string j = slurp("../Relax/RetroBooks/data/listen.state"), title = "Đang nghe truyện";
    size_t a = j.find("\"book\": \""), b = a == std::string::npos ? a : j.find('"', a + 9);
    if (b != std::string::npos) { title = j.substr(a + 9, b - a - 9); title = title.substr(title.rfind('/') + 1); }
    media_kind = 2; face.media = title; face.mediaPlaying = j.find("\"paused\": true") == std::string::npos;
  } else if (pid_alive("../Relax/Music/data/player.pid")) {
    std::string n = slurp("../Relax/Music/data/now.txt"), l[3]; size_t p = 0;
    for (auto &x : l) { size_t q = n.find('\n', p); if (q == std::string::npos) break; x = n.substr(p, q - p); p = q + 1; }
    if (!l[0].empty() && l[2] != "none") { media_kind = 1; face.media = l[0]; face.mediaPlaying = l[2] == "playing"; }
  }
}
static void media_cmd(const char *c) {
  const char *p = media_kind == 2 ? "../Relax/RetroBooks/data/listen.cmd" : "../Relax/Music/data/control.txt";
  if (media_kind == 1 && !strcmp(c, "stop")) c = "toggle";
  if (FILE *f = fopen(p, "w")) { fputs(c, f); fclose(f); }
}
// ---- đóng app
static std::string cmdline(pid_t pid) {
  char p[64]; snprintf(p, sizeof p, "/proc/%d/cmdline", (int)pid); std::string c = slurp(p);
  for (auto &ch : c) if (!ch) ch = ' ';
  return c;
}
static bool busy(void) {   // đang cập nhật / tạo RAM ảo / sửa firmware: không khóa, không đóng
  DIR *d = opendir("/proc"); if (!d) return false;
  struct dirent *e; bool r = false;
  while (!r && (e = readdir(d))) { int pid = atoi(e->d_name); if (pid <= 0) continue; std::string c = cmdline(pid);
    r = c.find("ota.sh check") != std::string::npos || c.find("ota.sh online") != std::string::npos || c.find("ota.sh local") != std::string::npos || c.find("ota.sh rollback") != std::string::npos || c.find("swap.sh") != std::string::npos; }
  closedir(d); return r;
}
static void end_proc(pid_t pid) { kill(pid, SIGTERM); kill(pid, SIGCONT); }
// Trình phát nhạc đang mở: đóng giao diện, chuyển sang dịch vụ nền để nhạc chạy tiếp và nhận nút khi khóa
static void music_to_background(void) {
  for (int i = 0; i < nheld; i++) {
    char p[64], cwd[320] = ""; snprintf(p, sizeof p, "/proc/%d/cwd", (int)held[i]);
    if (readlink(p, cwd, sizeof cwd - 1) <= 0 || !strstr(cwd, "/Relax/Music")) continue;
    read_media(); const bool playing = media_kind == 1 && face.mediaPlaying;
    snprintf(p, sizeof p, "/proc/%d/status", (int)held[i]); std::string st = slurp(p); size_t a = st.find("PPid:");
    pid_t parent = a == std::string::npos ? 0 : atoi(st.c_str() + a + 5);
    if (parent > 1 && cmdline(parent).find("launch.sh") != std::string::npos) kill(parent, SIGKILL);
    end_proc(held[i]); held[i--] = held[--nheld];
    if (playing) system("(sleep 2; cd ../Relax/Music && MUSIC_AUTOPLAY=1 exec sh launch.sh bg) >/dev/null 2>&1 </dev/null &");
  }
}
static void close_apps(void) {
  int n = 0;
  for (int i = 0; i < nheld; i++) {
    std::string c = cmdline(held[i]);
    if (c.find("MainUI") != std::string::npos || c.find("chimbay") != std::string::npos || c.find("cast.py") != std::string::npos) held[n++] = held[i];
    else {
      char p[64], exe[320] = "", cwd[320] = ""; snprintf(p, sizeof p, "/proc/%d/exe", (int)held[i]); if (readlink(p, exe, sizeof exe - 1) < 0) exe[0] = 0;
      snprintf(p, sizeof p, "/proc/%d/cwd", (int)held[i]); if (readlink(p, cwd, sizeof cwd - 1) < 0) cwd[0] = 0;
      // dịch vụ của firmware (ngoài thẻ nhớ) chỉ tạm dừng, không đóng: đóng nhầm có thể làm máy khởi động lại
      if (strncmp(exe, "/mnt/SDCARD/", 12) && strncmp(cwd, "/mnt/SDCARD/", 12)) held[n++] = held[i];
      else { fprintf(stderr, "dong app %d\n", (int)held[i]); end_proc(held[i]); }
    }
  }
  nheld = n;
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
  int show = 0, locked = 0, leaving = 0, asleep = 0, bright = -1, bg = 0, style = 0, pwr_armed = 0;
  pid_t menu = 0, app = 0, chim = 0;
  clk::LockConf lc; face.app = ".."; static char down[KEY_MAX + 1]; int hat[2] = {0, 0}; double mcheck = 0;
  double last = now_s(), scan = 0, drawn = 0, frame = 0, startAt = 0, pwrAt = 0;
  while (!stop) {
    double t = now_s();
    if (!show && t >= scan) {
      scan = t + 1; lc.load(".."); if (!access("off", F_OK)) break;
      open_inputs();
      pid_t m = find_proc("MainUI"), a = find_proc("oneall");
      if (!!m != !!menu || !!a != !!app) fprintf(stderr, "menu=%d oneall=%d\n", (int)m, (int)a);
      if (m && !menu) last = t;
      menu = m; app = a;
      set_grab(0, 1);   // giữ nút nguồn ở mọi nơi
    }
    int wake = 0, lock = 0, dstyle = 0, dbg = 0, pressed = 0;
    for (int i = 0; i < NDEV; i++) {
      struct input_event e; if (fds[i] < 0) continue;
      while (read(fds[i], &e, sizeof e) == (ssize_t)sizeof e) {
        if (e.type == EV_ABS && (((e.code <= ABS_Y || e.code == ABS_RX || e.code == ABS_RY) && abs(e.value) > 16000) || ((e.code == ABS_Z || e.code == ABS_RZ) && e.value > 100))) last = t;
        if (e.type == EV_KEY && e.code <= KEY_MAX) down[e.code] = e.value != 0;
        if (e.type == EV_ABS && (e.code == ABS_HAT0X || e.code == ABS_HAT0Y)) hat[e.code - ABS_HAT0X] = e.value;
        if (show && !asleep && media_kind && e.type == EV_KEY && e.value == 1) {
          if (e.code == BTN_TL) media_cmd("prev"); else if (e.code == BTN_TR) media_cmd("next");
          else if (e.code == BTN_EAST) media_cmd("toggle"); else if (e.code == BTN_WEST) media_cmd("stop");
          if (e.code == BTN_TL || e.code == BTN_TR || e.code == BTN_EAST || e.code == BTN_WEST) { last = t; mcheck = t + 0.4; continue; }
        }
        if (e.type != EV_KEY && !(e.type == EV_ABS && (e.code == ABS_HAT0X || e.code == ABS_HAT0Y))) continue;
        last = t;
        if (e.value) pressed = 1;
        if (e.type == EV_KEY && e.code == KEY_POWER) {
          if (e.value == 1) { pwr_armed = grabbed[i]; pwrAt = t; fprintf(stderr, "nguon: menu=%d oneall=%d giu=%d\n", (int)menu, (int)app, grabbed[i]); }
          else if (e.value == 0 && pwr_armed && t - pwrAt < 2) lock = 1;
          continue;
        }
        if (e.type == EV_KEY && e.code == BTN_START) startAt = e.value ? (e.value == 1 ? t : startAt) : 0;
        int dv = 0, dh = 0;   // D-pad
        if (e.type == EV_ABS) { if (e.code == ABS_HAT0X) dh = e.value; else dv = e.value; }
        else if (e.code >= BTN_DPAD_UP && e.code <= BTN_DPAD_RIGHT) { if (e.value == 1) { if (e.code <= BTN_DPAD_DOWN) dv = e.code == BTN_DPAD_UP ? -1 : 1; else dh = e.code == BTN_DPAD_LEFT ? -1 : 1; } }
        if (e.type == EV_ABS || (e.code >= BTN_DPAD_UP && e.code <= BTN_DPAD_RIGHT)) { if (show) { dstyle += dv; dbg += dh; } continue; }
        if (show && e.value == 0) wake = 1;   // thoát khi nhả nút, để menu không nhận nhầm
      }
    }
    if (!show && (hat[0] || hat[1] || memchr(down, 1, sizeof down))) last = t;
    int enter = !show && (lock || (lc.idle > 0 && t - last >= lc.idle));
    if (enter && busy()) { enter = 0; last = t; }   // đang cập nhật: luôn sáng, kể cả lỡ bấm nguồn
    if (enter) {
      menu = find_proc("MainUI"); app = find_proc("oneall");
      face.scan("/mnt/SDCARD"); face.loadFont("../assets/DejaVuSans-Bold.ttf"); face.px = canvas;
      FILE *f = fopen("../clock.cfg", "r"); bg = -1; style = 0; if (f) { if (fscanf(f, "%d %d", &bg, &style) < 1) bg = -1; fclose(f); }
      if (bg == -1) bg = face.defaultBg();   // chưa chọn lần nào: dùng ảnh đầu tiên
      if (bg < 0 || bg >= face.backgrounds()) bg = 0;
      if (style < 0 || style >= clk::kStyles) style = 0;
      chim = find_proc("chimbay");
      if (chim) kill(chim, SIGSTOP);
      if (menu) kill(menu, SIGSTOP);
      if (app) kill(app, SIGSTOP);
      stop_screen_apps();
      music_to_background();
      read_media();
      usleep(50000); memcpy(saved, fb, len);
      bright = disp(0x103, 0); if (bright >= 0) disp(0x102, 8);   // kể cả khi màn hình đang tắt
      show = 1; asleep = 0; last = t; locked = 1; leaving = 0; drawn = 0; startAt = 0;   // đứng yên 10s ở menu máy cũng là khóa luôn
      set_grab(1, 1);
      fprintf(stderr, "%s\n", lock ? "khoa (nut nguon)" : "khoa (10s)");
    } else if (show) {
      if (asleep && pressed) { asleep = 0; if (bright >= 0) disp(0x102, 8); drawn = 0; dstyle = dbg = 0; }
      if (!asleep && t >= mcheck) {   // trạng thái phát đổi thì vẽ lại
        mcheck = t + 1; const std::string was = face.media; const bool wp = face.mediaPlaying; read_media();
        if (was != face.media || wp != face.mediaPlaying) drawn = 0;
      }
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
        memcpy(fb, saved, len); if (bright >= 0) disp(0x102, bright);
        set_grab(0, 1);
        if (menu) kill(menu, SIGCONT);
        if (app) kill(app, SIGCONT);
        if (chim) kill(chim, SIGCONT);
        resume_screen_apps();
        show = 0; leaving = 0; last = t;
      } else if (!startAt && clk::kMqAwake[face.mq.active() ? face.mq.awake : 0] > 0 && t - last >= clk::kMqAwake[face.mq.active() ? face.mq.awake : 0] && !busy()) {
        disp(0x102, 0); asleep = 1;
        fprintf(stderr, "ngu\n");
        if (lc.close && !busy()) close_apps();
        bool ok = !access("suspend", F_OK) && !music_running("..") && suspend_device();   // đứng ở đây tới khi bấm nút nguồn
        fprintf(stderr, ok ? "thuc\n" : "chi tat man hinh\n");
        last = now_s();
        if (ok) { asleep = 0; if (bright >= 0) disp(0x102, 8); drawn = 0; }
      } else if (asleep) {   // màn hình tắt: không vẽ gì cho đỡ tốn pin
      } else if (t - drawn >= (hold > 0 || (style >= 4 && style < 14) ? 0.1 : 1.0)) { drawn = frame = t; face.draw(bg, style, locked, hold); face.animate(t); present(); }
      else if (t - frame >= (face.mq.active() ? 0.04 : 0.08)) { frame = t; face.animate(t); present_icons(); }   // ~10 khung/giây
    }
    usleep(show ? (face.mq.active() && !asleep ? 25000 : 50000) : 100000);
  }
  if (show) { memcpy(fb, saved, len); if (bright >= 0) disp(0x102, bright); if (menu) kill(menu, SIGCONT); if (app) kill(app, SIGCONT); if (chim) kill(chim, SIGCONT); resume_screen_apps(); }
  set_grab(0, 0);
  return 0;
}
