#pragma once
// Bước 2 – bộ quét lỗi của chim tổng quản (không phụ thuộc SDL, dễ kiểm thử).
// Đọc phần log MỚI của từng app (và của chính One All), phân loại lỗi,
// rồi ghi ERROR_REPORT.txt nằm trong thư mục của app đó.
#include "common.hpp"
#include <map>
#include <string>
#include <vector>

namespace oneall {

struct GuardIssue {
  std::string kind;    // nhãn lỗi tiếng Việt, ví dụ "Thiếu thư viện .so"
  std::string detail;  // dòng log gốc (đã cắt ngắn)
  std::string source;  // tên file log chứa dòng này
  long long lastAt{0}; // thời điểm phát hiện (giây Unix)
  int count{0};
};

// Phân loại một dòng log. Trả false nếu dòng không phải lỗi; kind nhận nhãn lỗi.
bool classifyLogLine(const std::string& line, std::string& kind);

class Guard {
 public:
  static constexpr const char* kReportName = "ERROR_REPORT.txt";
  static constexpr long long kActiveWindowSec = 30 * 60;  // lỗi trong 30 phút gần nhất còn "đang chờ"

  // Quét log của các app và One All (id "ONE_ALL"). Mỗi file chỉ đọc phần mới từ lần trước.
  void scan(const std::vector<AppEntry>& apps, const std::string& oneallHome, long long nowSec);

  // Số app đang có lỗi chưa xử lý.
  int activeApps(long long nowSec) const;
  // Số loại lỗi đang chờ của một app (0 nếu không có).
  int activeIssues(const std::string& appId, long long nowSec) const;
  // Một câu tóm tắt để chim nói, ví dụ "Tên app: Thiếu thư viện .so" ("" nếu không có lỗi).
  std::string headline(long long nowSec) const;
  // Tóm tắt nhiều dòng để đưa vào ngữ cảnh chat AI.
  std::string summaryText(long long nowSec) const;
  // Đánh dấu đã xem báo cáo của app: lỗi trước thời điểm này không còn "đang chờ".
  void acknowledge(const std::string& appId, long long nowSec);
  // Đường dẫn báo cáo và danh sách lỗi (để hiển thị).
  std::string reportPath(const std::string& appId) const;
  bool hasReport(const std::string& appId) const;

 private:
  struct AppState {
    std::string name, dir, reportFile;
    std::vector<GuardIssue> issues;  // tối đa kMaxIssues, mới nhất ở cuối
    long long lastErrAt{0};          // lần cuối phát hiện lỗi mới
    long long ackAt{0};              // lần cuối người dùng xem báo cáo
  };
  static constexpr size_t kMaxIssues = 60;
  void scanOne(const std::string& id, const std::string& name, const std::string& dir, long long now);
  void addIssue(AppState& st, const std::string& kind, const std::string& detail, const std::string& src, long long now);
  void writeReport(const std::string& id, AppState& st, long long now) const;

  std::map<std::string, AppState> apps_;
  std::map<std::string, long long> offsets_;  // đường dẫn file log -> byte đã đọc
};

}  // namespace oneall
