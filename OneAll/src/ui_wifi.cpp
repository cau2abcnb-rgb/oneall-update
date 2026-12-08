// Bật/tắt Wi-Fi từ giao diện. Chạy scripts/wifi.sh ở tiến trình con để UI không bị treo;
// kết quả cuối cùng lấy từ wifi.result (script đã đọc lại trạng thái thật trước khi ghi).
#include "ui.hpp"
#include "wifi.hpp"
#include <csignal>
#include <cstdio>
#include <fcntl.h>
#include <fstream>
#include <sys/wait.h>
#include <unistd.h>
namespace oneall {

void UI::startWifiJob(const std::string& what) {
  if (wifiPid_ > 0) { setToast("Wi-Fi đang xử lý, đợi xong đã"); return; }
  const std::string script = appHome() + "/scripts/wifi.sh";
  if (access(script.c_str(), R_OK) != 0) { setToast("Thiếu scripts/wifi.sh"); return; }
  std::remove((appHome() + "/wifi.result").c_str());
  // Nhãn hiển thị lấy theo trạng thái đang thấy; script tự đọc lại trạng thái thật trước khi làm.
  const int st = cachedSnapshot_.wifiState;
  const bool turningOff = what == "off" || (what == "toggle" && st >= kWifiOnNoLink && st <= kWifiConnected);
  pid_t pid = fork();
  if (pid == 0) {
    setsid();  // để có thể dừng cả nhóm tiến trình nếu bị treo
    int nul = ::open("/dev/null", O_RDWR);
    if (nul >= 0) { dup2(nul, 0); dup2(nul, 1); dup2(nul, 2); }
    execl("/bin/sh", "sh", script.c_str(), what.c_str(), static_cast<char*>(nullptr));
    _exit(127);
  }
  if (pid < 0) { setToast("Không chạy được tiến trình Wi-Fi"); return; }
  wifiPid_ = pid;
  wifiTurningOff_ = turningOff;
  wifiStart_ = SDL_GetTicks();
  setToast(turningOff ? "Đang tắt Wi-Fi..." : "Đang bật Wi-Fi... có thể mất vài chục giây", 6000);
}

void UI::pollWifiJob() {
  if (wifiPid_ <= 0) return;
  int status = 0;
  pid_t r = waitpid(wifiPid_, &status, WNOHANG);
  if (r != wifiPid_) {
    if (SDL_GetTicks() - wifiStart_ > 70000) {  // chốt chặn: script treo quá lâu
      kill(-wifiPid_, SIGKILL);
      waitpid(wifiPid_, &status, 0);
      wifiPid_ = -1;
      lastSnapshot_ = 0;
      setToast("Wi-Fi: quá thời gian chờ, đã dừng. Xem wifi.log", 7000);
    }
    return;
  }
  wifiPid_ = -1;
  lastSnapshot_ = 0;  // đọc lại trạng thái ngay, không đợi chu kỳ 1 giây
  std::ifstream f(appHome() + "/wifi.result");
  std::string line;
  std::getline(f, line);
  setToast(line.empty() ? "Wi-Fi: không có kết quả, xem wifi.log" : trim(line), 7000);
}

}  // namespace oneall
