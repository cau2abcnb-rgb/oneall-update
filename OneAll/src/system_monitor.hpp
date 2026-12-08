#pragma once
#include "common.hpp"
namespace oneall {
class SystemMonitor {
 public:
  SystemSnapshot snapshot() const;
  static std::string formatBytes(std::uint64_t bytes);
  static std::string formatMiB(std::uint64_t bytes);
};
}
