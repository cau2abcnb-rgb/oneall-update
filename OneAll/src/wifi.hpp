#pragma once
// Đọc trạng thái Wi-Fi THẬT từ kernel (sysfs). Không phụ thuộc SDL để dễ kiểm thử.
// Nguyên tắc: chỉ khẳng định điều đọc được; không chắc thì báo "không xác định", không đoán.
#include <string>
namespace oneall {
enum WifiState {
  kWifiNone = 0,       // không thấy giao diện không dây (và không có rfkill chặn)
  kWifiOff = 1,        // TẮT: giao diện down hoặc radio bị rfkill chặn
  kWifiOnNoLink = 2,   // BẬT, chưa kết nối mạng nào
  kWifiOnNoIp = 3,     // BẬT, đã kết nối sóng nhưng chưa có địa chỉ IP
  kWifiConnected = 4,  // BẬT, đã kết nối và có IP
  kWifiUnknown = 5     // có giao diện nhưng không đọc được trạng thái
};
struct WifiInfo {
  int state{kWifiNone};
  std::string iface, ip, text;
  int dbm{0};              // chỉ có ý nghĩa khi state là 3 hoặc 4
  bool hardBlocked{false}; // công tắc phần cứng chặn radio (không bật được bằng phần mềm)
  bool softBlocked{false};
  // Bằng chứng thô (để chẩn đoán khi báo sai) và cờ "rfkill báo chặn nhưng thực tế đang kết nối".
  std::string rawFlags, rawOper, rawCarrier;
  bool rfkillConflict{false};
};
WifiInfo readWifi();
std::string wifiDescribe(const WifiInfo& w);
// In trạng thái dạng key=value ra stdout (dùng cho scripts/wifi.sh và kiểm thử): oneall --wifi-status
int wifiStatusMain();
}
