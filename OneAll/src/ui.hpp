#pragma once
#include "common.hpp"
#include "app_manager.hpp"
#include "system_monitor.hpp"
#include <SDL.h>
#include "fontrender.hpp"
#include <unordered_map>
#include <set>
#include <map>
#include "osk.hpp"
#include "pngdec.hpp"
#include "i18n.hpp"
#include "birdflight.hpp"
#include "../dongho/marquee.hpp"
namespace oneall {
class UI {
 public:
  UI(); ~UI();
  bool open(); void close(); bool isOpen() const { return window_!=nullptr; }
  bool exitDue() const { return exitAt_ && SDL_GetTicks()>=exitAt_; }
  bool draw(AppManager& apps, SystemMonitor& monitor);
  pid_t takeLaunchPid() { pid_t p=launchPid_; launchPid_=-1; return p; }
  int takePowerAction() { int p=powerAction_; powerAction_=0; return p; } // 1 tắt máy, 2 khởi động lại
  void showToast(const std::string& s, Uint32 ms=3000) { setToast(s,ms); }
  void birdAlert(const std::string& title, const std::string& text, bool fromApp=false);   // v1.8.1: chim bay quanh ổ và nói lỗi
  void guardRescanSoon() { nextGuard_=1; }   // Tổng quản: quét lại ngay (gọi sau khi một app thoát)
 private:
  void text(const std::string& s,int x,int y,SDL_Color c,int size=20);
  // Chu dung co px (khong bi gom ve 3 co 16/21/30): dung cho muc "Co hien thi ung dung" de to ra to, be ra be
  void textPx(const std::string& s,int x,int y,SDL_Color c,int px);
  int textWidthPx(const std::string& s,int px);
  std::string fitPx(const std::string& s,int maxW,int px);   // cat bot + "..." cho vua be rong maxW
  int gridCols() const; int listRowH() const; std::string zoomLabel() const;
  int userPx(int px)const; std::string fontPath_; std::vector<std::pair<std::string,std::string>> fontList()const; void applyFont();
  double setScale() const; int settingsVisible() const;   // co chu/khoang cach trang Cai dat theo zoom_
  void panel(SDL_Rect r, int radius, SDL_Color color);
  void renderPage(AppManager& manager, const std::vector<AppEntry>& apps, const SystemSnapshot& s);
  void input(AppManager& manager, const std::vector<AppEntry>& apps);
  void handleAction(int action, AppManager& manager, const std::vector<AppEntry>& apps);
  void loadJoyMap(); void openPads(); void closePads(); void clearTextCache();
  void setToast(const std::string& s, Uint32 ms=3000);
  SDL_Window* window_{nullptr}; SDL_Renderer* renderer_{nullptr}; FontFace font_, smallFont_, largeFont_;
  int page_{0}, cursor_{0}, scroll_{0}, zoom_{0}; bool grid_{true};
  bool confirm_{false}, detail_{false}, repairPrompt_{false}; int confirmKind_{0};
  std::vector<std::string> report_; int reportScroll_{0};
  std::vector<AppEntry> cachedApps_; SystemSnapshot cachedSnapshot_; Uint32 lastScan_{0}, lastSnapshot_{0}; bool hasSnapshot_{false}; bool confirmYes_{false};
  struct TextTex{SDL_Texture* tex{nullptr}; int w{0}, h{0};};
  std::unordered_map<std::string,TextTex> textCache_;
  // Icon từng app (đọc icon/iconsel trong config.json, giải PNG, cache texture theo cỡ)
  struct IconTex{SDL_Texture* tex{nullptr}; int w{0}, h{0}; Uint32 tried{0};};
  std::unordered_map<std::string,IconTex> iconCache_; int iconLoads_{0};
  IconTex* iconFor(const AppEntry& a, bool selected, int box);
  IconTex* iconTexFor(const std::string& full, int box);                  // nạp + dựng kiểu + cache một file icon
  std::vector<std::string> iconCandidates(const AppEntry& a, bool selected) const; // thứ tự nguồn icon (v1.3.0)
  SDL_Texture* textureFromImage(const Image& img);
  void drawIcon(const AppEntry& a, int x, int y, int size, bool selected);
  void clearIconCache();
  // v1.3.0: kiểu icon (Gốc/iOS/3D/Kính/Tròn), icon nhóm cho app không có icon, ảnh nền từ Pictures trên thẻ SD
  int iconStyle_{0}; bool iconFallback_{true}; int bgDim_{2};
  std::string bgPath_; Image bgImg_; bool bgHave_{false}; SDL_Texture* bgTex_{nullptr};
  bool castAlive() const;
  std::string lockDir_; void listLockDir(const std::string& dir);
  bool lockPick_{false}; clk::Marquee mq_; int ttsGet(const char* key,int def) const; void ttsSet(const char* key,int v);
  bool bgPick_{false}; std::vector<std::string> bgList_; int bgCursor_{0}, bgScroll_{0};
  void ensureBackground(); void dropBackgroundTexture(); bool applyBackground(const std::string& path); void clearBackground();
  void openBgPicker(); void drawBgPicker(); void bgPickerAction(int action);
  SDL_Color winColor() const;
  void drawWifiBar(int x,int yBottom,const SystemSnapshot& s);
  void drawBattery(int xRight,int yCenter,const SystemSnapshot& s); // v1.2.9: icon pin + % ở đầu màn hình, cạnh thanh Wi-Fi
  void drawBadge(int cx,int cy,int r);                               // v1.2.9: chấm đỏ "có bản cập nhật mới"
  // Thông báo cập nhật (v1.2.9): scripts/ota.sh notify ghi .ota/available (One All) và .ota/apps_available (app khác)
  std::string otaAvail_; std::map<std::string,std::string> appUpd_; std::string notifiedVer_;
  pid_t notifyPid_{-1}; Uint32 nextNotify_{0}; bool notifyManual_{false}, appUpdToastDone_{false};
  void pollUpdates(); void startNotifyJob(bool manual); void pollNotify();
  std::vector<int> jsFds_; bool useJs_{false}; int hatX_{0}, hatY_{0}, stickX_{0}, stickY_{0}; Uint32 lastJsOpen_{0};
  void openJs(); void startSwapJob(const std::string& what, const std::string& arg); void pollSwapJob();
  pid_t swapPid_{-1}; int pendingSwapMb_{512};
  pid_t wifiPid_{-1}; bool wifiTurningOff_{false}; Uint32 wifiStart_{0};
  void startWifiJob(const std::string& what); void pollWifiJob();
  std::vector<SDL_Joystick*> joys_; std::vector<SDL_GameController*> pads_;
  int joyA_{1}, joyB_{0}, joyX_{3}, joyY_{2}, joyL1_{4}, joyR1_{5}, joySelect_{6}, joyStart_{7}, joyZoomOut_{-1};
  int heldDir_{0}, axisX_{0}, axisY_{0}; Uint32 nextRepeat_{0};
  bool selMode_{false}; std::set<std::string> sel_; pid_t otaPid_{-1}; Uint32 lastOtaPoll_{0};
  void startOtaJob(); void pollOta(); Uint32 exitAt_{0};
  // Hộp trạng thái OTA: giữ trên màn hình đến khi chạy xong và người dùng bấm A/B; có thanh % khi tải.
  bool otaModal_{false}, otaDone_{false}; int otaPct_{-1}, otaExit_{0}; std::string otaStage_, otaText_, otaFinal_; Uint32 otaLastPoll_{0}, otaStart_{0};
  void pollOtaProgress(); void drawOtaModal();
  void drawTabGlow(SDL_Rect r,bool active,int idx);
  // Vòng sáng chạy quanh khung (v1.2.8). Kiểu: 0 tắt, 1 ánh sáng chạy, 2 lửa, 3 băng, 4 nước, 5 cầu vồng, 6 tia điện,
  // 7 neon thở, 8 sao chổi, 9 đèn LED chạy, 10 cực quang, 11 viền sáng tĩnh.
  int ringStyle_{1}, ringColor_{0}, ringSpeed_{2}, ringBright_{2}, ringThick_{1}, ringHalo_{1}, ringDir_{0};
  bool ringFrame_{true}, ringTabs_{true}, ringDialogs_{true};
  SDL_Texture* glowTex_{nullptr};
  void drawRing(SDL_Rect r,int rad,int style,int seed,double scale,bool active); // rad = bán kính bo gốc của panel (trước khi nhân Bo góc)
  // Menu app (X), bàn phím ảo, công cụ, xem log
  bool menu_{false}; int menuCursor_{0}; Osk osk_; bool oskOn_{false}; int oskPurpose_{0}; std::string renameId_, followId_;
  std::string search_; int groupFilter_{0}; std::vector<AppEntry> viewApps_;
  int detailKind_{0}; std::string viewerTitle_;
  pid_t toolPid_{-1}; std::string toolTitle_, pendingTool_, pendingToolTitle_, pendingToolHelp_;
  bool autostartOn_{false}, startsDirOk_{false};
  std::vector<AppEntry> relaxItems_; Uint32 relaxScan_{0}; bool relaxScanned_{false}; void scanRelax();
  // Widget Nghe nhạc trên Dashboard: đọc Relax/Music/data/now.txt (app Nghe nhạc ghi), ghi control.txt (app đọc)
  std::string nowTitle_, nowArtist_, nowState_; bool nowAvail_{false}; Uint32 nowRead_{0}; int nowPos_{0}, nowDur_{0};
  void readNowPlaying(); void sendMusicCmd(const std::string& cmd); void drawMusicStrip(SDL_Rect box); void drawMusicCard(SDL_Rect box); bool openMusic(AppManager& manager);
  bool musicAlive(); bool startMusicService(bool autoplay); void playFromDash(AppManager& manager);   // v1.8.0: phát nhạc nền từ Dashboard
  // Trạng thái thẻ Nghe nhạc lớn (v1.7.2, gộp từ 1.6.6): đĩa quay, ảnh bìa (data/cover.img), thanh tiến trình mượt, nháy nút
  double nowSpin_{0}; Uint32 nowSpinT_{0}, nowTickAt_{0}, ctlFlashAt_{0}; int nowPosPrev_{-1}, ctlKind_{0}; std::string nowPrevState_;
  std::string fitTitleSrc_, fitTitle_, fitArtistSrc_, fitArtist_;
  std::string nowCover_, coverLoaded_; SDL_Texture* coverTex_{nullptr};   // ảnh bìa bài đang phát (data/cover.img do app Music ghi)
  // Khung widget Dashboard (bước 1: chỉ hiển thị, bố cục đọc từ dashboard.layout)
  void drawDashWidgets(const std::vector<AppEntry>& apps); void drawAppWidget(const AppEntry& a, SDL_Rect box);
  // Chế độ ô tự động (dòng 'auto' trong dashboard.layout, gộp từ 1.6.6): thẻ nhạc lớn + thẻ hệ thống + một thẻ cho mọi app, cuộn được.
  bool dashAuto(); bool dashHasMusic();
  struct DashTile{AppEntry app; bool relax{false}; bool guard{false};};
  struct LiveW{std::string title,sub,value; int p{0},d{0}; Uint32 at{0}; bool ok{false};};
  std::vector<DashTile> dashTiles_; int dashCur_{-1}; std::map<std::string,LiveW> dashLive_; std::unordered_map<std::string,std::string> dashFit_;
  void rebuildDashTiles(); void drawDashTiles(); void dashFollow(); int dashLimit() const;
  int dyOff_{0}, dashScroll_{0}; double dashShown_{0};   // dyOff_ = độ lệch dọc áp cho text()/panel()/icon khi vẽ Dashboard cuộn
  void rebuildView(); std::vector<std::string> menuItems(const std::vector<AppEntry>& apps) const;
  void menuAction(int idx, AppManager& manager, const std::vector<AppEntry>& apps);
  void startTool(const std::string& cmd, const std::string& title); void pollTool();
  void showFile(const std::string& title, const std::string& path, int tail, bool atEnd);
  void toolAction(int row); std::vector<std::pair<std::string,std::string>> toolRows() const;
  void renderTools(); void renderOverlays(); void refreshAutostart();
  // Cài đặt chung (giao diện + hệ thống), lưu ở settings.conf
  int setFocus_{0}, setCat_{0}, modeIdx_{0}, accentIdx_{1}, radiusIdx_{1}; bool showHints_{true};
  struct SRow{std::string title,help,value; int id; int kind;}; // kind 0 tuỳ chọn(◀▶), 1 hành động, 2 thông tin
  std::vector<SRow> settingsRows() const;
  bool settingsAction(int action, AppManager& manager); void settingsApply(int id,int delta,AppManager& manager);
  void renderSettings(const SystemSnapshot& s); void loadSettings(); void saveSettings(); void applyThemeNow();
  int textWidth(const std::string& s,int size);
  // ---- Tổng quản + chim AThu (v1.8.0): quét lỗi nền, thẻ Tổng quản trên Dashboard, chim ở header, cửa sổ chat AI ----
  enum Mood{kHappy=0,kBlink=1,kSad=2,kBored=3,kThink=4,kTalk=5};   // kTalk (v1.8.1): lo lắng + há mỏ, nhép miệng khi báo lỗi
  int birdSkin_{0};   // con vật đang chọn (0 chim, 1 phượng, 2 rồng): chọn bộ ảnh assets/bird/<bird|phuong|rong>_<biểu cảm>.png
  SDL_Texture* birdTex_[6]{nullptr,nullptr,nullptr,nullptr,nullptr,nullptr}; int birdW_[6]{0,0,0,0,0,0}, birdH_[6]{0,0,0,0,0,0}; Uint32 birdTried_[6]{0,0,0,0,0,0};
  Uint32 lastInputAt_{0}; bool birdFocus_{false}; SDL_Rect birdRect_{528,35,68,54};
  int guardE_{0}, guardW_{0}; std::string guardFile_; Uint32 guardRead_{0}; bool guardHave_{false}; int guardPrevE_{-1};
  pid_t guardPid_{-1}, askPid_{-1}; Uint32 nextGuard_{0}; std::string guardRep_;
  struct ChatMsg{bool user{false}; std::string text;};
  std::vector<ChatMsg> chat_; bool chatOn_{false}, chatLoaded_{false}; int chatFocus_{0}, chatScroll_{0}; pid_t chatPid_{-1}; Uint32 chatStart_{0};
  SDL_Texture* birdTexFor(int mood); void dropBird();
  int birdMood(); std::string birdSays(int mood);
  void drawBird(SDL_Rect box,int mood,double angle=0.0);   // vẽ chim vào khung (giữ tỉ lệ, căn giữa), nghiêng angle độ
  void drawBirdHeader(); void drawGuardTile(SDL_Rect r,bool cur);
  void pollGuard(); void startGuardJob(); void readGuardSummary(); void openGuardReport(); void guardAck();
  void startAskJob(); void pollAsk();
  bool birdAtTop() const;                              // đang ở hàng trên cùng của tab hiện tại (Lên -> chọn chim)
  void openChat(); void closeChat(); void chatAction(int action); void drawChat(); void sendChat(const std::string& q);
  void startChatJob(const std::string& q); void pollChat(); void loadChatHistory(); void chatReset();
  std::vector<std::string> wrapText(const std::string& s,int size,int maxW);
  // ---- Chim báo lỗi (v1.8.1): app lỗi/crash -> chim rời ổ, bay số 8 quanh ổ, rồi đậu cạnh ổ và "nói" lỗi trong bong bóng thoại ----
  struct AlertMsg{std::string title,text; bool fromApp{false};};
  bool birdAlertOn_{true};                              // Cài đặt -> Giao diện -> Chim báo lỗi
  std::string birdName_;                                // tên chim do người dùng đặt trong chat (START); rỗng = "Chim AThu"; lưu settings.conf
  std::string birdTitle() const;
  bool alertOn_{false}, alertFromApp_{false}, alertAsk_{false}; std::vector<AlertMsg> alertQ_;
  Uint32 alertStart_{0}, alertSpeak_{0}, alertEnd_{0}, lastAppAlertAt_{0}; std::string alertTitle_, alertText_, alertKeySeen_;
  void startAlert(const AlertMsg& m); void alertDismiss(); bool alertAction(int action); void startAlertAsk();
  void drawBirdAlert(); void drawNest(); void checkGuardAlert();
  // ---- Chim săn sâu khi rảnh (v1.8.2): 5-10 giây bay một lần quanh menu bắt sâu (= lỗi nhỏ), vừa bay vừa nói chuyện, rồi về ổ ----
  void debugShot(const char* dir);
  bool perchApps_{false};   // v2.5.0: chim đậu ở tab Ứng dụng (chỉ app có bản mới) thay vì tab Cài đặt
  Uint32 huntStart_{0}, huntNext_{0}; uint32_t huntSeed_{1}; double huntBx_{0}, huntBy_{0}; std::string huntSay_;
  std::vector<std::string> preyLines_, preyFolders_;   // preyFolders_: thư mục game có lỗi (chấm đỏ)
  void readPrey();
  bool readSweepStat(long long& when,int& cards,int& bad);
  // Quest (v1.8.9): chim đậu lần lượt lên từng game 30-60 giây, rồi về tổ báo cáo.
  struct QuestStop{std::string name, folder; int x, y;};
  std::vector<QuestStop> quest_; std::vector<std::pair<std::string,SDL_Rect>> cards_;   // cards_: thẻ game đang hiện ở tab Ứng dụng
  Uint32 questBack_{0}, questReportEnd_{0}; int questDone_{0}, questTotal_{0}; std::string questWhen_, questFixTxt_; int questFixN_{0}; bool guardScanned_{false}; double questFx_{0}, questFy_{0}; std::vector<std::string> questBad_;   // questWhen_ (v1.9.4): giờ chim quét ở menu máy (HH:MM); rỗng = tuần tra trong app
  void startQuest(Uint32 now); void drawQuestReport(); bool gameHasErr(const AppEntry& a) const;
  void drawHunt();
  // v1.8.4: chim bay đến tab Cài đặt và đậu khi có/đang cập nhật OTA; về ổ khi xong. Trạng thái: 0 ổ, 1 đang bay tới, 2 đậu, 3 đang bay về.
  int perchState_{0}; Uint32 perchT0_{0};
  void updatePerch(Uint32 now,bool alertBusy); void drawPerchBird(Uint32 now); void drawWingMarks(SDL_Rect br);
  // v1.8.4: hành động đáng yêu khi chim đậu ở ổ và rảnh tay (nghiêng đầu / nhảy chào / ngáp)
  Uint32 trickT0_{0}, trickNext_{0}; uint32_t trickSeed_{7}; int trickKind_{0};
  void drawBubble(const std::string& msg,int cx,int by);
  // v1.8.4: màu khung bong bóng (0 = theo giao diện). Lưu settings.conf (bubble_color).
  int bubbleColor_{0};
  void bubbleColors(SDL_Color& border,SDL_Color& fill,SDL_Color themeBorder,SDL_Color themeFill) const;
  void bubbleFrame(int x,int y,int w,int h,SDL_Color themeBorder,SDL_Color themeFill);
  bool saver_{false}; int saverBg_{0}, saverStyle_{0}, saverBright_{-1}; Uint32 saverWokeAt_{0};
  void saverStart(); void saverStop(); void saverAction(int action); bool saverIdle(); void drawSaver(const SystemSnapshot& s);
  pid_t launchPid_{-1}; int powerAction_{0}; std::string toast_; Uint32 toastUntil_{0};
};
}
