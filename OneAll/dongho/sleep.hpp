#pragma once
// Ngủ tiết kiệm pin, dùng chung cho màn hình khóa (dongho) và đồng hồ chờ trong One All.
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <unistd.h>
#include <string>
#define SLEEP_AFTER 15.0   // giây không bấm gì
// nhạc nền đang chạy thì chỉ tắt màn hình, không cho máy ngủ
static inline bool pid_alive(const std::string &path) {
  FILE *f = fopen(path.c_str(), "r"); if (!f) return false;
  int pid = 0; int n = fscanf(f, "%d", &pid); fclose(f);
  return n == 1 && pid > 1 && !kill(pid, 0);
}
static inline bool music_running(const std::string &appDir) {
  return pid_alive(appDir + "/Relax/Music/data/player.pid") || pid_alive(appDir + "/Relax/RetroBooks/data/listen.pid") || pid_alive(appDir + "/cast/cast.pid");
}
// ghi "mem" sẽ đứng ở đây tới khi máy thức; false = kernel không cho ngủ
static inline bool suspend_device(void) {
  sync();
  int fd = open("/sys/power/state", O_WRONLY); if (fd < 0) return false;
  bool ok = write(fd, "mem", 3) == 3; close(fd); return ok;
}
