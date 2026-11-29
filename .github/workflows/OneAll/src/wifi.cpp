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

std::string findIface(const fs::path& root) {
  std::vector<std::string> names;
  std::error_code ec;
  for (const auto& e : fs::directory_iterator(root, fs::directory_options::skip_permission_denied, ec)) {
    std::string n = e.path().filename().string();
    std::error_code e2;
    if (fs::exists(e.path() / "wireless", e2) || fs::exists(e.path() / "phy80211", e2) || startsWith(n, "wlan"))
      names.push_back(n);
  }
  std::sort(names.begin(), names.end());
  for (const auto& n : names) if (startsWith(n, "wlan")) return n;  // ưu tiên wlan0
  for (const auto& n : names) if (!startsWith(n, "p2p") && !startsWith(n, "ap")) return n;
  return {};
}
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
    if (d > 0) d -= 256;  // một số driver báo dạng không dấu
    return d;
  }
  return 0;
}
}  // namespace

WifiInfo readWifi() {
  WifiInfo w;
  const std::string netEnv = envOr("ONEALL_NET_ROOT", "");
  const bool testRoot = !netEnv.empty();
  const fs::path netRoot = testRoot ? netEnv : "/sys/class/net";
  readRfkill(envOr("ONEALL_RFKILL_ROOT", "/sys/class/rfkill"), w);
  w.iface = findIface(netRoot);
  if (w.iface.empty()) {
    w.state = (w.softBlocked || w.hardBlocked) ? kWifiOff : kWifiNone;
    w.text = wifiDescribe(w);
    return w;
  }
  const fs::path d = netRoot / w.iface;
  std::string flagsS, oper, carrier;
  const bool haveFlags = readLine(d / "flags", flagsS) && !flagsS.empty();
  const bool haveOper = readLine(d / "operstate", oper) && !oper.empty();
  readLine(d / "carrier", carrier);
  if (!haveFlags && !haveOper) {  // không có căn cứ nào -> không đoán
    w.state = kWifiUnknown;
    w.text = wifiDescribe(w);
    return w;
  }
  // IFF_UP (bit 0) = giao diện đã được bật. Không có flags thì suy từ operstate (down = tắt).
  const bool up = haveFlags ? ((std::strtoul(flagsS.c_str(), nullptr, 16) & IFF_UP) != 0) : (oper != "down");
  if (w.softBlocked || w.hardBlocked || !up) {
    w.state = kWifiOff;
    w.text = wifiDescribe(w);
    return w;
  }
  w.ip = readIpv4(netRoot, w.iface, testRoot);
  // Có sóng khi operstate=up, hoặc "unknown" mà carrier không báo 0 (một số driver Realtek báo unknown).
  const bool link = oper == "up" || (oper == "unknown" && carrier != "0" && !w.ip.empty());
  if (!link) {
    w.ip.clear();  // IP còn sót lại khi đã rớt mạng không phải là "đã kết nối"
    w.state = kWifiOnNoLink;
  } else if (w.ip.empty()) {
    w.state = kWifiOnNoIp;
  } else {
    w.state = kWifiConnected;
  }
  if (link) w.dbm = readSignalDbm(w.iface);
  w.text = wifiDescribe(w);
  return w;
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
            << "\nhard=" << (w.hardBlocked ? 1 : 0) << "\nsoft=" << (w.softBlocked ? 1 : 0) << "\ntext=" << w.text << "\n";
  return 0;
}
}  // namespace oneall
