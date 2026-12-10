#pragma once
#include "common.hpp"
#include <utility>
#include <map>
#include <functional>
namespace oneall {
// App vừa được khởi chạy (để Tổng quản ghi lại app nào thoát lỗi/crash).
struct LastLaunch { std::string id, name, path; };
void setLastLaunch(const AppEntry& a);
const LastLaunch& lastLaunch();
class AppManager {
 public:
  std::vector<AppEntry> scan() const;
  bool toggleHidden(const AppEntry& app, std::string& message) const;
  std::pair<int,int> hideAll();
  std::pair<int,int> restoreAll();
  pid_t launch(const AppEntry& app, std::string& message) const;
  pid_t launchBuiltin(const AppEntry& app, std::string& message) const; // app dựng sẵn trong One All (Relax/<tên>/launch.sh)
  std::vector<std::string> diagnose(const AppEntry& app) const;
  bool repairSafe(const AppEntry& app, std::string& message) const;
  // Siêu dữ liệu người dùng (meta.tsv): yêu thích, bảo vệ, nhóm, tên hiển thị, thứ tự
  std::map<std::string,Meta> loadMeta() const;
  bool updateMeta(const std::string& id, const std::function<void(Meta&)>& f) const;
  bool moveApp(const std::vector<AppEntry>& all, const std::string& id, int delta) const;
};
}
