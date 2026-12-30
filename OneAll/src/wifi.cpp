#include "wifi.hpp"
#include <algorithm>
#include <arpa/inet.h>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <ifaddrs.h>
#include <iostream>
#include <net/if.h>
#include <sstream>
#include <vector>
namespace fs = std::filesystem;
namespace oneall {
namespace {
// Biến môi trường chỉ dùng để kiểm thử (trỏ vào cây sysfs giả). Trên máy thật không đặt.
std::string envOr(const char* key, const char* def) {
  const char* v = std::getenv(key);
  return v && *v ? v : def;
}
std::string trimS(std::string s) {
  auto a = s.find_first_not_of(" \t\r\n");
  if (a == std::string::npos) return {};
  auto b = s.find_last_not_of(" \t\r\n");
  return s.substr(a, b - a + 1);
}
// Đọc dòng đầu của file; false nếu không mở/đọc được (khác với file rỗng).
bool readLine(const fs::path& p, std::string& out) {
  std::ifstream f(p);
  if (!f) return false;
  std::string s;
  if (!std::getline(f, s)) { out.clear(); return true; }
  out = trimS(s);
  return true;
}
bool startsWith(const std::string& s, const char* p) { return s.rfind(p, 0) == 0; }

void readRfkill(const fs::path& root, WifiInfo& w) {
  std::error_code ec;
  for (const auto& e : fs::directory_iterator(root, fs::directory_options::skip_permission_denied, ec)) {
    std::string type, v;
    if (!readLine(e.path() / "type", type) || type != "wlan") continue;
    if (readLine(e.path() / "soft", v) && v == "1") w.softBlocked = true;
    if (readLine(e.path() / "hard", v) && v == "1") w.hardBlocked = true;
  }
}
std::string readIpv4(const fs::path& netRoot, const std::string& iface, bool testRoot) {
  if (testRoot) {  // kiểm thử: IP lấy từ file giả <root>/<iface>/ipv4
    std::string v;
    return readLine(netRoot / iface / "ipv4", v) ? v : std::string();
  }
  std::string ip;
  struct ifaddrs* ifa = nullptr;
  if (getifaddrs(&ifa) != 0) return ip;
  for (auto* p = ifa; p; p = p->ifa_next) {
    if (!p->ifa_addr || p->ifa_addr->sa_family != AF_INET || iface != p->ifa_name) continue;
    char buf[INET_ADDRSTRLEN]{};
    inet_ntop(AF_INET, &reinterpret_cast<sockaddr_in*>(p->ifa_addr)->sin_addr, buf, sizeof(buf));
    ip = buf;
    break;
  }
  freeifaddrs(ifa);
  return ip;
}
int readSignalDbm(const std::string& iface) {
  std::ifstream f(envOr("ONEALL_WIRELESS_FILE", "/proc/net/wireless"));
  std::string line;
  while (std::getline(f, line)) {
    auto c = line.find(iface + ":");
    if (c == std::string::npos) continue;
    std::istringstream is(line.substr(c + iface.size() + 1));
    std::string st;
    double link = 0, lvl = 0;
    is >> st >> link >> lvl;
    int d = static_cast<int>(lvl);
    // Có 3 kiểu: dBm âm (-55); dBm không dấu (201 = -55); phần trăm 1..100 (nhiều chip Wi-Fi máy cầm tay).
    // Trước đây số phần trăm bị trừ 256 nên sóng đầy vẫn hiện 1 vạch.
    if (d > 100) d -= 256;
    else if (d > 0) d = d / 2 - 100;
    return d;
  }
  return 0;
}
}  // namespace

namespace {
// Danh sách giao diện không dây ứng viên: wlan* trước (theo tên), rồi các giao diện khác (bỏ p2p*/ap*).
std::vector<std::string> candidateIfaces(const fs::path& root) {
  std::vector<std::string> wl, other;
  std::error_code ec;
  for (const auto& e : fs::directory_iterator(root, fs::directory_options::skip_permission_denied, ec)) {
    std::string n = e.path().filename().string();
    std::error_code e2;
    if (startsWith(n, "wlan")) wl.push_back(n);
    else if (!startsWith(n, "p2p") && !startsWith(n, "ap") && (fs::exists(e.path() / "wireless", e2) || fs::exists(e.path() / "phy80211", e2)))
      other.push_back(n);
  }
  std::sort(wl.begin(), wl.end());
  std::sort(other.begin(), other.end());
  wl.insert(wl.end(), other.begin(), other.end());
  return wl;
}
// IPv4 link-local (169.254.x.x) không phải là "đã có IP" thật.
bool realIp(const std::string& ip) { return !ip.empty() && !startsWith(ip, "169.254."); }
int rank(int st) {  // mức "đang hoạt động" để chọn giao diện tốt nhất khi có nhiều wlan
  switch (st) {
    case kWifiConnected: return 5;
    case kWifiOnNoIp: return 4;
    case kWifiOnNoLink: return 3;
    case kWifiOff: return 2;
    case kWifiUnknown: return 1;
    default: return 0;
  }
}
WifiInfo evalIface(const fs::path& netRoot, const std::string& iface, bool testRoot, bool soft, bool hard) {
  WifiInfo w;
  w.iface = iface;
  w.softBlocked = soft;
  w.hardBlocked = hard;
  const fs::path d = netRoot / iface;
  std::string flagsS, oper, carrier;
  const bool haveFlags = readLine(d / "flags", flagsS) && !flagsS.empty();
  const bool haveOper = readLine(d / "operstate", oper) && !oper.empty();
  readLine(d / "carrier", carrier);
  w.rawFlags = flagsS;
  w.rawOper = oper;
  w.rawCarrier = carrier;
  if (!haveFlags && !haveOper) {  // không có căn cứ nào -> không đoán
    w.state = kWifiUnknown;
    return w;
  }
  // IFF_UP (bit 0) = giao diện đã được bật. Không có flags thì suy từ operstate (down = tắt).
  const bool up = haveFlags ? ((std::strtoul(flagsS.c_str(), nullptr, 16) & IFF_UP) != 0) : (oper != "down");
  if (!up) {  // giao diện down = TẮT thật, bất kể rfkill nói gì
    w.state = kWifiOff;
    return w;
  }
  w.ip = readIpv4(netRoot, iface, testRoot);
  if (!realIp(w.ip)) w.ip.clear();
  // Có sóng khi operstate=up, hoặc "unknown"/không đọc được mà carrier không báo 0 và đã có IP
  // (một số driver Realtek/Allwinner báo unknown dù đã kết nối).
  const bool link = oper == "up" || ((oper == "unknown" || oper.empty()) && carrier != "0" && !w.ip.empty());
  // rfkill chỉ thắng khi KHÔNG có bằng chứng đang kết nối thật (có sóng + có IP). Nếu rfkill báo chặn
  // mà giao diện đang up, có sóng và có IP thì rfkill báo sai/cũ -> tin vào kết nối thật.
  if ((soft || hard) && !(link && !w.ip.empty())) {
    w.ip.clear();
    w.state = kWifiOff;
    return w;
  }
  w.rfkillConflict = (soft || hard);
  if (!link) {
    w.ip.clear();  // IP còn sót lại khi đã rớt mạng không phải là "đã kết nối"
    w.state = kWifiOnNoLink;
  } else if (w.ip.empty()) {
    w.state = kWifiOnNoIp;
  } else {
    w.state = kWifiConnected;
  }
  if (link) w.dbm = readSignalDbm(iface);
  return w;
}
}  // namespace

WifiInfo readWifi() {
  WifiInfo base;
  const std::string netEnv = envOr("ONEALL_NET_ROOT", "");
  const bool testRoot = !netEnv.empty();
  const fs::path netRoot = testRoot ? netEnv : "/sys/class/net";
  readRfkill(envOr("ONEALL_RFKILL_ROOT", "/sys/class/rfkill"), base);
  const std::vector<std::string> names = candidateIfaces(netRoot);
  if (names.empty()) {
    base.state = (base.softBlocked || base.hardBlocked) ? kWifiOff : kWifiNone;
    base.text = wifiDescribe(base);
    return base;
  }
  WifiInfo best;
  bool have = false;
  for (const auto& n : names) {
    WifiInfo w = evalIface(netRoot, n, testRoot, base.softBlocked, base.hardBlocked);
    if (!have || rank(w.state) > rank(best.state)) { best = w; have = true; }
  }
  best.text = wifiDescribe(best);
  return best;
}

std::string wifiDescribe(const WifiInfo& w) {
  switch (w.state) {
    case kWifiNone: return "Wi-Fi: không thấy wlan (tắt/không có)";
    case kWifiOff: return w.hardBlocked ? "Wi-Fi: TẮT (khóa phần cứng)" : "Wi-Fi: TẮT";
    case kWifiOnNoLink: return "Wi-Fi: BẬT · chưa kết nối";
    case kWifiOnNoIp: return "Wi-Fi: BẬT · có sóng, chưa có IP";
    case kWifiConnected: return "Wi-Fi: BẬT · " + w.ip + (w.dbm ? " · " + std::to_string(w.dbm) + " dBm" : std::string());
    default: return "Wi-Fi: không đọc được trạng thái";
  }
}

int wifiStatusMain() {
  WifiInfo w = readWifi();
  std::cout << "state=" << w.state << "\niface=" << w.iface << "\nip=" << w.ip << "\ndbm=" << w.dbm
            << "\nhard=" << (w.hardBlocked ? 1 : 0) << "\nsoft=" << (w.softBlocked ? 1 : 0)
            << "\nrfkill_conflict=" << (w.rfkillConflict ? 1 : 0) << "\nraw_flags=" << w.rawFlags << "\nraw_operstate=" << w.rawOper
            << "\nraw_carrier=" << w.rawCarrier << "\ntext=" << w.text << "\n";
  return 0;
}
}  // namespace oneall
