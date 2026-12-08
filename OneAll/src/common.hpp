#pragma once
#include <cstdint>
#include <string>
#include <vector>
#include <sys/types.h>

#define ONEALL_VERSION "1.6.10"
namespace oneall {
struct AppEntry {
  std::string id, name, path, configPath, launchPath, iconPath, iconSelPath;
  std::string origName, group, alias; bool hidden{false}, fav{false}, prot{false}; int order{-1};
};
struct Meta { bool fav{false}, prot{false}; std::string group, alias; int order{-1}; };
struct SystemSnapshot {
  std::uint64_t memTotalKb{0}, memAvailableKb{0};
  double temperatureC{0}; bool temperatureAvailable{false};
  std::uint64_t storageTotalBytes{0}, storageAvailableBytes{0}; bool storageAvailable{false}; std::string storagePath;
  std::uint64_t zramDiskBytes{0}, zramOriginalBytes{0}, zramCompressedBytes{0}, zramUsedBytes{0};
  bool zramAvailable{false}, swapActive{false};
  std::uint64_t swapTotalKb{0}, swapUsedKb{0}; std::string swapBackend, swapFile;
  std::string governor, timeText;
  int batteryPct{-1}; std::string batteryStatus;
  std::string wifiIface, wifiIp, wifiText; int wifiDbm{0}; bool wifiUp{false}; int wifiState{0}; bool wifiHard{false};
};
std::string appsRoot();
std::string appHome();
std::string trim(std::string s);
}
