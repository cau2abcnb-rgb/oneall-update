// Bước 2–4: chim tổng quản nối với bộ quét lỗi (ERROR_REPORT.txt), màn hình chat AI qua proxy,
// và lối vào bằng nút: lên đầu trang để chọn chim → A nói chuyện, X xem báo cáo lỗi.
#include "ui.hpp"
#include "theme.hpp"
#include "guard.hpp"
#include <algorithm>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>

namespace oneall {
namespace fs = std::filesystem;

namespace {
const Uint32 kGuardEveryMs = 15000;   // quét log mỗi 15 giây
const Uint32 kAiTimeoutMs = 120000;   // quá 2 phút không có trả lời thì hủy
const size_t kMaxChat = 60;           // số dòng hội thoại giữ trong RAM
const size_t kHistoryTurns = 12;      // số lượt gửi kèm mỗi câu hỏi

std::string jsonEsc(const std::string& s) {
  std::string o;
  o.reserve(s.size() + 8);
  for (unsigned char c : s) {
    switch (c) {
      case '"': o += "\\\""; break;
      case '\\': o += "\\\\"; break;
      case '\n': o += "\\n"; break;
      case '\r': o += "\\r"; break;
      case '\t': o += "\\t"; break;
      default:
        if (c < 0x20) {
          char b[8];
          std::snprintf(b, sizeof(b), "\\u%04x", c);
          o += b;
        } else {
          o.push_back(static_cast<char>(c));
        }
    }
  }
  return o;
}

std::string todayKey() {
  std::time_t t = std::time(nullptr);
  std::tm tmv{};
  localtime_r(&t, &tmv);
  char b[32];
  std::snprintf(b, sizeof(b), "%04d-%02d-%02d", tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday);
  return b;
}

std::string readAll(const std::string& p) {
  std::ifstream f(p, std::ios::binary);
  if (!f) return {};
  return std::string((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

size_t utf8Len(unsigned char c) {
  if (c < 0x80) return 1;
  if ((c >> 5) == 6) return 2;
  if ((c >> 4) == 14) return 3;
  if ((c >> 3) == 30) return 4;
  return 1;
}
}  // namespace

// ---------- cấu hình ai.conf (đọc theo dòng KEY=VALUE, bỏ qua dòng bắt đầu bằng #) ----------
std::string UI::aiConf(const std::string& key) const {
  std::ifstream f(appHome() + "/ai.conf");
  std::string line;
  while (std::getline(f, line)) {
    line = trim(line);
    if (line.empty() || line[0] == '#') continue;
    auto eq = line.find('=');
    if (eq == std::string::npos) continue;
    if (trim(line.substr(0, eq)) == key) return trim(line.substr(eq + 1));
  }
  return {};
}

int UI::aiMaxTurns() const {
  const std::string v = aiConf("MAX_TURNS_PER_DAY");
  const int n = v.empty() ? 30 : std::atoi(v.c_str());
  return std::clamp(n, 1, 500);
}

void UI::aiUsage(std::string& day, int& used) const {
  day = todayKey();
  used = 0;
  std::ifstream f(appHome() + "/.ai/usage.txt");
  std::string d;
  int n = 0;
  if (f >> d >> n && d == day) used = n;
}

void UI::bumpAiUsage(const std::string& day, int used) {
  std::error_code ec;
  fs::create_directories(appHome() + "/.ai", ec);
  std::ofstream f(appHome() + "/.ai/usage.txt", std::ios::trunc);
  if (f) f << day << " " << (used + 1) << "\n";
}

std::string UI::aiSystemPrompt() const {
  const long long t = static_cast<long long>(std::time(nullptr));
  return "Bạn là chim tổng quản của One All, launcher chạy trên máy chơi game cầm tay TrimUI Brick. "
         "Bạn giúp người dùng hiểu và sửa lỗi của các app và game, và trò chuyện chuyện công việc. "
         "Trả lời ngắn gọn, thân thiện, bằng tiếng Việt, có chút tính cách vui tươi của một chú chim. "
         "Chỉ nói về lỗi có trong danh sách dưới đây, không bịa thêm lỗi. "
         "Tình trạng lỗi hiện tại:\n" + guard_.summaryText(t);
}

// ---------- bước 2–3: quét lỗi định kỳ, cập nhật chim và thẻ app ----------
void UI::guardTick() {
  const Uint32 now = SDL_GetTicks();
  if (guardAt_ != 0 && now - guardAt_ < kGuardEveryMs) return;
  guardAt_ = now ? now : 1;
  const long long t = static_cast<long long>(std::time(nullptr));
  guard_.scan(cachedApps_, appHome(), t);
  bird_.setErrorCount(guard_.activeApps(t));
  bird_.setErrorNote(guard_.headline(t));
}

std::string UI::errTagText(const AppEntry& a) const {
  const long long t = static_cast<long long>(std::time(nullptr));
  const int n = guard_.activeIssues(a.id, t);
  if (n <= 0) return {};
  return "⚠ " + std::to_string(n) + " lỗi · " + Guard::kReportName;
}

void UI::showErrorReportFor(const std::vector<AppEntry>& apps) {
  const long long t = static_cast<long long>(std::time(nullptr));
  std::string id;
  if (page_ == 1 && cursor_ >= 0 && cursor_ < static_cast<int>(apps.size()) && guard_.hasReport(apps[cursor_].id))
    id = apps[cursor_].id;
  if (id.empty())
    for (const auto& a : cachedApps_)
      if (guard_.activeIssues(a.id, t) > 0) { id = a.id; break; }
  if (id.empty() && guard_.hasReport("ONE_ALL")) id = "ONE_ALL";
  if (id.empty()) {
    setToast("Chưa có lỗi nào được ghi nhận");
    return;
  }
  std::string name = "One All";
  for (const auto& a : cachedApps_)
    if (a.id == id) name = a.name;
  guard_.acknowledge(id, t);  // đã mở báo cáo: không còn tính là đang chờ
  showFile("Báo cáo lỗi · " + name, guard_.reportPath(id), 300, false);
}

// ---------- bước 4: lối vào chim ----------
void UI::birdFocusAction(int action, const std::vector<AppEntry>& apps) {
  birdFocus_ = false;
  if (action == 5) { openChat(); return; }
  if (action == 7) { showErrorReportFor(apps); return; }
  // B hoặc phím hướng: chỉ thoát khỏi chế độ chọn chim
}

// ---------- bước 4: màn hình chat ----------
void UI::openChat() {
  chatOn_ = true;
  chatScroll_ = 0;
  if (chat_.empty())
    chat_.push_back({"sys", "Xin chào! Mình là chim tổng quản của One All. A để nhắn tin, X để xóa hội thoại, B để thoát."});
}

void UI::closeChat() {
  chatOn_ = false;
  birdFocus_ = false;
}

void UI::trimChat() {
  while (chat_.size() > kMaxChat) chat_.erase(chat_.begin());
}

void UI::chatAction(int action) {
  if (action == 6) { closeChat(); return; }
  if (action == 1) { chatScroll_++; return; }
  if (action == 2) { chatScroll_ = std::max(0, chatScroll_ - 1); return; }
  if (action == 5) {
    if (aiPid_ > 0) { setToast("Chim đang trả lời, đợi chút nhé"); return; }
    osk_.begin("");
    oskPurpose_ = 3;
    oskOn_ = true;
    return;
  }
  if (action == 7) {
    chat_.clear();
    chatScroll_ = 0;
    setToast("Đã xóa hội thoại");
  }
}

void UI::chatSend(const std::string& raw) {
  const std::string t = trim(raw);
  if (t.empty()) return;
  if (aiPid_ > 0) { setToast("Chim đang trả lời, đợi chút nhé"); return; }
  if (aiConf("PROXY_URL").empty()) {
    chat_.push_back({"sys", "Chưa cấu hình PROXY_URL trong ai.conf (xem CHIM_TONG_QUAN.md)."});
    trimChat();
    return;
  }
  std::string day;
  int used = 0;
  aiUsage(day, used);
  const int maxT = aiMaxTurns();
  if (used >= maxT) {
    chat_.push_back({"sys", "Hết lượt chat hôm nay (" + std::to_string(maxT) +
                                " lượt). Tăng MAX_TURNS_PER_DAY trong ai.conf hoặc chờ ngày mai."});
    trimChat();
    return;
  }

  chat_.push_back({"me", t});
  trimChat();
  chatScroll_ = 0;

  // Lịch sử gửi kèm: chỉ lượt của người dùng và chim, bắt đầu bằng người dùng
  std::vector<ChatLine> hist;
  for (const auto& c : chat_)
    if (c.role == "me" || c.role == "bot") hist.push_back(c);
  if (hist.size() > kHistoryTurns) hist.erase(hist.begin(), hist.end() - kHistoryTurns);
  while (!hist.empty() && hist.front().role != "me") hist.erase(hist.begin());

  std::string body = "{\"system\":\"" + jsonEsc(aiSystemPrompt()) + "\",\"max_tokens\":700,\"messages\":[";
  for (size_t i = 0; i < hist.size(); ++i) {
    if (i) body += ",";
    body += std::string("{\"role\":\"") + (hist[i].role == "me" ? "user" : "assistant") + "\",\"content\":\"" +
            jsonEsc(hist[i].text) + "\"}";
  }
  body += "]}";

  const std::string dir = appHome() + "/.ai";
  std::error_code ec;
  fs::create_directories(dir, ec);
  {
    std::ofstream f(dir + "/req.json", std::ios::binary | std::ios::trunc);
    if (!f) { chat_.push_back({"sys", "Không ghi được yêu cầu vào .ai/req.json"}); trimChat(); return; }
    f << body;
  }
  std::remove((dir + "/resp.txt").c_str());

  const std::string script = appHome() + "/scripts/ai_chat.sh";
  if (access(script.c_str(), R_OK) != 0) {
    chat_.push_back({"sys", "Thiếu scripts/ai_chat.sh trong thư mục One All"});
    trimChat();
    return;
  }
  pid_t pid = fork();
  if (pid == 0) {
    int nul = ::open("/dev/null", O_RDWR);
    if (nul >= 0) { dup2(nul, 0); dup2(nul, 1); dup2(nul, 2); }
    setenv("ONEALL_HOME", appHome().c_str(), 1);
    execl("/bin/sh", "sh", script.c_str(), (char*)nullptr);
    _exit(127);
  }
  if (pid < 0) {
    chat_.push_back({"sys", "Không chạy được tiến trình gọi AI"});
    trimChat();
    return;
  }
  aiPid_ = pid;
  aiStart_ = SDL_GetTicks();
  bumpAiUsage(day, used);
}

void UI::pollAi() {
  if (aiPid_ <= 0) return;
  int st = 0;
  pid_t r = waitpid(aiPid_, &st, WNOHANG);
  if (r == 0) {
    if (SDL_GetTicks() - aiStart_ > kAiTimeoutMs) {
      kill(aiPid_, SIGKILL);
      waitpid(aiPid_, &st, 0);
      aiPid_ = -1;
      chat_.push_back({"sys", "Quá lâu không có trả lời, thử lại sau nhé."});
      trimChat();
    }
    return;
  }
  aiPid_ = -1;  // đã xong (hoặc lỗi tiến trình)
  const std::string reply = trim(readAll(appHome() + "/.ai/resp.txt"));
  if (reply.empty()) chat_.push_back({"sys", "Không có phản hồi từ proxy."});
  else if (reply.rfind("LOI:", 0) == 0) chat_.push_back({"sys", reply});
  else chat_.push_back({"bot", reply});
  trimChat();
  chatScroll_ = 0;
}

std::vector<std::string> UI::wrapText(const std::string& s, int maxW, int size) {
  std::vector<std::string> out;
  size_t pos = 0;
  for (;;) {
    const size_t nl = s.find('\n', pos);
    const std::string para = s.substr(pos, nl == std::string::npos ? std::string::npos : nl - pos);
    std::string line;
    size_t i = 0;
    while (i <= para.size()) {
      const size_t sp = para.find(' ', i);
      const std::string w = para.substr(i, sp == std::string::npos ? std::string::npos : sp - i);
      i = sp == std::string::npos ? para.size() + 1 : sp + 1;
      const std::string cand = line.empty() ? w : line + " " + w;
      if (textWidth(cand, size) <= maxW) { line = cand; continue; }
      if (!line.empty()) { out.push_back(line); line.clear(); }
      std::string piece;  // từ quá dài: tách theo ký tự UTF-8
      for (size_t k = 0; k < w.size();) {
        const size_t len = std::min(utf8Len(static_cast<unsigned char>(w[k])), w.size() - k);
        const std::string ch = w.substr(k, len);
        k += len;
        if (!piece.empty() && textWidth(piece + ch, size) > maxW) { out.push_back(piece); piece.clear(); }
        piece += ch;
      }
      line = piece;
    }
    out.push_back(line);
    if (nl == std::string::npos) break;
    pos = nl + 1;
  }
  return out;
}

void UI::renderChat() {
  if (!chatOn_ || !renderer_) return;
  panel({0, 0, 1024, 768}, 0, SDL_Color{0, 0, 0, 200});
  SDL_Rect box{40, 86, 944, 640};
  panel(box, 20, TH.modal);
  text("CHIM TỔNG QUÁN  ·  hỏi & việc", box.x + 28, box.y + 18, TH.accent, 22);
  text(aiConf("PROXY_URL").empty() ? "Chưa có PROXY_URL" : "Kết nối: proxy AI", box.x + 600, box.y + 22, TH.text2, 15);

  struct Row { std::string text; SDL_Color col; };
  std::vector<Row> rows;
  const int maxW = box.w - 56;
  for (const auto& c : chat_) {
    const SDL_Color col = c.role == "me" ? TH.text : (c.role == "bot" ? TH.accent : TH.warn);
    const std::string prefix = c.role == "me" ? "Bạn: " : (c.role == "bot" ? "Chim: " : "");
    for (const auto& l : wrapText(prefix + c.text, maxW, 18)) rows.push_back({l, col});
    rows.push_back({"", col});
  }
  if (aiPid_ > 0) {
    const std::string dots((SDL_GetTicks() / 400) % 4, '.');
    rows.push_back({"Chim đang suy nghĩ" + dots, TH.muted});
  }

  const int lineH = 24;
  const int top = box.y + 62;
  const int bottom = box.y + box.h - 56;
  const int maxRows = std::max(1, (bottom - top) / lineH);
  const int total = static_cast<int>(rows.size());
  chatScroll_ = std::clamp(chatScroll_, 0, std::max(0, total - maxRows));
  int start = total - maxRows - chatScroll_;
  if (start < 0) start = 0;
  for (int i = 0; i < maxRows && start + i < total; ++i) {
    const Row& r = rows[start + i];
    if (!r.text.empty()) text(r.text, box.x + 28, top + i * lineH, r.col, 18);
  }
  text("A nhắn tin  ·  Lên/Xuống cuộn  ·  X xóa hội thoại  ·  B thoát", box.x + 28, box.y + box.h - 34, TH.text2, 15);
}

}  // namespace oneall
