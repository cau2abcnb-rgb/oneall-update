// Bước 2 – quét log, phân loại lỗi, ghi ERROR_REPORT.txt (xem guard.hpp).
#include "guard.hpp"
#include <algorithm>
#include <cctype>
#include <cstring>
#include <ctime>
#include <cstdio>
#include <filesystem>
#include <fstream>

namespace oneall {
namespace fs = std::filesystem;

namespace {
const long long kFirstReadBytes = 64 * 1024;   // lần đầu chỉ đọc phần cuối file
const long long kMaxReadBytes = 256 * 1024;    // mỗi lần quét đọc tối đa
const size_t kMaxDetail = 160;

std::string lowerCopy(const std::string& s) {
  std::string l(s);
  for (auto& c : l) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  return l;
}

std::string cleanLine(const std::string& s) {
  std::string out;
  out.reserve(s.size());
  for (unsigned char c : s) {
    if (c == '\r' || c == '\t') { out.push_back(' '); continue; }
    if (c < 0x20) continue;
    out.push_back(static_cast<char>(c));
  }
  while (!out.empty() && out.back() == ' ') out.pop_back();
  size_t a = out.find_first_not_of(' ');
  out = a == std::string::npos ? std::string() : out.substr(a);
  if (out.size() > kMaxDetail) out = out.substr(0, kMaxDetail) + "...";
  return out;
}

std::string stamp(long long sec) {
  std::time_t t = static_cast<std::time_t>(sec);
  std::tm tmv{};
  localtime_r(&t, &tmv);
  char buf[64];
  std::snprintf(buf, sizeof(buf), "%02d/%02d/%04d %02d:%02d:%02d", tmv.tm_mday, tmv.tm_mon + 1,
                tmv.tm_year + 1900, tmv.tm_hour, tmv.tm_min, tmv.tm_sec);
  return buf;
}

std::string hms(long long sec) {
  std::time_t t = static_cast<std::time_t>(sec);
  std::tm tmv{};
  localtime_r(&t, &tmv);
  char buf[16];
  std::snprintf(buf, sizeof(buf), "%02d:%02d:%02d", tmv.tm_hour, tmv.tm_min, tmv.tm_sec);
  return buf;
}

bool isLogFile(const fs::path& p) {
  std::string fn = p.filename().string();
  if (fn == Guard::kReportName) return false;
  std::string ext = lowerCopy(p.extension().string());
  if (ext == ".log" || ext == ".out" || ext == ".err") return true;
  std::string lfn = lowerCopy(fn);
  return ext == ".txt" && (lfn.find("err") != std::string::npos || lfn.find("crash") != std::string::npos);
}
}  // namespace

bool classifyLogLine(const std::string& raw, std::string& kind) {
  const std::string l = lowerCopy(raw);
  auto has = [&](const char* s) { return l.find(s) != std::string::npos; };
  if (has("segmentation fault") || has("sigsegv")) { kind = "Crash (segfault)"; return true; }
  if (has("illegal instruction")) { kind = "Sai kiến trúc CPU (cần bản arm64)"; return true; }
  if (has("cannot open shared object") || has("error while loading shared libraries")) {
    kind = "Thiếu thư viện .so"; return true;
  }
  if (has("no such file or directory")) { kind = "Thiếu file hoặc thư mục"; return true; }
  if (has("permission denied")) { kind = "Không có quyền truy cập"; return true; }
  if (has("out of memory") || has("cannot allocate memory")) { kind = "Hết RAM"; return true; }
  if (has("traceback (most recent call last)")) { kind = "Lỗi Python (traceback)"; return true; }
  static const char* const kPy[] = {"ModuleNotFoundError", "ImportError", "NameError", "TypeError", "KeyError",
                                    "ValueError", "AttributeError", "RuntimeError", "OSError", "IndexError",
                                    "ZeroDivisionError"};
  for (const char* e : kPy) {
    size_t p = l.find(lowerCopy(e));
    if (p != std::string::npos) {
      kind = std::string("Lỗi Python: ") + raw.substr(p, std::strlen(e));
      return true;
    }
  }
  if (has("timed out") || has("timeout")) { kind = "Quá thời gian chờ"; return true; }
  if (has("fatal") || has("error:") || has("[error]") || has("exception") || has("failed")) {
    kind = "Lỗi chung"; return true;
  }
  return false;
}

void Guard::scan(const std::vector<AppEntry>& apps, const std::string& oneallHome, long long nowSec) {
  for (const auto& a : apps) {
    if (a.id.empty() || a.id == "ONE_ALL") continue;
    scanOne(a.id, a.name.empty() ? a.id : a.name, a.path, nowSec);
  }
  scanOne("ONE_ALL", "One All", oneallHome, nowSec);
}

void Guard::scanOne(const std::string& id, const std::string& name, const std::string& dir, long long now) {
  std::error_code ec;
  if (dir.empty() || !fs::is_directory(dir, ec)) return;

  std::vector<fs::path> files;
  auto collect = [&](const fs::path& folder) {
    std::error_code e2;
    if (!fs::is_directory(folder, e2)) return;
    for (fs::directory_iterator it(folder, e2), end; !e2 && it != end; it.increment(e2)) {
      std::error_code e3;
      if (it->is_regular_file(e3) && isLogFile(it->path())) files.push_back(it->path());
    }
  };
  collect(fs::path(dir));
  collect(fs::path(dir) / "logs");

  AppState& st = apps_[id];
  if (st.name.empty()) {
    st.name = name;
    st.dir = dir;
    st.reportFile = (fs::path(dir) / kReportName).string();
  }
  bool changed = false;
  for (const auto& p : files) {
    const std::string key = p.string();
    std::error_code e4;
    const long long size = static_cast<long long>(fs::file_size(p, e4));
    if (e4) continue;
    long long off;
    auto it = offsets_.find(key);
    if (it == offsets_.end()) off = std::max(0LL, size - kFirstReadBytes);
    else off = it->second;
    if (size < off) off = 0;  // file bị cắt/ghi lại
    if (size == off) { offsets_[key] = size; continue; }
    long long n = size - off;
    if (n > kMaxReadBytes) { off = size - kMaxReadBytes; n = kMaxReadBytes; }

    std::ifstream f(p, std::ios::binary);
    if (!f) continue;
    f.seekg(off);
    std::string chunk(static_cast<size_t>(n), '\0');
    f.read(&chunk[0], n);
    chunk.resize(static_cast<size_t>(f.gcount()));
    offsets_[key] = off + static_cast<long long>(chunk.size());

    size_t start = 0;
    const std::string src = p.filename().string();
    while (start < chunk.size()) {
      size_t nl = chunk.find('\n', start);
      std::string line = chunk.substr(start, nl == std::string::npos ? std::string::npos : nl - start);
      start = nl == std::string::npos ? chunk.size() : nl + 1;
      std::string kind;
      if (!classifyLogLine(line, kind)) continue;
      addIssue(st, kind, cleanLine(line), src, now);
      changed = true;
    }
  }
  if (changed) writeReport(id, st, now);
}

void Guard::addIssue(AppState& st, const std::string& kind, const std::string& detail,
                     const std::string& src, long long now) {
  st.lastErrAt = now;
  for (auto& is : st.issues) {
    if (is.kind == kind && is.detail == detail) { is.count++; is.lastAt = now; is.source = src; return; }
  }
  GuardIssue g;
  g.kind = kind; g.detail = detail; g.source = src; g.lastAt = now; g.count = 1;
  st.issues.push_back(g);
  if (st.issues.size() > kMaxIssues) st.issues.erase(st.issues.begin());
}

void Guard::writeReport(const std::string& id, AppState& st, long long now) const {
  (void)id;
  std::string out;
  out += "BÁO CÁO LỖI · " + st.name + "\n";
  out += "Cập nhật: " + stamp(now) + "\n";
  out += "Nguồn: log trong thư mục app (ERROR_REPORT.txt do One All tạo, tự cập nhật)\n";
  out += "----------------------------------------------------------------\n";
  if (st.issues.empty()) {
    out += "Không phát hiện lỗi.\n";
  } else {
    for (auto it = st.issues.rbegin(); it != st.issues.rend(); ++it) {
      out += "[" + hms(it->lastAt) + "] " + it->kind + "  x" + std::to_string(it->count) + "\n";
      out += "    " + it->detail + "\n";
      out += "    File: " + it->source + "\n\n";
    }
  }
  const std::string tmp = st.reportFile + ".tmp";
  {
    std::ofstream f(tmp, std::ios::binary | std::ios::trunc);
    if (!f) return;
    f << out;
  }
  std::error_code ec;
  fs::rename(tmp, st.reportFile, ec);  // ghi xong mới thay file cũ, tránh báo cáo nửa vời
  if (ec) fs::remove(tmp, ec);
}

int Guard::activeApps(long long now) const {
  int n = 0;
  for (const auto& kv : apps_) {
    const auto& st = kv.second;
    if (!st.issues.empty() && st.lastErrAt > st.ackAt && now - st.lastErrAt <= kActiveWindowSec) ++n;
  }
  return n;
}

int Guard::activeIssues(const std::string& appId, long long now) const {
  auto it = apps_.find(appId);
  if (it == apps_.end()) return 0;
  const auto& st = it->second;
  if (st.lastErrAt <= st.ackAt || now - st.lastErrAt > kActiveWindowSec) return 0;
  return static_cast<int>(st.issues.size());
}

std::string Guard::headline(long long now) const {
  const AppState* best = nullptr;
  for (const auto& kv : apps_) {
    const auto& st = kv.second;
    if (st.issues.empty() || st.lastErrAt <= st.ackAt || now - st.lastErrAt > kActiveWindowSec) continue;
    if (!best || st.lastErrAt > best->lastErrAt) best = &st;
  }
  if (!best) return "";
  return best->name + ": " + best->issues.back().kind;
}

std::string Guard::summaryText(long long now) const {
  std::string out;
  for (const auto& kv : apps_) {
    const auto& st = kv.second;
    if (st.issues.empty() || st.lastErrAt <= st.ackAt || now - st.lastErrAt > kActiveWindowSec) continue;
    const auto& is = st.issues.back();
    out += "- " + st.name + ": " + is.kind + " (x" + std::to_string(is.count) + "), chi tiết: " + is.detail + "\n";
  }
  if (out.empty()) out = "Hiện không có lỗi nào đang chờ.\n";
  return out;
}

void Guard::acknowledge(const std::string& appId, long long now) {
  auto it = apps_.find(appId);
  if (it != apps_.end()) it->second.ackAt = now;
}

std::string Guard::reportPath(const std::string& appId) const {
  auto it = apps_.find(appId);
  return it == apps_.end() ? std::string() : it->second.reportFile;
}

bool Guard::hasReport(const std::string& appId) const {
  auto it = apps_.find(appId);
  return it != apps_.end() && !it->second.issues.empty();
}

}  // namespace oneall
