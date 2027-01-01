// Icon nguồn (icons/), ảnh nền và hộp chọn ảnh nền (v1.3.0).
// Các hàm thành viên của UI, tách riêng khỏi ui.cpp cho dễ đọc.
#include <sys/stat.h>
#include <fstream>
#include "ui.hpp"
#include "theme.hpp"
#include "imagefile.hpp"
#include <dirent.h>
#include <unistd.h>
#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace oneall {
namespace {
const int kBgW = 1024, kBgH = 768;  // khung hiển thị One All (kích thước logic)

std::string lowerS(std::string s) {
  for (auto& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  return s;
}
// Thẻ SD: /mnt/SDCARD (có thể đổi bằng ONEALL_SD khi thử trên máy tính)
std::string sdRootDir() {
  const char* p = std::getenv("ONEALL_SD");
  return p && *p ? p : "/mnt/SDCARD";
}
bool isImageFile(const std::string& n) {
  std::string l = lowerS(n);
  auto ends = [&](const char* e) {
    size_t k = std::strlen(e);
    return l.size() > k && l.compare(l.size() - k, k, e) == 0;
  };
  return ends(".jpg") || ends(".jpeg") || ends(".png");
}
// Cắt chuỗi theo số KÝ TỰ UTF-8 (không cắt giữa ký tự tiếng Việt).
std::string shortLabel(const std::string& s, size_t n) {
  size_t chars = 0;
  for (unsigned char ch : s) if ((ch & 0xC0) != 0x80) ++chars;
  if (chars <= n) return s;
  size_t keep = n > 3 ? n - 3 : n, seen = 0, i = 0;
  for (; i < s.size(); ++i) {
    if ((static_cast<unsigned char>(s[i]) & 0xC0) != 0x80) {
      if (seen == keep) break;
      ++seen;
    }
  }
  return s.substr(0, i) + "...";
}
std::string baseName(const std::string& p) {
  size_t k = p.find_last_of('/');
  return k == std::string::npos ? p : p.substr(k + 1);
}
// Khóa nhóm dùng cho icon nhóm: Game, Công cụ, Fix; còn lại (Khác hoặc chưa phân nhóm) là other.
std::string groupIconKey(const std::string& g) {
  if (g == "Game") return "game";
  if (g == "Công cụ") return "tool";
  if (g == "Fix") return "fix";
  return "other";
}
}  // namespace

// Thứ tự nguồn icon của một app (v1.3.0), ứng viên đầu tiên nạp được sẽ được dùng:
//  1) icons/<tên thư mục app>.png  (icon riêng bạn thả vào; ưu tiên cao nhất)
//  2) icon của chính app (iconsel khi đang chọn, rồi icon / icon.png trong thư mục app)
//  3) khi bật "icon nhóm": icons/nhom-<nhóm>.png (bạn thả vào), rồi icons/default/<nhóm>.png (mẫu có sẵn)
std::vector<std::string> UI::iconCandidates(const AppEntry& a, bool selected) const {
  std::vector<std::string> v;
  const std::string userDir = appHome() + "/icons/";
  v.push_back(userDir + a.id + ".png");
  if (selected && !a.iconSelPath.empty()) {
    const std::string& f = a.iconSelPath;
    v.push_back(f[0] == '/' ? f : a.path + "/" + f);
  }
  {
    const std::string& f = a.iconPath;
    v.push_back(f.empty() ? a.path + "/icon.png" : (f[0] == '/' ? f : a.path + "/" + f));
  }
  if (iconFallback_) {
    const std::string key = groupIconKey(a.group);
    v.push_back(userDir + "nhom-" + key + ".png");
    v.push_back(appHome() + "/icons/default/" + key + ".png");
  }
  return v;
}

// Nền trong suốt của khung chính: khi có ảnh nền thì khung trong suốt theo "Độ che nền ảnh".
SDL_Color UI::winColor() const {
  SDL_Color c = TH.win;
  if (bgTex_) c.a = static_cast<Uint8>(kBgWinAlpha[std::clamp(bgDim_, 0, 3)]);
  return c;
}

// Gọi khi cửa sổ mở: nạp ảnh nền đã đặt (lần đầu) rồi dựng texture. Ảnh giữ trong RAM khi đóng/mở lại.
void UI::ensureBackground() {
  if (!renderer_ || bgPath_.empty()) return;
  if (!bgHave_) {
    Image im;
    std::string err;
    if (loadBackgroundFile(bgPath_, kBgW, kBgH, im, err)) {
      bgImg_ = std::move(im);
      bgHave_ = true;
    } else {
      setToast("Không đọc được ảnh nền (" + err + "), dùng nền mặc định", 6000);
      std::fprintf(stderr, "Anh nen %s: %s\n", bgPath_.c_str(), err.c_str());
    }
  }
  if (bgHave_ && !bgTex_) bgTex_ = textureFromImage(bgImg_);
}

void UI::dropBackgroundTexture() {
  if (bgTex_) {
    SDL_DestroyTexture(bgTex_);
    bgTex_ = nullptr;
  }
}

bool UI::applyBackground(const std::string& path) {
  Image im;
  std::string err;
  if (!loadBackgroundFile(path, kBgW, kBgH, im, err)) {
    setToast("Không đặt được ảnh nền: " + err, 6000);
    return false;
  }
  bgImg_ = std::move(im);
  bgHave_ = true;
  bgPath_ = path;
  dropBackgroundTexture();
  bgTex_ = textureFromImage(bgImg_);
  saveSettings();
  setToast("Đã đặt ảnh nền: " + shortLabel(baseName(path), 40), 4000);
  return true;
}

void UI::clearBackground() {
  if (bgPath_.empty() && !bgHave_) {
    setToast("Chưa đặt ảnh nền");
    return;
  }
  dropBackgroundTexture();
  bgImg_ = Image{};
  bgHave_ = false;
  bgPath_.clear();
  saveSettings();
  setToast("Đã gỡ ảnh nền, dùng nền mặc định");
}

// Quét Pictures, Imgs, Screenshots (một cấp, JPG/PNG) trên thẻ SD.
void UI::listLockDir(const std::string& at) {
  const std::string dir = at.empty() ? sdRootDir() : at;
  lockDir_ = dir; bgList_.clear(); bgCursor_ = bgScroll_ = 0; bgPick_ = true;
  const std::string root = sdRootDir();
  std::vector<std::string> dirs, pics;
  if (DIR* dp = opendir(dir.c_str())) {
    while (dirent* e = readdir(dp)) {
      if (e->d_name[0] == '.') continue;
      const std::string p = dir + "/" + e->d_name; struct stat st{};
      if (stat(p.c_str(), &st)) continue;
      if (S_ISDIR(st.st_mode)) dirs.push_back(p + "/");
      else if (isImageFile(e->d_name)) pics.push_back(p);
    }
    closedir(dp);
  }
  std::sort(dirs.begin(), dirs.end()); std::sort(pics.begin(), pics.end());
  if (dir != root) bgList_.push_back(dir.substr(0, dir.find_last_of('/')) + "/../");   // lên một cấp
  bgList_.insert(bgList_.end(), dirs.begin(), dirs.end());
  bgList_.insert(bgList_.end(), pics.begin(), pics.end());
}

void UI::openBgPicker() {
  bgList_.clear();
  const char* dirs[] = {"Pictures", "Imgs", "Screenshots", "Wallpapers", "."};
  const std::string root = sdRootDir();
  for (const char* d : dirs) {
    const std::string dir = std::string(d) == "." ? root : root + "/" + d;
    DIR* dp = opendir(dir.c_str());
    if (!dp) continue;
    std::vector<std::string> names;
    while (dirent* e = readdir(dp)) {
      if (e->d_name[0] == '.') continue;
      if (isImageFile(e->d_name)) names.push_back(e->d_name);
    }
    closedir(dp);
    std::sort(names.begin(), names.end());
    for (const auto& n : names) {
      if (bgList_.size() >= 400) break;
      bgList_.push_back(dir + "/" + n);
    }
  }
  bgPick_ = true;
  bgCursor_ = 0;
  bgScroll_ = 0;
  for (size_t i = 0; i < bgList_.size(); ++i)
    if (bgList_[i] == bgPath_) { bgCursor_ = static_cast<int>(i) + 1; break; }
}

void UI::drawBgPicker() {
  if (!bgPick_ || !renderer_) return;
  SDL_SetRenderDrawBlendMode(renderer_, SDL_BLENDMODE_BLEND);
  panel({0, 0, 1024, 768}, 0, SDL_Color{0, 0, 0, 170});
  SDL_Rect box{170, 130, 684, 508};
  panel(box, 22, TH.modal);
  if (ringDialogs_ && ringStyle_ > 0) drawRing(box, 22, ringStyle_, 13, 0.8, true);
  text(lockPick_ ? "HÌNH NỀN MÀN HÌNH KHÓA" : "CHỌN ẢNH NỀN", box.x + 28, box.y + 22, TH.accent, 23);
  text("Mở thư mục trên thẻ SD rồi chọn ảnh JPG / PNG", box.x + 28, box.y + 56, TH.text2, 15);

  const int n = static_cast<int>(bgList_.size()) + 1;  // mục 0 = gỡ ảnh nền
  const int rows = 8, rh = 44;
  if (bgCursor_ < bgScroll_) bgScroll_ = bgCursor_;
  if (bgCursor_ >= bgScroll_ + rows) bgScroll_ = bgCursor_ - rows + 1;
  const std::string root = sdRootDir();
  for (int i = 0; i < rows && bgScroll_ + i < n; ++i) {
    const int idx = bgScroll_ + i;
    SDL_Rect r{box.x + 20, box.y + 84 + i * rh, box.w - 40, rh - 6};
    const bool cur = idx == bgCursor_;
    panel(r, 12, cur ? TH.sel : TH.card);
    std::string label;
    bool current = false;
    if (idx == 0) {
      label = lockPick_ ? "Mặc định (ảnh đi kèm)" : "Không dùng ảnh nền (nền mặc định)";
      current = bgPath_.empty();
    } else {
      const std::string& p = bgList_[idx - 1];
      label = p.size() > root.size() + 1 ? p.substr(root.size() + 1) : p;
      if (lockPick_) {
        if (p.size() > 3 && p.compare(p.size() - 4, 4, "/../") == 0) label = "↑  Lên thư mục trên";
        else if (p.back() == '/') { const std::string d = p.substr(0, p.size() - 1); label = "[Thư mục]  " + d.substr(d.find_last_of('/') + 1); }
        else label = p.substr(p.find_last_of('/') + 1);
      }
      current = p == bgPath_;
    }
    if (lockPick_) {   // đánh dấu ảnh khóa đang dùng
      std::string used; std::ifstream f(appHome() + "/lockbg.conf"); std::getline(f, used);
      current = idx == 0 ? used.empty() : bgList_[idx - 1] == used;
    }
    text(shortLabel(label, 56), r.x + 16, r.y + 9, cur ? TH.textHi : TH.text, 17);
    if (current) text("● đang dùng", r.x + r.w - 150, r.y + 11, TH.good, 15);
  }
  if (bgList_.empty())
    text("Chưa có ảnh nào. Chép ảnh JPG/PNG vào Pictures trên thẻ SD rồi mở lại.", box.x + 28, box.y + 130, TH.warn, 16);
  text("A  Đặt ảnh     B  Hủy     Lên/Xuống  Chọn", box.x + 28, box.y + box.h - 38, TH.muted, 15);
}

void UI::bgPickerAction(int action) {
  if (lockPick_ && action == 5) {   // A: đặt ảnh cho màn hình chờ/khóa
    const std::string conf = appHome() + "/lockbg.conf";
    if (bgCursor_ == 0) { std::remove(conf.c_str()); std::remove((appHome() + "/clock.cfg").c_str()); }
    else {
      Image im; std::string err; const std::string p = bgList_[bgCursor_ - 1];
      if (p.back() == '/') {   // thư mục
        std::string d = p.substr(0, p.size() - 1);
        if (d.size() > 3 && d.compare(d.size() - 3, 3, "/..") == 0) d.erase(d.size() - 3);
        listLockDir(d); return;
      }
      if (!loadBackgroundFile(p, kBgW, kBgH, im, err)) { setToast("Không đọc được ảnh: " + err, 5000); return; }
      int bg = 3, style = 0; { std::ifstream f(appHome() + "/clock.cfg"); f >> bg >> style; }
      std::ofstream(conf) << p << '\n';
      std::ofstream(appHome() + "/clock.cfg") << 3 << ' ' << style;
    }
    bgPick_ = false; setToast("Đã đổi hình nền màn hình khóa"); return;
  }
  const int n = static_cast<int>(bgList_.size()) + 1;
  if (action == 1) bgCursor_ = (bgCursor_ + n - 1) % n;
  else if (action == 2) bgCursor_ = (bgCursor_ + 1) % n;
  else if (action == 6) bgPick_ = false;
  else if (action == 5) {
    bgPick_ = false;
    if (bgCursor_ == 0) clearBackground();
    else applyBackground(bgList_[bgCursor_ - 1]);
  }
}
}  // namespace oneall
