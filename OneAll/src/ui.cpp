#define ONEALL_STB_IMPL 1
#include "ui.hpp"
#include "wifi.hpp"
#include "theme.hpp"
#include "iconstyle.hpp"
#include "imagefile.hpp"
#include <filesystem>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <cctype>
#include <cstring>
#include <dirent.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <linux/joystick.h>
#include <sys/wait.h>
namespace oneall {
namespace {
bool debugOn(){static int v=-1;if(v<0){const char*e=std::getenv("ONEALL_DEBUG");v=(e&&*e&&*e!='0')?1:0;}return v==1;}
std::string lower(std::string s){for(auto&c:s)c=(char)std::tolower((unsigned char)c);return s;}
// So sánh phiên bản dạng 1.2.9 (tối đa 4 phần). true nếu a > b.
bool verGt(const std::string&a,const std::string&b){
  auto part=[](const std::string&v,int i){size_t pos=0;for(int k=0;k<i;k++){pos=v.find('.',pos);if(pos==std::string::npos)return 0;++pos;}return std::atoi(v.c_str()+pos);};
  for(int i=0;i<4;i++){int x=part(a,i),y=part(b,i);if(x!=y)return x>y;}return false;}
std::string shortName(const std::string&s,size_t n=34){if(s.size()<=n)return s;size_t c=n-3;while(c>0&&(static_cast<unsigned char>(s[c])&0xC0)==0x80)--c;return s.substr(0,c)+"...";}
}
UI::UI(){loadSettings();}UI::~UI(){close();}
// Phông dùng được phải có đủ chữ tiếng Việt.
static bool viFont(const std::string&p){FontFace f;return f.load(p,21)&&f.has(0x1EC7)&&f.has(0x1B0)&&f.has(0x110);}
std::vector<std::pair<std::string,std::string>> UI::fontList()const{
  std::vector<std::pair<std::string,std::string>> v{{"DejaVu Thường",""}};
  const std::string bold=appHome()+"/assets/DejaVuSans-Bold.ttf",cond=appHome()+"/Relax/RetroBooks/font.ttf";
  if(viFont(bold))v.push_back({"DejaVu Đậm",bold});
  if(viFont(cond))v.push_back({"DejaVu Hẹp",cond});
  const char*sd=std::getenv("ONEALL_SD");const std::string dir=std::string(sd?sd:"/mnt/SDCARD")+"/Fonts";
  std::vector<std::string> user;
  if(DIR*d=opendir(dir.c_str())){while(dirent*e=readdir(d)){const std::string n=e->d_name;if(n.size()>4&&n[0]!='.'&&(n.substr(n.size()-4)==".ttf"||n.substr(n.size()-4)==".TTF")&&viFont(dir+"/"+n))user.push_back(n);}closedir(d);}
  std::sort(user.begin(),user.end());for(const auto&n:user)v.push_back({n.substr(0,n.size()-4),dir+"/"+n});
  return v;
}
void UI::applyFont(){
  std::vector<std::string> paths;if(!fontPath_.empty()&&viFont(fontPath_))paths.push_back(fontPath_);
  paths.push_back(appHome()+"/assets/DejaVuSans.ttf");
  for(const char*p:{"/usr/trimui/res/DejaVuSans.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/usr/share/fonts/TTF/DejaVuSans.ttf","/usr/share/fonts/dejavu/DejaVuSans.ttf","/mnt/SDCARD/Apps/ONE_ALL/assets/DejaVuSans.ttf"})paths.push_back(p);
  for(const auto&p:paths)if(font_.load(p,21)){smallFont_.copyFrom(font_,16);largeFont_.copyFrom(font_,30);std::fprintf(stderr,"Font: %s\n",p.c_str());break;}
  clearTextCache();
}
bool UI::open(){
  if(window_)return true;
  if(SDL_InitSubSystem(SDL_INIT_VIDEO|SDL_INIT_EVENTS)!=0){setToast(SDL_GetError());std::fprintf(stderr,"SDL_Init: %s\n",SDL_GetError());return false;}
  SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY,"1");
  SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
  window_=SDL_CreateWindow("AThu - One All - v" ONEALL_VERSION,SDL_WINDOWPOS_UNDEFINED,SDL_WINDOWPOS_UNDEFINED,1024,768,SDL_WINDOW_FULLSCREEN_DESKTOP|SDL_WINDOW_SHOWN);
  if(!window_){std::fprintf(stderr,"SDL_CreateWindow: %s\n",SDL_GetError());SDL_QuitSubSystem(SDL_INIT_VIDEO|SDL_INIT_EVENTS);return false;}
  renderer_=SDL_CreateRenderer(window_,-1,SDL_RENDERER_ACCELERATED|SDL_RENDERER_PRESENTVSYNC);if(!renderer_){std::fprintf(stderr,"Accelerated renderer failed (%s); dùng software renderer\n",SDL_GetError());renderer_=SDL_CreateRenderer(window_,-1,SDL_RENDERER_SOFTWARE);}
  if(!renderer_){std::fprintf(stderr,"SDL_CreateRenderer: %s\n",SDL_GetError());close();return false;}SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);SDL_RenderSetLogicalSize(renderer_,1024,768);SDL_ShowCursor(SDL_DISABLE);
  applyFont();
  if(!font_.ok())std::fprintf(stderr,"CANH BAO: khong tim thay font; chu se khong hien thi. Chep DejaVuSans.ttf vao %s/assets/\n",appHome().c_str());
  loadJoyMap();
  openJs();
  if(!useJs_){if(SDL_InitSubSystem(SDL_INIT_JOYSTICK|SDL_INIT_GAMECONTROLLER)!=0)std::fprintf(stderr,"SDL joystick init: %s\n",SDL_GetError());else openPads();}
  ensureBackground(); // ảnh nền (nếu đã đặt trong Cài đặt)
  page_=0;cursor_=0;nextNotify_=SDL_GetTicks()+6000;return true; // kiểm tra bản mới ~6 giây sau khi mở (cần Wi-Fi)
}
void UI::close(){saverStop();alertOn_=false;alertAsk_=false;alertQ_.clear();dropBird();if(coverTex_){SDL_DestroyTexture(coverTex_);coverTex_=nullptr;coverLoaded_.clear();}if(glowTex_){SDL_DestroyTexture(glowTex_);glowTex_=nullptr;}clearIconCache();clearTextCache();dropBackgroundTexture();closePads();if(renderer_){SDL_DestroyRenderer(renderer_);renderer_=nullptr;}if(window_){SDL_DestroyWindow(window_);window_=nullptr;}SDL_QuitSubSystem(SDL_INIT_VIDEO|SDL_INIT_JOYSTICK|SDL_INIT_GAMECONTROLLER|SDL_INIT_EVENTS);}
void UI::setToast(const std::string&s,Uint32 ms){toast_=s;toastUntil_=SDL_GetTicks()+ms;}
void UI::startOtaJob(){
  if(otaPid_>0){setToast("Đang kiểm tra cập nhật, đợi xong đã");return;}
  std::string script=appHome()+"/scripts/ota.sh";if(access(script.c_str(),R_OK)!=0){setToast("Thiếu scripts/ota.sh");return;}
  std::remove((appHome()+"/ota.result").c_str());std::remove((appHome()+"/.ota/progress").c_str());
  pid_t pid=fork();if(pid==0){int nul=::open("/dev/null",O_RDWR);if(nul>=0){dup2(nul,0);dup2(nul,1);dup2(nul,2);}execl("/bin/sh","sh",script.c_str(),"check",(char*)nullptr);_exit(127);}
  if(pid<0){setToast("Không chạy được tiến trình cập nhật");return;}
  otaPid_=pid;otaModal_=true;otaDone_=false;otaPct_=-1;otaStage_="check";otaText_="Đang kiểm tra cập nhật...";otaFinal_.clear();otaExit_=0;otaStart_=SDL_GetTicks();otaLastPoll_=0;
}
// Khi hộp OTA đang mở thì pollOtaProgress lo hết (không toast trùng).
void UI::pollOta(){
  if(otaModal_)return;
  if(otaPid_>0){int st=0;if(waitpid(otaPid_,&st,WNOHANG)==otaPid_)otaPid_=-1;}
  std::string rp=appHome()+"/ota.result";std::ifstream f(rp);if(!f)return;std::string line;std::getline(f,line);f.close();
  if(line.empty()&&otaPid_>0)return; // job đang chạy, chưa có kết quả
  std::remove(rp.c_str());if(!trim(line).empty())setToast(trim(line),7000);
}
// Đọc .ota/progress (giai_doan|phan_tram|chu) ~4 lần/giây; khi tiến trình kết thúc đọc ota.result và giữ hộp đến khi người dùng đóng.
void UI::pollOtaProgress(){
  if(!otaModal_||otaDone_)return;
  Uint32 now=SDL_GetTicks();if(otaLastPoll_&&now-otaLastPoll_<250)return;otaLastPoll_=now;
  bool finished=false;
  if(otaPid_>0){int st=0;pid_t r=waitpid(otaPid_,&st,WNOHANG);if(r==otaPid_){otaPid_=-1;finished=true;otaExit_=WIFEXITED(st)?WEXITSTATUS(st):1;}else if(r<0){otaPid_=-1;finished=true;otaExit_=1;}}
  else finished=true;
  if(!finished){
    std::ifstream f(appHome()+"/.ota/progress");std::string line;
    if(f&&std::getline(f,line)){size_t a=line.find('|'),b=a==std::string::npos?a:line.find('|',a+1);
      if(b!=std::string::npos){otaStage_=line.substr(0,a);otaPct_=std::atoi(line.substr(a+1,b-a-1).c_str());otaText_=line.substr(b+1);}}
    return;
  }
  std::string rp=appHome()+"/ota.result";std::ifstream f(rp);std::string line;if(f)std::getline(f,line);f.close();std::remove(rp.c_str());
  line=trim(line);
  if(line.empty())line=otaExit_==0?"Hoàn tất.":"Tiến trình cập nhật dừng bất thường (mã "+std::to_string(otaExit_)+"). Xem ota.log";
  otaFinal_=line;otaDone_=true;otaPct_=otaExit_==0?100:otaPct_;
  if(otaExit_==0){otaAvail_.clear();
    // đã cài bản mới (VERSION trên thẻ khác bản đang chạy) -> báo rồi tự thoát
    std::ifstream vf(appHome()+"/VERSION");std::string v;if(vf&&std::getline(vf,v)&&trim(v)!=ONEALL_VERSION){otaFinal_="Đã cập nhật lên v"+trim(v)+". Tự thoát sau 3 giây...";exitAt_=now+3000;}}   // v1.8.4: cập nhật xong -> chim thôi đậu ở Cài đặt và về ổ
}
// ---- Thông báo cập nhật (v1.2.9) ----
// Đọc kết quả của `ota.sh notify`: .ota/available = "phiên_bản|thời_gian"; .ota/apps_available = từng dòng "thư_mục_app|bản_đang_cài|bản_mới".
void UI::pollUpdates(){
  std::string av;{std::ifstream f(appHome()+"/.ota/available");std::string line;if(f&&std::getline(f,line)){size_t b=line.find('|');av=trim(b==std::string::npos?line:line.substr(0,b));}}
  if(!av.empty()&&!verGt(av,ONEALL_VERSION))av.clear(); // đã dùng bản này (hoặc mới hơn) rồi
  otaAvail_=av;
  if(!av.empty()&&av!=notifiedVer_){notifiedVer_=av;setToast("Có bản One All mới v"+av+"! Cài đặt → Hệ thống → Cập nhật One All (OTA)",9000);}
  std::map<std::string,std::string> m;int fresh=0;
  {std::ifstream f(appHome()+"/.ota/apps_available");std::string line;
   while(std::getline(f,line)){line=trim(line);if(line.empty())continue;size_t a=line.find('|'),b=a==std::string::npos?a:line.find('|',a+1);if(b==std::string::npos)continue;
     m[line.substr(0,a)]=line.substr(b+1);}}
  for(const auto&kv:m){auto it=appUpd_.find(kv.first);if(it==appUpd_.end()||it->second!=kv.second)++fresh;}
  if(fresh>0&&!appUpdToastDone_){appUpdToastDone_=true;setToast(std::to_string(m.size())+" ứng dụng có bản mới (chấm đỏ ở tab Ứng dụng)",7000);}
  appUpd_=m;
}
// Chạy nền `ota.sh notify` (chỉ kiểm tra, KHÔNG cài). Tự chạy khi có Wi-Fi: lần đầu sau khi mở, rồi mỗi 30 phút; lỗi mạng thì thử lại sau 3 phút.
void UI::startNotifyJob(bool manual){
  if(notifyPid_>0){if(manual)setToast("Đang kiểm tra bản mới, đợi xong đã");return;}
  std::string script=appHome()+"/scripts/ota.sh";if(access(script.c_str(),R_OK)!=0){if(manual)setToast("Thiếu scripts/ota.sh");nextNotify_=SDL_GetTicks()+3600000;return;}
  pid_t pid=fork();if(pid==0){int nul=::open("/dev/null",O_RDWR);if(nul>=0){dup2(nul,0);dup2(nul,1);dup2(nul,2);}execl("/bin/sh","sh",script.c_str(),"notify",(char*)nullptr);_exit(127);}
  if(pid<0){nextNotify_=SDL_GetTicks()+180000;return;}
  notifyPid_=pid;notifyManual_=manual;if(manual)setToast("Đang kiểm tra bản mới của One All và các app...",4000);
}
void UI::pollNotify(){
  Uint32 now=SDL_GetTicks();
  if(notifyPid_>0){
    int st=0;pid_t r=waitpid(notifyPid_,&st,WNOHANG);
    if(r==notifyPid_||r<0){
      int rc=(r==notifyPid_&&WIFEXITED(st))?WEXITSTATUS(st):1;notifyPid_=-1;lastScan_=0; // quét lại ngay để chấm đỏ hiện liền
      nextNotify_=now+(rc==0?1800000u:(rc==3?3600000u:180000u));
      if(notifyManual_){notifyManual_=false;pollUpdates();
        if(rc==3)setToast("Chưa có nguồn kiểm tra: điền OTA_URL trong ota.conf, hoặc thêm update.conf cho app",6000);
        else if(rc!=0)setToast("Không kiểm tra được (chưa có mạng?). Xem ota.log",6000);
        else if(otaAvail_.empty()&&appUpd_.empty())setToast("Mọi thứ đều đã là bản mới nhất",5000);
        else setToast(otaAvail_.empty()?std::to_string(appUpd_.size())+" ứng dụng có bản mới":"Có bản One All mới v"+otaAvail_,6000);}
    }
    return;
  }
  if(!window_||now<nextNotify_||otaModal_||otaPid_>0||swapPid_>0)return;
  if(cachedSnapshot_.wifiState!=kWifiConnected){nextNotify_=now+15000;return;} // chưa có mạng: xem lại sau 15 giây
  startNotifyJob(false);
}
// Chấm đỏ có viền sáng, nhấp nhẹ để dễ thấy.
// v1.8.8: thư mục của app (Apps/<tên>) có nằm trong danh sách lỗi của Tổng quản không.
bool UI::gameHasErr(const AppEntry& a) const{
  std::string p=a.path;while(!p.empty()&&p.back()=='/')p.pop_back();
  const size_t k=p.find_last_of('/');const std::string folder=k==std::string::npos?p:p.substr(k+1);
  return std::find(preyFolders_.begin(),preyFolders_.end(),folder)!=preyFolders_.end();
}
void UI::drawBadge(int cx,int cy,int r){
  if(!renderer_||r<3)return;
  cy+=dyOff_;
  double pulse=0.5+0.5*std::sin(SDL_GetTicks()/380.0);int rr=r+(int)std::lround(pulse*1.5);
  auto disc=[&](int rad,SDL_Color c){SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,c.a);for(int dy=-rad;dy<=rad;dy++){int dx=(int)std::lround(std::sqrt((double)rad*rad-(double)dy*dy));SDL_RenderDrawLine(renderer_,cx-dx,cy+dy,cx+dx,cy+dy);}};
  SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);
  disc(rr+3,SDL_Color{255,255,255,235});disc(rr,SDL_Color{232,48,48,255});
  disc(std::max(1,rr/3),SDL_Color{255,150,150,230});
}
// Icon pin + % ở đầu màn hình. Pin đầy xanh; ≤30% vàng; ≤15% đỏ (khi không sạc); đang sạc: xanh + tia sét.
void UI::drawBattery(int xRight,int yc,const SystemSnapshot&s){
  if(!renderer_)return;
  const bool known=s.batteryPct>=0;const int pct=known?std::clamp(s.batteryPct,0,100):0;
  const bool chg=s.batteryStatus=="Charging";
  SDL_Color col=!known?TH.muted:(chg?TH.good:(pct<=15?TH.bad:(pct<=30?TH.warn:TH.good)));
  const std::string t=known?std::to_string(pct)+"%":"--%";
  const int tw=textWidth(t,17);const int tx=xRight-tw;text(t,tx,yc-11,known&&pct<=15&&!chg?TH.bad:TH.text,17);
  const int bw=34,bh=16;const int bx=tx-10-bw-3,by=yc-bh/2; // thân pin + đầu cực 3px bên phải
  SDL_Color ol=known?TH.text2:TH.muted;
  SDL_SetRenderDrawColor(renderer_,ol.r,ol.g,ol.b,ol.a);
  SDL_Rect body{bx,by,bw,bh};SDL_RenderDrawRect(renderer_,&body);SDL_Rect in{bx+1,by+1,bw-2,bh-2};SDL_RenderDrawRect(renderer_,&in);
  SDL_Rect nub{bx+bw,by+4,3,bh-8};SDL_RenderFillRect(renderer_,&nub);
  if(known&&pct>0){int fw=std::max(2,(bw-6)*pct/100);SDL_Rect f{bx+3,by+3,fw,bh-6};SDL_SetRenderDrawColor(renderer_,col.r,col.g,col.b,255);SDL_RenderFillRect(renderer_,&f);}
  if(chg){ // tia sét
    SDL_Color k=TH.textHi;SDL_SetRenderDrawColor(renderer_,k.r,k.g,k.b,255);
    int cx=bx+bw/2;SDL_Point z[]={{cx+2,by+2},{cx-3,by+bh/2},{cx+1,by+bh/2},{cx-2,by+bh-2}};
    for(int o=0;o<2;o++){for(int i=0;i<3;i++)SDL_RenderDrawLine(renderer_,z[i].x+o,z[i].y,z[i+1].x+o,z[i+1].y);}
  }
}
// Thanh sóng Wi-Fi ở đầu màn hình: SÁNG khi Wi-Fi bật, TỐI khi tắt.
//  - đã kết nối: số vạch sáng theo sóng (xanh); bật nhưng chưa kết nối/chưa IP: sáng đủ 4 vạch (vàng);
//  - tắt / không có wlan: 4 vạch tối; đang bật/tắt: nhấp nháy; không đọc được: vạch mờ.
void UI::drawWifiBar(int x,int yb,const SystemSnapshot&s){
  if(!renderer_)return;
  const int bw=6,gap=4,hs[4]={8,14,20,26};
  const bool busy=wifiPid_>0;
  const bool on=s.wifiState>=kWifiOnNoLink&&s.wifiState<=kWifiConnected;
  int lit=0;SDL_Color lc=TH.good;
  if(busy){lit=((SDL_GetTicks()/400)%2)?4:0;lc=TH.warn;}
  else if(s.wifiState==kWifiConnected){lc=TH.good;lit=s.wifiDbm==0?4:(s.wifiDbm>=-55?4:(s.wifiDbm>=-67?3:(s.wifiDbm>=-78?2:1)));}
  else if(on){lc=TH.warn;lit=4;}
  SDL_Color off{TH.muted.r,TH.muted.g,TH.muted.b,(Uint8)(s.wifiState==kWifiUnknown?110:60)};
  for(int i=0;i<4;i++){SDL_Rect r{x+i*(bw+gap),yb-hs[i],bw,hs[i]};panel(r,2,i<lit?lc:off);}
  if(!busy&&s.wifiState==kWifiUnknown)text("?",x+4*(bw+gap)+2,yb-22,TH.muted,14);
}
void UI::clearIconCache(){for(auto&kv:iconCache_)if(kv.second.tex)SDL_DestroyTexture(kv.second.tex);iconCache_.clear();}
// Icon của app (v1.3.0): lấy ứng viên đầu tiên nạp được, theo thứ tự ở iconCandidates (ui_bg.cpp).
UI::IconTex* UI::iconFor(const AppEntry&a,bool selected,int box){
  if(!renderer_||box<=0||a.path.empty())return nullptr;
  for(const std::string& full:iconCandidates(a,selected)){
    IconTex* t=iconTexFor(full,box);
    if(t&&t->tex)return t;
  }
  return nullptr;
}
// Nạp một file PNG, dựng theo kiểu icon (iconStyle_) rồi cache texture theo (đường dẫn, cỡ ô, kiểu).
UI::IconTex* UI::iconTexFor(const std::string&full,int box){
  const std::string key=full+"|"+std::to_string(box)+"|"+std::to_string(iconStyle_);
  Uint32 now=SDL_GetTicks();
  auto it=iconCache_.find(key);
  if(it!=iconCache_.end()){
    if(it->second.tex)return &it->second;
    if(now-it->second.tried<30000)return nullptr; // lần trước lỗi/không có: thử lại sau 30 giây
    iconCache_.erase(it);
  }
  if(access(full.c_str(),R_OK)!=0){IconTex miss;miss.tried=now;iconCache_.emplace(key,miss);return nullptr;} // không có file: ghi nhớ, không tốn lượt nạp
  if(iconLoads_>=2)return nullptr; // dàn việc giải PNG ra nhiều khung hình, tránh khựng khi mở trang
  ++iconLoads_;
  if(iconCache_.size()>160)clearIconCache();
  IconTex t;t.tried=now;Image img;std::string err;
  if(loadPngFile(full,img,err)){
    Image th=makeIconImage(img,iconStyle_,box);
    t.tex=textureFromImage(th);t.w=th.w;t.h=th.h;
  }else if(debugOn())std::fprintf(stderr,"Icon %s: %s\n",full.c_str(),err.c_str());
  return &iconCache_.emplace(key,t).first->second;
}
SDL_Texture* UI::textureFromImage(const Image&th){
  if(!renderer_||th.w<=0||th.h<=0)return nullptr;
  SDL_Surface*s=SDL_CreateRGBSurfaceWithFormat(0,th.w,th.h,32,SDL_PIXELFORMAT_ARGB8888); // cùng định dạng với phần vẽ chữ (fontrender.hpp)
  if(!s)return nullptr;
  SDL_LockSurface(s);
  for(int y=0;y<th.h;y++){Uint8*d=static_cast<Uint8*>(s->pixels)+(size_t)y*s->pitch;const Uint8*q=&th.rgba[(size_t)y*th.w*4];for(int x=0;x<th.w;x++,d+=4,q+=4){d[0]=q[2];d[1]=q[1];d[2]=q[0];d[3]=q[3];}} // RGBA -> BGRA (byte order của ARGB8888 trên little-endian)
  SDL_UnlockSurface(s);
  SDL_Texture*tex=SDL_CreateTextureFromSurface(renderer_,s);SDL_FreeSurface(s);
  return tex;
}
void UI::drawIcon(const AppEntry&a,int x,int y,int S,bool sel){
  if(!renderer_||S<=0)return;
  IconTex*t=iconFor(a,sel,S);
  if(t&&t->tex){SDL_Rect d{x+(S-t->w)/2,y+(S-t->h)/2+dyOff_,t->w,t->h};SDL_RenderCopy(renderer_,t->tex,nullptr,&d);return;}
  // Không có icon nào nạp được (và không bật icon nhóm): khung trống kèm chữ cái đầu của tên app
  panel({x,y,S,S},std::max(6,S/6),TH.card2);
  const std::string&nm=a.origName.empty()?a.name:a.origName;
  if(!nm.empty()){size_t n=1;unsigned char c0=(unsigned char)nm[0];if(c0>=0xF0)n=4;else if(c0>=0xE0)n=3;else if(c0>=0xC0)n=2;n=std::min(n,nm.size());
    std::string ch=nm.substr(0,n);if(n==1)ch[0]=(char)std::toupper(c0);int sz=S>=56?28:(S>=40?20:16);int tw=textWidth(ch,sz);text(ch,x+(S-tw)/2,y+(int)((S-sz*1.25)/2),TH.accent,sz);}
}
void UI::clearTextCache(){for(auto&kv:textCache_)if(kv.second.tex)SDL_DestroyTexture(kv.second.tex);textCache_.clear();}
void UI::text(const std::string&s,int x,int y,SDL_Color color,int size){textPx(s,x,y,color,size>=28?30:(size<=17?16:21));}

// ---- Muc "Co hien thi ung dung" (zoom_ -2..3): moi muc co cot/hang + co chu rieng, khac nhau ro ret
namespace {
struct ZoomLv{int cols,title,sub,icon,rowH,fs,small;const char*name;};
const ZoomLv kZoom[6]={
  {5,13,11,34, 38,13,11,"Rất bé"},
  {4,15,13,44, 46,16,13,"Bé"},
  {3,17,15,60, 62,21,14,"Vừa"},
  {3,21,18,60, 72,25,17,"Khá to"},
  {2,25,20,72, 84,29,19,"To"},
  {2,30,24,80, 96,34,22,"Rất to"}};
const ZoomLv&zoomLv(int z){return kZoom[std::clamp(z,-2,3)+2];}
}
int UI::gridCols() const{return zoomLv(zoom_).cols;}
int UI::listRowH() const{return zoomLv(zoom_).rowH;}
std::string UI::zoomLabel() const{return std::string(zoomLv(zoom_).name);}
void UI::textPx(const std::string&s0,int x,int y,SDL_Color color,int px){const std::string s=tr(s0);
  if(!renderer_||s.empty()||!font_.ok())return;px=std::clamp(userPx(px),8,64);
  {const int w=font_.width(s,(float)px);if(x>=0&&x<990&&x+w>996)px=std::max(10,px*(996-x)/w);}   // không để tràn mép khung
  char head[32];std::snprintf(head,sizeof(head),"p%d|%02x%02x%02x%02x|",px,color.r,color.g,color.b,color.a);std::string key=head+s;
  auto it=textCache_.find(key);
  if(it==textCache_.end()){
    if(textCache_.size()>700)clearTextCache();
    SDL_Surface*surf=font_.render(s,color,(float)px);TextTex tt;if(surf){tt.tex=SDL_CreateTextureFromSurface(renderer_,surf);tt.w=surf->w;tt.h=surf->h;SDL_FreeSurface(surf);}
    it=textCache_.emplace(key,tt).first;
  }
  if(it->second.tex){SDL_Rect r{x,y+dyOff_,it->second.w,it->second.h};SDL_RenderCopy(renderer_,it->second.tex,nullptr,&r);}
}
int UI::textWidthPx(const std::string&s0,int px){const std::string s=tr(s0);return font_.ok()?font_.width(s,(float)std::clamp(userPx(px),8,64)):0;}
// Trang Cài đặt/Ứng dụng tự co theo "Cỡ chữ"; các trang khác phóng vừa phải để không tràn khung.
int UI::userPx(int px)const{if(page_==3||page_==1)return px;return (int)std::lround(px*std::clamp(setScale(),0.92,1.12));}
std::string UI::fitPx(const std::string&s0,int maxW,int px){
  if(maxW<=0)return std::string();if(textWidthPx(s0,px)<=maxW)return s0;
  std::vector<size_t> cuts;for(size_t k=0;k<s0.size();++k)if((static_cast<unsigned char>(s0[k])&0xC0)!=0x80)cuts.push_back(k);
  cuts.push_back(s0.size());                       // cuts[n] = vi tri byte sau n ky tu
  size_t lo=0,hi=cuts.size()-1;                    // tim so ky tu nhieu nhat con vua cung dau "..."
  while(lo<hi){size_t mid=(lo+hi+1)/2;if(textWidthPx(s0.substr(0,cuts[mid])+"...",px)<=maxW)lo=mid;else hi=mid-1;}
  return lo==0?std::string("..."):s0.substr(0,cuts[lo])+"...";
}
void UI::panel(SDL_Rect r,int rad,SDL_Color c){if(!renderer_||r.w<=0||r.h<=0)return;r.y+=dyOff_;rad=std::clamp(rad*TH.radiusPct/100,0,std::min(r.w/2,r.h/2));
  SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,c.a);SDL_Rect mid{r.x,r.y+rad,r.w,r.h-2*rad};SDL_RenderFillRect(renderer_,&mid);
  for(int y=0;y<rad;y++){double d=rad-y-0.5,in=rad-std::sqrt((double)rad*rad-d*d);int i=(int)std::ceil(in);int top=r.y+y,bot=r.y+r.h-1-y;
    SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,c.a);SDL_RenderDrawLine(renderer_,r.x+i,top,r.x+r.w-1-i,top);SDL_RenderDrawLine(renderer_,r.x+i,bot,r.x+r.w-1-i,bot);
    if(i>0){SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,(Uint8)(c.a*(i-in)));for(int x:{r.x+i-1,r.x+r.w-i}){SDL_RenderDrawPoint(renderer_,x,top);SDL_RenderDrawPoint(renderer_,x,bot);}}}
}
bool UI::draw(AppManager&manager,SystemMonitor&monitor){if(!window_&&!open())return false;pollSwapJob();pollWifiJob();pollOtaProgress();pollNotify();pollGuard();Uint32 now=SDL_GetTicks();if(!lastScan_||now-lastScan_>=5000){cachedApps_=manager.scan();lastScan_=now;pollOta();refreshAutostart();pollUpdates();rebuildView();}pollTool();if(!hasSnapshot_||now-lastSnapshot_>=1000){cachedSnapshot_=monitor.snapshot();lastSnapshot_=now;hasSnapshot_=true;}input(manager,viewApps_);if(!window_)return false;if(saverIdle()){drawSaver(cachedSnapshot_);return true;}renderPage(manager,viewApps_,cachedSnapshot_);return window_!=nullptr;}
void UI::startSwapJob(const std::string&what,const std::string&arg){
  if(swapPid_>0){setToast("RAM ảo đang được áp dụng, đợi xong đã");return;}
  std::string script=appHome()+"/scripts/swap.sh";
  if(access(script.c_str(),R_OK)!=0){setToast("Thiếu scripts/swap.sh");return;}
  std::remove((appHome()+"/swap.result").c_str());
  pid_t pid=fork();
  if(pid==0){int nul=::open("/dev/null",O_RDWR);if(nul>=0){dup2(nul,0);dup2(nul,1);dup2(nul,2);}
    if(arg.empty())execl("/bin/sh","sh",script.c_str(),what.c_str(),(char*)nullptr);else execl("/bin/sh","sh",script.c_str(),what.c_str(),arg.c_str(),(char*)nullptr);_exit(127);}
  if(pid<0){setToast("Không chạy được tiến trình RAM ảo");return;}
  swapPid_=pid;setToast(what=="disable"?"Đang tắt RAM ảo...":"Đang bật RAM ảo... có thể mất vài chục giây");
}
void UI::pollSwapJob(){
  if(swapPid_<=0)return;
  int st=0;
  pid_t r=waitpid(swapPid_,&st,WNOHANG);
  if(r!=swapPid_){return;}
  swapPid_=-1;
  lastSnapshot_=0;
  std::ifstream f(appHome()+"/swap.result");std::string line;std::getline(f,line);
  setToast(line.empty()?"RAM ảo: không có kết quả, xem swap.log":trim(line));
}
void UI::loadJoyMap(){
  // Mặc định cho TrimUI tg5040/Brick (chỉ số nút SDL_Joystick). Có thể ghi đè bằng joymap.conf cạnh launch.sh.
  joyA_=1;joyB_=0;joyX_=3;joyY_=2;joyL1_=4;joyR1_=5;joySelect_=6;joyStart_=7;joyZoomOut_=-1;
  std::ifstream f(appHome()+"/joymap.conf");std::string line;
  while(std::getline(f,line)){auto h=line.find('#');if(h!=std::string::npos)line.erase(h);auto eq=line.find('=');if(eq==std::string::npos)continue;
    std::string k=lower(trim(line.substr(0,eq)));int v=-1;try{v=std::stoi(trim(line.substr(eq+1)));}catch(...){continue;}
    if(k=="a")joyA_=v;else if(k=="b")joyB_=v;else if(k=="x")joyX_=v;else if(k=="y")joyY_=v;else if(k=="l1")joyL1_=v;else if(k=="r1")joyR1_=v;else if(k=="select")joySelect_=v;else if(k=="start")joyStart_=v;else if(k=="zoomout")joyZoomOut_=v;}
}
void UI::openJs(){
  lastJsOpen_=SDL_GetTicks();
  if(DIR*d=opendir("/dev/input")){
    while(dirent*e=readdir(d)){if(std::strncmp(e->d_name,"js",2)!=0)continue;std::string p=std::string("/dev/input/")+e->d_name;int fd=::open(p.c_str(),O_RDONLY|O_NONBLOCK);if(fd>=0){jsFds_.push_back(fd);std::fprintf(stderr,"Input: %s (joydev)\n",p.c_str());}}
    closedir(d);
  }
  if(!jsFds_.empty())useJs_=true;
}
void UI::openPads(){
  for(int i=0;i<SDL_NumJoysticks();++i){
    std::string name=SDL_JoystickNameForIndex(i)?SDL_JoystickNameForIndex(i):"";
    bool trimui=lower(name).find("trimui")!=std::string::npos;
    std::fprintf(stderr,"Input %d: %s (%s)\n",i,name.c_str(),trimui?"raw/TrimUI":(SDL_IsGameController(i)?"controller":"raw"));
    if(!trimui&&SDL_IsGameController(i)){if(auto*c=SDL_GameControllerOpen(i))pads_.push_back(c);}
    else if(auto*j=SDL_JoystickOpen(i))joys_.push_back(j);
  }
}
void UI::closePads(){for(int fd:jsFds_)::close(fd);jsFds_.clear();for(auto*c:pads_)SDL_GameControllerClose(c);pads_.clear();for(auto*j:joys_)SDL_JoystickClose(j);joys_.clear();heldDir_=0;}
void UI::input(AppManager&manager,const std::vector<AppEntry>&apps){
  SDL_Event e;
  // action: 1 up, 2 down, 3 left, 4 right, 5 accept, 6 back, 7 view, 8 zoom+, 9 zoom-, 10 prev tab, 11 next tab, 12 settings, 13 hide/restore
  auto setDir=[&](int dir){if(dir!=heldDir_){heldDir_=dir;nextRepeat_=SDL_GetTicks()+380;if(dir)handleAction(dir,manager,apps);}};
  auto jsDir=[&](){int x=hatX_?hatX_:stickX_,y=hatY_?hatY_:stickY_;int dir=0;if(std::abs(y)>=std::abs(x)){if(y<-16000)dir=1;else if(y>16000)dir=2;}else{if(x<-16000)dir=3;else if(x>16000)dir=4;}setDir(dir);};
  if(window_&&useJs_){
    if(jsFds_.empty()&&SDL_GetTicks()-lastJsOpen_>1000)openJs();
    for(size_t i=0;i<jsFds_.size();){
      js_event ev;bool dead=false;
      for(;;){
        ssize_t n=::read(jsFds_[i],&ev,sizeof(ev));
        if(n==(ssize_t)sizeof(ev)){
          if(ev.type&JS_EVENT_INIT)continue;
          if(ev.type==JS_EVENT_BUTTON&&ev.value){
            int b=ev.number,action=0;if(debugOn())std::fprintf(stderr,"js button %d\n",b);
            if(b==joyA_)action=5;else if(b==joyB_)action=6;else if(b==joyX_)action=7;else if(b==joyY_)action=8;else if(b==joyL1_)action=10;else if(b==joyR1_)action=11;else if(b==joySelect_)action=13;else if(b==joyStart_)action=12;else if(b==joyZoomOut_)action=9;
            if(action&&window_)handleAction(action,manager,apps);
          }else if(ev.type==JS_EVENT_AXIS){
            if(ev.number==6||ev.number==16)hatX_=ev.value;else if(ev.number==7||ev.number==17)hatY_=ev.value;else if(ev.number==0)stickX_=ev.value;else if(ev.number==1)stickY_=ev.value;else continue;
            jsDir();
          }
        }else{if(n<0&&errno!=EAGAIN&&errno!=EINTR)dead=true;break;}
        if(!window_)return;
      }
      if(dead){::close(jsFds_[i]);jsFds_.erase(jsFds_.begin()+i);hatX_=hatY_=stickX_=stickY_=0;setDir(0);}else ++i;
    }
  }
  while(window_&&SDL_PollEvent(&e)){
    if(e.type==SDL_QUIT){close();return;}
    if(e.type==SDL_MOUSEBUTTONDOWN&&!chatOn_&&!oskOn_&&e.button.x>=birdRect_.x-6&&e.button.x<=birdRect_.x+birdRect_.w+6&&e.button.y>=birdRect_.y-4&&e.button.y<=birdRect_.y+birdRect_.h+4){openChat();continue;}
    int action=0;
    if(e.type==SDL_KEYDOWN){
      if(e.key.repeat){int k=e.key.keysym.sym;if(k==SDLK_UP)action=1;else if(k==SDLK_DOWN)action=2;else if(k==SDLK_LEFT)action=3;else if(k==SDLK_RIGHT)action=4;}
      else switch(e.key.keysym.sym){case SDLK_UP:action=1;break;case SDLK_DOWN:action=2;break;case SDLK_LEFT:action=3;break;case SDLK_RIGHT:action=4;break;case SDLK_RETURN:case SDLK_SPACE:action=5;break;case SDLK_ESCAPE:case SDLK_BACKSPACE:action=6;break;case SDLK_x:action=7;break;case SDLK_y:action=8;break;case SDLK_MINUS:action=9;break;case SDLK_PAGEUP:action=10;break;case SDLK_PAGEDOWN:action=11;break;case SDLK_HOME:action=12;break;case SDLK_TAB:action=13;break;case SDLK_f:action=14;break;}
    }else if(e.type==SDL_CONTROLLERBUTTONDOWN){
      switch(e.cbutton.button){case SDL_CONTROLLER_BUTTON_DPAD_UP:action=1;break;case SDL_CONTROLLER_BUTTON_DPAD_DOWN:action=2;break;case SDL_CONTROLLER_BUTTON_DPAD_LEFT:action=3;break;case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:action=4;break;case SDL_CONTROLLER_BUTTON_A:action=5;break;case SDL_CONTROLLER_BUTTON_B:action=6;break;case SDL_CONTROLLER_BUTTON_BACK:action=13;break;case SDL_CONTROLLER_BUTTON_X:action=7;break;case SDL_CONTROLLER_BUTTON_Y:action=8;break;case SDL_CONTROLLER_BUTTON_LEFTSTICK:action=9;break;case SDL_CONTROLLER_BUTTON_LEFTSHOULDER:action=10;break;case SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:action=11;break;case SDL_CONTROLLER_BUTTON_START:action=12;break;case SDL_CONTROLLER_BUTTON_RIGHTSTICK:action=14;break;}
    }else if(e.type==SDL_JOYBUTTONDOWN){
      if(SDL_GameControllerFromInstanceID(e.jbutton.which))continue; // đã xử lý qua controller API
      int b=e.jbutton.button;if(debugOn())std::fprintf(stderr,"joy button %d\n",b);
      if(b==joyA_)action=5;else if(b==joyB_)action=6;else if(b==joyX_)action=7;else if(b==joyY_)action=8;else if(b==joyL1_)action=10;else if(b==joyR1_)action=11;else if(b==joySelect_)action=13;else if(b==joyStart_)action=12;else if(b==joyZoomOut_)action=9;
    }else if(e.type==SDL_JOYHATMOTION){
      if(SDL_GameControllerFromInstanceID(e.jhat.which))continue;
      Uint8 v=e.jhat.value;setDir((v&SDL_HAT_UP)?1:(v&SDL_HAT_DOWN)?2:(v&SDL_HAT_LEFT)?3:(v&SDL_HAT_RIGHT)?4:0);continue;
    }else if(e.type==SDL_JOYAXISMOTION){
      if(SDL_GameControllerFromInstanceID(e.jaxis.which))continue;
      if(e.jaxis.axis==0||e.jaxis.axis==1){
        if(e.jaxis.axis==0)axisX_=e.jaxis.value;else axisY_=e.jaxis.value;
        int dir=0;if(std::abs(axisY_)>=std::abs(axisX_)){if(axisY_<-16000)dir=1;else if(axisY_>16000)dir=2;}else{if(axisX_<-16000)dir=3;else if(axisX_>16000)dir=4;}
        setDir(dir);
      }
      continue;
    }else if(e.type==SDL_JOYDEVICEADDED||e.type==SDL_CONTROLLERDEVICEADDED){closePads();openPads();continue;}
    if(action)handleAction(action,manager,apps);
  }
  // Giữ D-pad để cuộn nhanh.
  if(window_&&heldDir_&&SDL_GetTicks()>=nextRepeat_){nextRepeat_=SDL_GetTicks()+90;handleAction(heldDir_,manager,apps);}
  if(window_&&(page_==3||page_==4)){int vis=settingsVisible();if(cursor_<scroll_)scroll_=cursor_;if(cursor_>=scroll_+vis)scroll_=cursor_-vis+1;}
  if(window_&&(page_==1||page_==2)){int rowH=listRowH();int visible=page_==2?7:(page_==1&&grid_?(gridCols()*3):std::max(1,466/rowH));if(cursor_<scroll_)scroll_=cursor_;if(cursor_>=scroll_+visible)scroll_=cursor_-visible+1;}
}
void UI::handleAction(int action,AppManager&manager,const std::vector<AppEntry>&apps){
  if(saver_){saverAction(action);return;}
  if(saverWokeAt_&&SDL_GetTicks()-saverWokeAt_<300)return;
  lastInputAt_=SDL_GetTicks();
  if(otaModal_){if(otaDone_&&(action==5||action==6)){otaModal_=false;lastScan_=0;}return;} // đang chạy: giữ hộp, chưa cho thao tác
  if(bgPick_){bgPickerAction(action);return;} // hộp chọn ảnh nền (v1.3.0)
  if(oskOn_){
    const bool tx0=osk_.telex;int r=osk_.handle(action);if(osk_.telex!=tx0)saveSettings();
    if(r==1){std::string t=trim(osk_.text);oskOn_=false;
      if(oskPurpose_==1){search_=t;cursor_=0;scroll_=0;lastScan_=0;setToast(t.empty()?"Đã xóa tìm kiếm":"Tìm: "+t);}
      else if(oskPurpose_==3){if(!t.empty())sendChat(t);}
      else if(oskPurpose_==2){manager.updateMeta(renameId_,[&](Meta&m){m.alias=t;});lastScan_=0;setToast(t.empty()?"Đã bỏ tên riêng":"Đã đổi tên: "+t);}
      else if(oskPurpose_==5){mq_.load(appHome());mq_.text=t;mq_.on=t.empty()?0:1;mq_.save(appHome());setToast(t.empty()?"Đã tắt chữ chạy":"Chữ sẽ chạy trên màn hình chờ và khóa");}
      else if(oskPurpose_==4){birdName_=cleanBirdName(t);saveSettings();setToast(birdName_.empty()?"Đã dùng lại tên mặc định":"Đã đặt tên chim: "+birdName_);}}
    else if(r==2){oskOn_=false;setToast("Đã hủy");}
    return;
  }
  if(chatOn_){chatAction(action);return;}   // cửa sổ chat với chim AThu
  if(alertOn_&&alertAction(action))return;   // v1.8.1: bong bóng báo lỗi của chim: A xem báo cáo, X hỏi AI, B đóng
  // Hộp xác nhận phải được xử lý TRƯỚC báo cáo chẩn đoán (bản cũ bị kẹt vì kiểm tra detail_ trước).
  if(confirm_){
    if(action==3||action==4)confirmYes_=!confirmYes_;
    else if(action==6){confirm_=false;repairPrompt_=false;setToast("Đã hủy");}
    else if(action==5){
      if(!confirmYes_){confirm_=false;repairPrompt_=false;setToast("Không thay đổi file");return;}
      if(confirmKind_==1){auto r=manager.hideAll();setToast("Đã ẩn "+std::to_string(r.first)+" app; bỏ qua "+std::to_string(r.second)+" (app được bảo vệ hoặc lỗi)");lastScan_=0;}
      else if(confirmKind_==2){auto r=manager.restoreAll();setToast("Đã khôi phục "+std::to_string(r.first)+" app ra launcher gốc; bỏ qua "+std::to_string(r.second));lastScan_=0;}
      else if(confirmKind_==5){startSwapJob("apply",std::to_string(pendingSwapMb_));}
      else if(confirmKind_==7){startOtaJob();}
      else if(confirmKind_==8){startTool(pendingTool_,pendingToolTitle_);}
      else if(confirmKind_==9||confirmKind_==10){
        if(swapPid_>0||otaPid_>0){setToast("Đợi RAM ảo/OTA xong rồi mới tắt máy");confirm_=false;return;}
        powerAction_=confirmKind_==9?1:2;
      }
      else if(confirmKind_==6){int h=0,r=0,bad=0;for(const auto&a:apps){if(!sel_.count(a.id))continue;std::string m;if(manager.toggleHidden(a,m)){if(a.hidden)++r;else ++h;}else ++bad;}setToast("Đã ẩn "+std::to_string(h)+", hiện lại "+std::to_string(r)+(bad?", lỗi "+std::to_string(bad):std::string()));sel_.clear();selMode_=false;lastScan_=0;}
      else if(confirmKind_==3&&cursor_<(int)apps.size()){std::string msg;manager.repairSafe(apps[cursor_],msg);setToast(msg);lastScan_=0;}
      confirm_=false;repairPrompt_=false;if(confirmKind_!=5&&confirmKind_!=7&&confirmKind_!=8)cursor_=std::min(cursor_,std::max(0,(int)apps.size()-1));
    }
    return;
  }
  if(detail_){
    int maxScroll=std::max(0,(int)report_.size()-12);
    if(action==6){detail_=false;reportScroll_=0;detailKind_=0;}
    else if(action==1)reportScroll_=std::max(0,reportScroll_-1);
    else if(action==2)reportScroll_=std::min(reportScroll_+1,maxScroll);
    else if(detailKind_>=1&&action==3)reportScroll_=std::max(0,reportScroll_-12);
    else if(detailKind_>=1&&action==4)reportScroll_=std::min(reportScroll_+12,maxScroll);
    else if(detailKind_==2&&action==7)startAskJob();   // Tổng quản: X = hỏi AI giải thích báo cáo
    else if(detailKind_==2&&action==8)guardAck();      // Tổng quản: Y = đã xem, chỉ báo lỗi mới
    else if(action==5&&detailKind_==0){repairPrompt_=true;confirm_=true;confirmKind_=3;confirmYes_=false;}
    return;
  }
  if(menu_){
    auto items=menuItems(apps);int n=(int)items.size();
    if(action==1)menuCursor_=(menuCursor_+n-1)%n;else if(action==2)menuCursor_=(menuCursor_+1)%n;
    else if(action==6||action==7)menu_=false;
    else if(action==5)menuAction(menuCursor_,manager,apps);
    return;
  }
  if(page_==1&&selMode_){
    if(action==6){selMode_=false;sel_.clear();setToast("Thoát chế độ chọn nhiều");return;}
    if(action==5){if(cursor_<(int)apps.size()){const std::string&id=apps[cursor_].id;if(sel_.count(id))sel_.erase(id);else sel_.insert(id);}return;}
    if(action==7){if(sel_.size()>=apps.size()&&!apps.empty())sel_.clear();else for(const auto&a:apps)sel_.insert(a.id);setToast(sel_.empty()?"Bỏ chọn hết":"Đã chọn tất cả "+std::to_string(sel_.size())+" app");return;}
    if(action==13){if(sel_.empty()){setToast("Chưa chọn app nào (A để chọn, X chọn tất cả)");return;}confirm_=true;confirmKind_=6;confirmYes_=false;return;}
    if(action==8||action==9)return;
  }
  if(action==10||action==11){birdFocus_=false;page_=(page_+(action==11?1:5))%6;cursor_=0;scroll_=0;dashScroll_=0;dashShown_=0;dashCur_=-1;setFocus_=0;detail_=false;selMode_=false;sel_.clear();return;}
  if(action==12){page_=3;cursor_=0;scroll_=0;setFocus_=0;selMode_=false;sel_.clear();return;}
  if(action==14&&page_==0&&dashCur_<0&&!birdFocus_&&dashHasMusic()){openMusic(manager);return;}   // R3 trên thẻ nhạc: mở app Nghe nhạc (v1.8.0)
  if(action==14){ // R3 / F: ghim hoặc bỏ yêu thích app đang chọn (v1.4.0)
    if(page_!=1){setToast("Mở tab Ứng dụng để ghim yêu thích");return;}
    if(cursor_>=0&&cursor_<(int)apps.size()){std::string id=apps[cursor_].id;bool v=!apps[cursor_].fav;manager.updateMeta(id,[&](Meta&m){m.fav=v;});followId_=id;lastScan_=0;setToast(v?"★ Đã ghim yêu thích":"Đã bỏ yêu thích");}
    return;}
  if(birdFocus_){ // chim AThu ở header đang được chọn: A mở chat, Xuống/B thả ra
    if(action==5||action==13){openChat();return;}
    if(action==2||action==6||action==1){birdFocus_=false;return;}
    return;
  }
  if(action==1&&birdAtTop()){birdFocus_=true;return;}                                   // Lên ở hàng trên cùng -> chọn chim
  if(action==13&&(page_==0||page_==2||page_==4||page_==5)){openChat();return;}          // SELECT mở nhanh chat
  if(page_==0&&dashAuto()){ // chế độ ô tự động (dòng 'auto' trong dashboard.layout): cuộn Dashboard + chọn thẻ app
    const int n=(int)dashTiles_.size();
    if(dashCur_>=0){
      if(n==0)dashCur_=-1;
      else{
        if(action==1){if(dashCur_>=3)dashCur_-=3;else dashCur_=-1;dashFollow();return;}
        if(action==2){if(dashCur_+3<n)dashCur_+=3;else if(dashCur_/3<(n-1)/3)dashCur_=n-1;dashFollow();return;}
        if(action==3){if(dashCur_>0)--dashCur_;dashFollow();return;}
        if(action==4){if(dashCur_+1<n)++dashCur_;dashFollow();return;}
        if(action==5){const DashTile&t=dashTiles_[dashCur_];if(t.guard){openGuardReport();return;}std::string msg;launchPid_=t.relax?manager.launchBuiltin(t.app,msg):manager.launch(t.app,msg);setToast(msg);return;}
        if(action==6){dashCur_=-1;dashScroll_=0;return;}
      }
    }
    if(action==2&&!dashTiles_.empty()&&936-dashScroll_<=620){dashCur_=0;dashFollow();return;} // kéo xuống tới khu widget app thì vào chọn
    if(action==1||action==2){dashScroll_=std::clamp(dashScroll_+(action==2?90:-90),0,dashLimit());return;}  // Lên/Xuống: cuộn Dashboard
  }
  if(page_==0&&(action==3||action==4)&&dashHasMusic()){readNowPlaying();if(nowAvail_)sendMusicCmd(action==3?"prev":"next");else setToast("Nghe nhạc chưa phát bài nào");return;} // Trái/Phải: bài trước/sau
  if(page_==0&&action==7){readNowPlaying();if(nowAvail_)sendMusicCmd("toggle");else setToast("Nghe nhạc chưa phát bài nào");return;} // X: phát/dừng (widget)
  if(page_==0&&action==5){if(dashHasMusic())playFromDash(manager);else openMusic(manager);return;}                                  // A: phát/dừng nhạc ngay trên Dashboard (v1.8.0, không vào app)
  if(page_==3&&settingsAction(action,manager))return;
  if(action==6){if(page_!=0){page_=0;cursor_=0;dashScroll_=0;dashShown_=0;dashCur_=-1;}else{close();}return;}
  int count=page_==5?(int)relaxItems_.size():page_==1||page_==2?(int)apps.size():page_==3?1:page_==4?(int)toolRows().size():4;if(count<1)count=1;
  if(((page_==1&&grid_)||page_==5)&&action>=1&&action<=4){int cols=page_==5?3:gridCols();if(action==1)cursor_=std::max(0,cursor_-cols);else if(action==2)cursor_=std::min(count-1,cursor_+cols);else if(action==3&&cursor_>0)--cursor_;else if(action==4&&cursor_+1<count)++cursor_;return;}
  if(action==1){cursor_=std::max(0,cursor_-1);return;}
  if(action==2){cursor_=std::min(count-1,cursor_+1);return;}
  if(page_==1&&action==13&&cursor_<(int)apps.size()){std::string msg;manager.toggleHidden(apps[cursor_],msg);setToast(msg);lastScan_=0;return;}
  if(page_==1&&action==7){menu_=true;menuCursor_=0;return;}
  if(page_==1&&action==8){selMode_=true;sel_.clear();setToast("Chế độ chọn nhiều: A chọn, X tất cả, SELECT áp dụng");return;}
  if(page_==0&&action==8){startWifiJob("toggle");return;}
  if((action==8||action==9)&&(page_==1||page_==3)){zoom_=std::clamp(zoom_+(action==8?1:-1),-2,3);saveSettings();setToast("Cỡ hiển thị: "+zoomLabel());return;}
  if(action!=5)return;
  if(page_==5){if(cursor_>=0&&cursor_<(int)relaxItems_.size()){std::string msg;launchPid_=manager.launchBuiltin(relaxItems_[cursor_],msg);setToast(msg);}return;}
  if(page_==1){if(cursor_<(int)apps.size()){std::string msg;launchPid_=manager.launch(apps[cursor_],msg);setToast(msg);}return;}
  if(page_==2){if(cursor_<(int)apps.size()){report_=manager.diagnose(apps[cursor_]);detail_=true;detailKind_=0;reportScroll_=0;}return;}
  if(page_==4){toolAction(cursor_);return;}
}
// ---- Vòng sáng chạy quanh khung (v1.2.8) ----
// Vòng sáng đi ĐÚNG theo đường viền bo góc của panel (cùng bán kính với panel(): rad * Bo góc / 100),
// nên khi chọn Cài đặt → Bo góc = Vuông/Vừa/Tròn thì vòng sáng đổi theo.
namespace {
struct RingPt{double x,y,nx,ny;};
struct RRect{ // hình chữ nhật bo góc, tham số hóa theo chiều dài chu vi (px), đi theo chiều kim đồng hồ
  double x,y,w,h,r,len[8],per;
  RRect(const SDL_Rect&q,double rad){x=q.x;y=q.y;w=q.w-1;h=q.h-1;r=std::clamp(rad,0.0,std::min(w,h)/2);
    double lw=w-2*r,lh=h-2*r,arc=1.5707963267948966*r;
    len[0]=lw;len[1]=arc;len[2]=lh;len[3]=arc;len[4]=lw;len[5]=arc;len[6]=lh;len[7]=arc;per=0;for(double v:len)per+=v;if(per<1)per=1;}
  // đoạn s (0 trên,1 góc phải-trên,2 phải,3 góc phải-dưới,4 dưới,5 góc trái-dưới,6 trái,7 góc trái-trên), d tính từ đầu đoạn
  RingPt seg(int s,double d)const{
    const double H=1.5707963267948966;RingPt p{0,0,0,0};double a=0,cx=0,cy=0;
    switch(s){
      case 0:p.x=x+r+d;p.y=y;p.ny=-1;return p;
      case 2:p.x=x+w;p.y=y+r+d;p.nx=1;return p;
      case 4:p.x=x+w-r-d;p.y=y+h;p.ny=1;return p;
      case 6:p.x=x;p.y=y+h-r-d;p.nx=-1;return p;
      case 1:cx=x+w-r;cy=y+r;a=-H;break;
      case 3:cx=x+w-r;cy=y+h-r;a=0;break;
      case 5:cx=x+r;cy=y+h-r;a=H;break;
      default:cx=x+r;cy=y+r;a=2*H;break;}
    if(r>0)a+=d/r;p.nx=std::cos(a);p.ny=std::sin(a);p.x=cx+r*p.nx;p.y=cy+r*p.ny;return p;}
  RingPt at(double D)const{D=std::fmod(D,per);if(D<0)D+=per;int s=0;while(s<7&&D>=len[s]){D-=len[s];++s;}return seg(s,std::min(D,len[s]));}
};
double ringHash(double a){double v=std::sin(a*12.9898)*43758.5453;return v-std::floor(v);}
double ringFrac(double v){return v-std::floor(v);}
SDL_Color ringMix(SDL_Color a,SDL_Color b,double t){t=std::clamp(t,0.0,1.0);return SDL_Color{(Uint8)(a.r+(b.r-a.r)*t),(Uint8)(a.g+(b.g-a.g)*t),(Uint8)(a.b+(b.b-a.b)*t),255};}
SDL_Color ringHsv(double h,double s,double v){h=h-std::floor(h);int i=(int)(h*6);double f=h*6-i,p=v*(1-s),q=v*(1-f*s),t=v*(1-(1-f)*s),r=v,g=t,b=p;
  switch(i%6){case 0:r=v;g=t;b=p;break;case 1:r=q;g=v;b=p;break;case 2:r=p;g=v;b=t;break;case 3:r=p;g=q;b=v;break;case 4:r=t;g=p;b=v;break;default:r=v;g=p;b=q;}
  return SDL_Color{(Uint8)(r*255),(Uint8)(g*255),(Uint8)(b*255),255};}
struct RingPal{SDL_Color hot,mid,cold;};
SDL_Color ringTri(const RingPal&p,double t){t=std::clamp(t,0.0,1.0);return t<0.5?ringMix(p.cold,p.mid,t*2):ringMix(p.mid,p.hot,(t-0.5)*2);}
}
void UI::drawRing(SDL_Rect r,int rad,int style,int seed,double scale,bool active){
  if(!renderer_||style<=0||r.w<10||r.h<10)return;
  static const double spd[5]={0.3,0.6,1.0,1.6,2.4},brt[4]={0.45,0.7,1.0,1.0},thk[3]={0.7,1.0,1.5},halo[3]={0.0,1.0,1.9};
  const int bi=std::clamp(ringBright_,0,3);const bool vivid=bi==3;           // Rực rỡ: cộng sáng + lõi trắng nóng + đốm to hơn
  const double sgn=ringDir_?-1.0:1.0,TK=thk[std::clamp(ringThick_,0,2)],H=halo[std::clamp(ringHalo_,0,2)];
  const double T=SDL_GetTicks()*spd[std::clamp(ringSpeed_,0,4)]*sgn;           // T âm = chạy ngược chiều
  const double B=brt[bi]*(active?1.0:0.6);
  // bán kính bo thật của panel (cùng công thức với UI::panel)
  int er=rad*TH.radiusPct/100;er=std::clamp(er,0,std::min(r.w/2,r.h/2));
  const RRect rr(r,er);const double per=rr.per;
  const int sz=std::max(2,(int)std::lround(4*scale*TK));const int lineT=std::max(1,(int)std::lround(1.4*scale*TK));
  // bảng màu: mặc định theo kiểu, hoặc theo màu nhấn, hoặc màu cố định đã chọn
  const SDL_Color W{255,255,255,255},ac=TH.accent;RingPal pal;
  if(ringColor_>=1){SDL_Color C=ringColor_==1?ac:kRingColorRgb[std::clamp(ringColor_,2,10)];pal={ringMix(C,W,0.65),C,ringMix(C,SDL_Color{0,0,0,255},0.45)};}
  else switch(style){
    case 2:pal={{255,225,90,255},{255,120,20,255},{200,30,10,255}};break;
    case 3:pal={{235,252,255,255},{110,200,255,255},{70,160,240,255}};break;
    case 4:pal={W,{130,235,255,255},{35,120,255,255}};break;
    case 6:pal={W,{120,210,255,255},{70,150,255,255}};break;
    case 10:pal={{130,255,190,255},{70,200,255,255},{160,100,255,255}};break;
    default:pal={W,ac,ringMix(ac,SDL_Color{0,0,0,255},0.35)};}
  const bool addBlend=vivid&&modeIdx_!=2; // chế độ nền sáng: không cộng sáng (sẽ cháy trắng)
  SDL_SetRenderDrawBlendMode(renderer_,addBlend?SDL_BLENDMODE_ADD:SDL_BLENDMODE_BLEND);
  auto fill=[&](double cx,double cy,int s,SDL_Color c,double a){int al=(int)std::clamp(a*255.0,0.0,255.0);if(al<4)return;
    SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,(Uint8)al);SDL_Rect q{(int)std::lround(cx)-s/2,(int)std::lround(cy)-s/2,s,s};SDL_RenderFillRect(renderer_,&q);};
  if(!glowTex_){ // quầng sáng tròn mềm 32x32 (tạo một lần)
    glowTex_=SDL_CreateTexture(renderer_,SDL_PIXELFORMAT_ARGB8888,SDL_TEXTUREACCESS_STATIC,32,32);
    if(glowTex_){Uint32 px[32*32];for(int y=0;y<32;y++)for(int x=0;x<32;x++){double dx=(x-15.5)/16.0,dy=(y-15.5)/16.0,d=std::sqrt(dx*dx+dy*dy);double a=d>=1?0:(1-d)*(1-d);px[y*32+x]=((Uint32)std::lround(a*255)<<24)|0x00FFFFFFu;}
      SDL_UpdateTexture(glowTex_,nullptr,px,32*4);}}
  auto glow=[&](double cx,double cy,int s,SDL_Color c,double a){if(!glowTex_)return;int al=(int)std::clamp(a*255.0,0.0,255.0);if(al<3)return;
    SDL_SetTextureBlendMode(glowTex_,addBlend?SDL_BLENDMODE_ADD:SDL_BLENDMODE_BLEND);SDL_SetTextureColorMod(glowTex_,c.r,c.g,c.b);SDL_SetTextureAlphaMod(glowTex_,(Uint8)al);
    SDL_Rect q{(int)std::lround(cx)-s/2,(int)std::lround(cy)-s/2,s,s};SDL_RenderCopy(renderer_,glowTex_,nullptr,&q);};
  auto dot=[&](double cx,double cy,int s,SDL_Color c,double a,bool hl=true){double aa=a*B;if(aa*255.0<6)return;
    if(vivid)s=(int)std::lround(s*1.25);
    if(hl&&H>0)glow(cx,cy,s*5+6,c,aa*0.55*H); // tỏa sáng: quầng tròn mềm
    fill(cx,cy,s,c,aa);
    if(vivid)fill(cx,cy,std::max(1,s/2),ringMix(c,W,0.7),aa);};                 // lõi nóng
  auto pass=[&](double off,int th,SDL_Color c,double a){int al=(int)std::clamp(a*B*255.0,0.0,255.0);if(al<4)return;
    SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,(Uint8)al);std::vector<SDL_Point> pts;
    for(int l=0;l<th;l++){double oo=off+l-(th-1)/2.0;pts.clear();
      for(int sg=0;sg<8;sg++){double L=rr.len[sg];if((sg&1)&&rr.r<0.5)continue;int n=std::max(1,(int)std::ceil(L/3.0));
        for(int k=0;k<=n;k++){RingPt p=rr.seg(sg,L*k/n);pts.push_back(SDL_Point{(int)std::lround(p.x+p.nx*oo),(int)std::lround(p.y+p.ny*oo)});}}
      pts.push_back(pts.front());SDL_RenderDrawLines(renderer_,pts.data(),(int)pts.size());}};
  auto outline=[&](double off,int th,SDL_Color c,double a,bool hl){pass(off,th,c,a);
    if(hl&&H>0)for(int k=1;k<=3;k++)pass(off+th/2.0+k*2.0*std::max(0.6,scale),1,c,a*0.22*H/k);};
  switch(style){
    case 1:{ // ánh sáng chạy: 2 đốm sáng có đuôi
      outline(0,lineT,pal.mid,0.3,false);
      for(int h=0;h<2;h++){double head=ringFrac(T*0.0005+seed*0.07+h*0.5)*per;const int tail=18;const double gap=6*scale+1;
        for(int k=0;k<tail;k++){RingPt p=rr.at(head-sgn*k*gap);double f=(double)(tail-k)/tail;
          dot(p.x,p.y,k==0?sz+2:sz,k<3?pal.hot:pal.mid,f);}}
      break;}
    case 2:{ // lửa cháy: ngọn lửa mọc ra ngoài theo pháp tuyến, chạy theo hướng đã chọn
      outline(0,lineT,pal.mid,0.35,false);
      const double stepd=std::max(5.0,9*scale);const int cnt=std::max(8,(int)(per/stepd));
      for(int i=0;i<cnt;i++){RingPt p=rr.at(per*i/cnt);
        double n=0.55+0.45*std::sin(T/150.0+i*1.7)*std::sin(T/260.0-i*0.6+seed);double L=(5+13*n)*scale*(0.8+0.3*TK);
        for(double k=0;k<L;k+=sz+1){double t=k/L;SDL_Color c=ringTri(pal,1.0-t);
          double sway=std::sin(T/200.0+i*0.8+k*0.35)*1.6*scale*t;
          dot(p.x+p.nx*k-p.ny*sway,p.y+p.ny*k+p.nx*sway,std::max(2,(int)(sz*(1.1-0.5*t))),c,0.95*(1-0.85*t));}}
      break;}
    case 3:{ // băng giá: gai băng + lấp lánh
      outline(0,lineT,pal.mid,0.55,false);
      const double stepd=std::max(5.0,9*scale);const int cnt=std::max(8,(int)(per/stepd));
      for(int i=0;i<cnt;i++){RingPt p=rr.at(per*i/cnt);double Lh=(3+11*ringHash(i*1.31+seed))*scale;
        for(double k=0;k<Lh;k+=2.5){double t=k/Lh;dot(p.x+p.nx*k,p.y+p.ny*k,std::max(2,(int)(sz*(1.2-t))),ringMix(pal.hot,pal.mid,t),0.9-0.45*t);}}
      for(int s=0;s<7;s++){RingPt p=rr.at(ringFrac(T*0.00012+s*0.143+seed*0.03)*per);
        double a=0.5+0.5*std::sin(T/130.0+s*2.1);int L=(int)(7*scale*TK)+3;double cx=p.x+p.nx*3,cy=p.y+p.ny*3;
        for(int q=-L/2;q<=L/2;q++){dot(cx+q,cy,2,pal.hot,a*0.7,false);dot(cx,cy+q,2,pal.hot,a*0.7,false);}}
      break;}
    case 4:{ // nước chảy: sóng có bọt sáng
      const double stepd=std::max(3.0,5*scale);const int cnt=std::max(12,(int)(per/stepd));
      for(int i=0;i<cnt;i++){double d=per*i/cnt;RingPt p=rr.at(d);
        double w=std::sin(d*0.045-T/260.0)*5*scale+std::sin(d*0.11+T/410.0)*2*scale;double m=0.5+0.5*std::sin(d*0.03-T/500.0);
        double o=4*scale+w;dot(p.x+p.nx*o,p.y+p.ny*o,sz+1,ringMix(pal.cold,pal.mid,m),0.8);
        dot(p.x+p.nx*o*0.4,p.y+p.ny*o*0.4,sz,pal.cold,0.4,false);
        if(w>5.2*scale)dot(p.x+p.nx*(o+2),p.y+p.ny*(o+2),2,pal.hot,0.85,false);}
      break;}
    case 5:{ // cầu vồng chạy vòng quanh (chọn màu cố định → dải sáng tối của màu đó)
      const double stepd=std::max(3.0,5*scale);const int cnt=std::max(12,(int)(per/stepd));
      for(int i=0;i<cnt;i++){double d=per*i/cnt;RingPt p=rr.at(d);
        SDL_Color c=ringColor_>=1?ringTri(pal,0.5+0.5*std::sin(d/per*12.566+T*0.002)):ringHsv(d/per*2.0+T*0.0004,0.85,1.0);
        dot(p.x+p.nx,p.y+p.ny,sz+3,c,0.3,false);dot(p.x,p.y,sz,c,0.95);}
      break;}
    case 6:{ // tia điện giật quanh khung
      outline(0,lineT,pal.mid,0.35,false);
      const long bucket=(long)(std::fabs(T)/70.0);const int bolts=scale<0.7?2:5;const double stepd=std::max(5.0,9*scale);
      for(int s=0;s<bolts;s++){double d0=ringHash(bucket*3.1+s*7.7+seed)*per;
        for(int j=0;j<10;j++){RingPt p=rr.at(d0+j*stepd);double o=(1+ringHash(bucket*1.7+s*5.3+j*3.3)*13)*scale;
          double px=p.x+p.nx*o,py=p.y+p.ny*o;dot(px,py,sz+3,pal.mid,0.25,false);dot(px,py,std::max(2,sz-1),pal.hot,0.95);}}
      break;}
    case 7:{ // neon thở: nhiều lớp viền mờ dần ra ngoài, nhịp sáng-tối
      double pulse=0.45+0.55*(0.5+0.5*std::sin(std::fabs(T)/450.0));SDL_Color c=ringMix(pal.mid,pal.hot,0.5*(0.5+0.5*std::sin(std::fabs(T)/900.0)));
      const int K=std::max(2,(int)std::lround(4*TK*std::max(0.6,scale)));
      for(int k=0;k<K;k++)outline(k,1,c,pulse*(1.0-k*0.7/K),k==0);
      break;}
    case 8:{ // sao chổi: 1 đầu sáng + đuôi dài thon dần
      outline(0,lineT,pal.mid,0.18,false);
      double head=ringFrac(T*0.00045+seed*0.11)*per;const int tail=80;const double gap=2.6*scale+1;
      for(int k=tail-1;k>=0;k--){RingPt p=rr.at(head-sgn*k*gap);double f=(double)k/tail;
        SDL_Color c=k<4?pal.hot:ringTri(pal,1.0-f);int s=std::max(2,(int)std::lround(sz*(1.25-0.95*f)));
        dot(p.x,p.y,k==0?sz+3:s,c,std::pow(1.0-f,1.4),k<6);}
      break;}
    case 9:{ // đèn LED chạy: dãy bóng cách đều, cứ 4 bóng sáng 1 bóng, chạy dọc viền
      const double want=std::max(8.0,14*scale);const int n=std::max(8,(int)std::lround(per/want));const long ph=(long)std::floor(T*0.010);
      for(int i=0;i<n;i++){RingPt p=rr.at(per*i/n);int m=(int)(((i+ph)%4+4)%4);
        if(m==0)dot(p.x,p.y,sz+1,pal.hot,1.0);else if(m==1)dot(p.x,p.y,sz+1,pal.mid,0.6,false);else dot(p.x,p.y,sz,pal.cold,0.22,false);}
      break;}
    case 10:{ // cực quang: dải màu mềm trôi quanh khung
      const int layers=3+(int)(H*1.5);const int cnt=std::max(20,(int)(per/4.0));
      for(int i=0;i<cnt;i++){double d=per*i/cnt;RingPt p=rr.at(d);
        double t=0.5+0.5*std::sin(d*0.018-T/650.0),inten=0.35+0.65*(0.5+0.5*std::sin(d*0.041+T/1100.0));SDL_Color c=ringTri(pal,t);
        for(int k=0;k<layers;k++){double o=k*2.3*std::max(0.6,scale)*TK;dot(p.x+p.nx*o,p.y+p.ny*o,std::max(2,sz-(k>1?1:0)),c,inten*(1.0-(double)k/(layers+1)),false);}}
      break;}
    default:{ // 11: viền sáng tĩnh, không chuyển động
      outline(0,std::max(2,(int)std::lround(3*scale*TK)),pal.mid,0.95,true);
      outline(0,1,pal.hot,0.6,false);
      break;}
  }
  SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);
}
// Vòng sáng quanh tab: theo kiểu đã chọn (thu nhỏ); tab đang chọn sáng rõ hơn.
void UI::drawTabGlow(SDL_Rect r,bool active,int idx){
  if(!ringTabs_||ringStyle_<=0)return;
  drawRing(r,12,ringStyle_,idx*13+1,0.55,active);
}
// Hộp trạng thái OTA: hiện suốt lúc kiểm tra/tải/cài; có thanh % khi tải; lỗi hoặc thiếu dữ liệu thì báo rõ và giữ đến khi bấm A/B.
void UI::drawOtaModal(){
  if(!otaModal_||!renderer_)return;
  SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);
  panel({0,0,1024,768},0,SDL_Color{0,0,0,170});
  SDL_Rect box{192,222,640,300};panel(box,22,TH.modal);
  if(ringDialogs_&&ringStyle_>0)drawRing(box,22,ringStyle_,11,0.8,true);
  SDL_Color tc=TH.accent;std::string title="CẬP NHẬT ONE ALL (OTA)";
  if(otaDone_){tc=otaExit_==0?TH.good:(otaExit_==2?TH.info:(otaExit_==3?TH.warn:TH.bad));
    title=otaExit_==0?"CẬP NHẬT THÀNH CÔNG":(otaExit_==2?"ĐÃ LÀ BẢN MỚI NHẤT":(otaExit_==3?"CHƯA CÓ NGUỒN CẬP NHẬT":"CẬP NHẬT CHƯA XONG / BỊ LỖI"));}
  text(title,box.x+28,box.y+22,tc,23);
  std::string msg=otaDone_?otaFinal_:otaText_;
  // ngắt dòng thô theo ~62 ký tự, tối đa 4 dòng (không cắt giữa ký tự UTF-8)
  size_t pos=0;for(int ln=0;ln<4&&pos<msg.size();ln++){size_t n=std::min<size_t>(62,msg.size()-pos);if(pos+n<msg.size()){size_t sp=msg.rfind(' ',pos+n);if(sp!=std::string::npos&&sp>pos)n=sp-pos;else while(n>0&&(static_cast<unsigned char>(msg[pos+n])&0xC0)==0x80)--n;}
    text(msg.substr(pos,n),box.x+28,box.y+68+ln*28,otaDone_?TH.textHi:TH.text,17);pos+=n;while(pos<msg.size()&&msg[pos]==' ')++pos;}
  // thanh tiến trình
  SDL_Rect bar{box.x+28,box.y+196,box.w-56,26};panel(bar,13,TH.track);
  if(otaPct_>=0||otaDone_){int pct=std::clamp(otaPct_,0,100);if(otaDone_&&otaExit_!=0)pct=std::max(0,otaPct_);
    int w=(bar.w*pct)/100;if(w>0){SDL_Rect f{bar.x,bar.y,std::max(w,26),bar.h};panel(f,13,otaDone_?(otaExit_==0?TH.good:TH.bad):TH.accent);}
    std::string ps=std::to_string(pct)+"%";text(ps,bar.x+bar.w/2-textWidth(ps,16)/2,bar.y+4,TH.textHi,16);
  }else{ // chưa biết % (đang kiểm tra/giải nén/cài): đoạn sáng chạy qua lại
    int seg=140;double ph=std::fmod((SDL_GetTicks()-otaStart_)/900.0,2.0);if(ph>1.0)ph=2.0-ph;
    SDL_Rect f{bar.x+(int)((bar.w-seg)*ph),bar.y,seg,bar.h};panel(f,13,TH.accent);
  }
  text(otaDone_?"A / B: đóng":"Đang xử lý — vui lòng đợi, chưa thao tác được...",box.x+28,box.y+250,otaDone_?TH.muted:TH.warn,16);
}
void UI::renderPage(AppManager&,const std::vector<AppEntry>&apps,const SystemSnapshot&s){
  iconLoads_=0;cards_.clear();
  SDL_SetRenderDrawColor(renderer_,TH.bg.r,TH.bg.g,TH.bg.b,255);SDL_RenderClear(renderer_);
  if(bgTex_){SDL_Rect full{0,0,1024,768};SDL_RenderCopy(renderer_,bgTex_,nullptr,&full);} // ảnh nền (v1.3.0), nằm dưới khung chính
  panel({22,18,980,732},22,winColor());
  panel({42,32,940,62},16,TH.card2);{std::string ttl=std::string("ATHU  ·  ONE ALL  ·  v")+ONEALL_VERSION;text(ttl,62,49,TH.accent,22);
    if(!otaAvail_.empty()){int cx=62+textWidth(ttl,22)+24;drawBadge(cx,63,6);text("Có bản mới v"+otaAvail_,cx+14,53,TH.warn,16);}}
  drawBirdHeader();
  text(s.timeText,892,52,TH.text,17);drawWifiBar(834,77,s);drawBattery(816,64,s);
  const char* tabs[]={"Dashboard","Ứng dụng","Chẩn đoán","Cài đặt","Công cụ","Thư giãn"};for(int i=0;i<6;i++){SDL_Rect r{44+i*157,112,141,48};panel(r,24,page_==i?TH.tabOn:TH.card);drawTabGlow(r,page_==i,i);text(tabs[i],r.x+10,r.y+13,page_==i?TH.accent:TH.text,19);if((i==1&&!appUpd_.empty())||(i==3&&!otaAvail_.empty()))drawBadge(r.x+r.w-16,r.y+15,6);}
  if(page_==0){
    std::uint64_t total=s.memTotalKb*1024,avail=s.memAvailableKb*1024,used=total>avail?total-avail:0;unsigned mPct=total?(unsigned)std::min<std::uint64_t>(100,used*100/total):0;
    const bool dashAu=dashAuto();int dashSo=0;
    if(dashAu){ // chế độ ô tự động: thẻ nhạc lớn (y=180, cao 268) -> thẻ hệ thống (lùi 282px) -> thẻ mọi app, cuộn được
      dashScroll_=std::min(dashScroll_,dashLimit());
      dashShown_+=(dashScroll_-dashShown_)*0.35;if(std::fabs(dashScroll_-dashShown_)<0.5)dashShown_=dashScroll_;
      dashSo=(int)std::lround(dashShown_);
      SDL_Rect clip{40,168,944,510};SDL_RenderSetClipRect(renderer_,&clip);
      dyOff_=-dashSo;if(dashCur_<0&&!birdFocus_)panel({44,176,924,276},24,TH.selStrong);   // v1.8.0: thẻ nhạc nhận focus D-pad (vòng sáng) khi chưa chọn thẻ app
      drawMusicCard(SDL_Rect{48,180,916,268});
      dyOff_=-dashSo+282;
    }
    auto card=[&](SDL_Rect r,const std::string&title){panel(r,18,TH.card);text(title,r.x+22,r.y+17,TH.text2,17);};
    card({48,180,450,205},"BỘ NHỚ RAM");text(total?SystemMonitor::formatMiB(used)+" / "+SystemMonitor::formatMiB(total):"Không đọc được /proc/meminfo",72,216,TH.textHi,25);text("Khả dụng  "+SystemMonitor::formatMiB(avail)+"     Đang dùng ~"+std::to_string(mPct)+"%",72,258,TH.text2,17);panel({72,302,400,16},8,TH.track);panel({72,302,std::max(4,(int)(400*mPct/100)),16},8,mPct>88?TH.bad:TH.bar);text("MemAvailable, không phải MemFree",72,337,TH.muted,15);
    card({518,180,450,205},"NHIỆT ĐỘ · PIN · WI-FI");if(s.temperatureAvailable){SDL_Color tc=s.temperatureC>=80?TH.bad:s.temperatureC>=70?TH.warn:TH.good;text(std::to_string((int)std::round(s.temperatureC))+" °C",542,218,tc,38);text(s.temperatureC>=80?"Nóng — dừng tác vụ nặng và kiểm tra tản nhiệt":s.temperatureC>=70?"Ấm — theo dõi khi chơi game":"Trong ngưỡng đọc được",542,276,TH.text2,16);}else{text("N/A",542,223,TH.text,36);text("Firmware không cung cấp thermal sysfs đọc được",542,284,TH.muted,15);}
    {std::string bt=s.batteryPct>=0?"Pin "+std::to_string(s.batteryPct)+"%"+(s.batteryStatus.empty()?"":"  ("+(s.batteryStatus=="Charging"?std::string("đang sạc"):s.batteryStatus=="Full"?std::string("đầy"):s.batteryStatus=="Discharging"?std::string("đang dùng"):s.batteryStatus)+")"):std::string("Pin: firmware không báo");
     SDL_Color bc=s.batteryPct>=0&&s.batteryPct<=15&&s.batteryStatus!="Charging"?TH.bad:TH.text;text(bt,542,304,bc,18);
     std::string wt=wifiPid_>0?std::string(wifiTurningOff_?"Wi-Fi: đang tắt...":"Wi-Fi: đang bật...")+" (chờ kết quả)":s.wifiText;
     SDL_Color wc=wifiPid_>0?TH.warn:s.wifiState==kWifiConnected?TH.good:(s.wifiState==kWifiOnNoLink||s.wifiState==kWifiOnNoIp||s.wifiState==kWifiUnknown)?TH.warn:TH.text2;
     text(wt,542,332,wc,16);text("Y  Bật/Tắt Wi-Fi",542,354,TH.muted,14);}
    card({48,408,450,205},"LƯU TRỮ  "+s.storagePath);if(s.storageAvailable){auto usedS=s.storageTotalBytes-s.storageAvailableBytes;unsigned sp=s.storageTotalBytes?(unsigned)std::min<std::uint64_t>(100,usedS*100/s.storageTotalBytes):0;text(SystemMonitor::formatBytes(s.storageAvailableBytes)+" trống",72,444,TH.textHi,27);text("Đã dùng "+SystemMonitor::formatBytes(usedS)+" / "+SystemMonitor::formatBytes(s.storageTotalBytes),72,488,TH.text2,16);panel({72,531,400,16},8,TH.track);panel({72,531,std::max(4,(int)(400*sp/100)),16},8,sp>90?TH.bad:TH.info);text("Dung lượng filesystem, không phải dung lượng ảo",72,565,TH.muted,15);}else{text("Không đọc được mountpoint",72,454,TH.textHi,20);text("Thử kiểm tra /mnt/SDCARD hoặc quyền truy cập",72,497,TH.muted,15);}
    card({518,408,450,205},"RAM ẢO (SWAP)");
    if(swapPid_>0){text("Đang áp dụng...",542,445,TH.warn,22);text("Vui lòng đợi, không tắt máy.",542,484,TH.text2,16);}
    else if(s.swapActive){text("Đang bật: "+s.swapBackend+"  "+SystemMonitor::formatBytes(s.swapTotalKb*1024),542,445,TH.good,21);text("Đã dùng "+SystemMonitor::formatBytes(s.swapUsedKb*1024)+" / "+SystemMonitor::formatBytes(s.swapTotalKb*1024),542,484,TH.text,16);if(s.zramAvailable&&s.zramOriginalBytes)text("ZRAM: gốc "+SystemMonitor::formatBytes(s.zramOriginalBytes)+" → nén "+SystemMonitor::formatBytes(s.zramCompressedBytes),542,512,TH.text2,15);else text("Nguồn: "+shortName(s.swapFile,36),542,512,TH.text2,15);}
    else{text("Đang tắt",542,445,TH.text,21);text("Cài đặt > chọn mức RAM ảo để bật.",542,484,TH.text2,16);text(s.zramAvailable?"Kernel có ZRAM.":"Kernel không thấy ZRAM; sẽ dùng file swap.",542,514,TH.muted,15);}
    text(s.governor.empty()?"Governor: không đọc được":"Governor: "+s.governor,542,566,TH.muted,15);
    if(dashAu){
      dyOff_=-dashSo;drawDashTiles();
      dyOff_=0;SDL_RenderSetClipRect(renderer_,nullptr);
      const int vh=510,ch=vh+dashLimit();panel({976,180,5,490},3,TH.track);int th=std::max(40,490*vh/ch);int ty=180+(int)((490-th)*dashShown_/std::max(1,dashLimit()));panel({976,ty,5,th},3,TH.accent); // thanh cuộn
    }else drawDashWidgets(apps);
  }else if(page_==1){
    if(selMode_)text("CHỌN NHIỀU  ·  đã chọn "+std::to_string(sel_.size())+"/"+std::to_string(apps.size())+"  ·  A chọn  ·  X tất cả  ·  SELECT áp dụng  ·  B thoát",56,174,TH.warn,16);else {static const char* gn[]={"Tất cả","★ Yêu thích","Game","Công cụ","Fix","Khác"};text("Ứng dụng: "+std::to_string(apps.size())+"  ·  Nhóm: "+gn[groupFilter_]+(search_.empty()?std::string():"  ·  Tìm: \""+shortName(search_,16)+"\"")+"  ·  A mở  ·  X tùy chọn",56,174,TH.text2,16);}
    int base=194;if(grid_){const ZoomLv&Z=zoomLv(zoom_);int cols=Z.cols;int visible=cols*3;int cardW=(916-(cols-1)*12)/cols;int start=std::min(scroll_,std::max(0,(int)apps.size()-visible));int shown=0;
      for(int i=start;i<(int)apps.size()&&shown<visible;i++,shown++){int col=shown%cols,row=shown/cols;SDL_Rect r{50+col*(cardW+12),base+row*145,cardW,128};cards_.push_back({apps[i].path,r});panel(r,16,i==cursor_?TH.sel:TH.card);
        const int tS=Z.title,sS=Z.sub,S=Z.icon;int ix=r.x+r.w-S-12;drawIcon(apps[i],ix,r.y+(r.h-S)/2,S,i==cursor_);
        const bool upd=appUpd_.count(apps[i].id)>0;if(upd)drawBadge(ix+S-3,r.y+(r.h-S)/2+3,cols==2?9:8);
        if(gameHasErr(apps[i]))drawBadge(r.x+18,r.y+18,cols==2?9:8);   // v1.8.8: chấm đỏ: game này có lỗi (chim báo)
        const int h1=(int)(tS*1.3),h2=(int)(sS*1.3),blockH=h1+6+h2+4+h2;const int ty=r.y+std::max(6,(r.h-blockH)/2),sy=ty+h1+6,hy=sy+h2+4;
        const int bx=r.x+12,tx=bx+textWidthPx("[ ]",sS)+8;
        textPx(selMode_?(sel_.count(apps[i].id)?"[x]":"[ ]"):(i==cursor_?"●":"○"),bx,ty+(h1-h2)/2,i==cursor_?TH.accent:TH.muted,sS);
        textPx(fitPx((apps[i].fav?"★ ":"")+apps[i].name,ix-tx-8,tS),tx,ty,TH.text,tS);
        const std::string st=std::string(upd?"Có bản mới · ":"")+std::string(apps[i].hidden?"Đã ẩn":"Đang hiện")+(apps[i].prot?" · Bảo vệ":"")+(apps[i].group.empty()?std::string():" · "+apps[i].group);
        textPx(fitPx(st,ix-bx-8,sS),bx,sy,upd?TH.warn:(apps[i].hidden?TH.good:TH.text2),sS);
        textPx("A  Mở",bx,hy,TH.muted,sS);}}
    else{const ZoomLv&Z=zoomLv(zoom_);int rowH=Z.rowH;int visible=std::max(1,466/rowH);int start=std::min(scroll_,std::max(0,(int)apps.size()-visible));
      for(int i=start;i<(int)apps.size()&&i<start+visible;i++){SDL_Rect r{52,base+(i-start)*rowH,916,rowH-8};cards_.push_back({apps[i].path,r});panel(r,12,i==cursor_?TH.sel:TH.card);
        const int fs=Z.fs,sm=Z.small;int S=rowH-16;const int mw=textWidthPx("[x]",fs)+4;const int ixx=r.x+12+mw;
        drawIcon(apps[i],ixx,r.y+(rowH-8-S)/2,S,i==cursor_);const bool upd=appUpd_.count(apps[i].id)>0;if(upd)drawBadge(ixx+S-2,r.y+(rowH-8-S)/2+3,zoom_<=-1?6:7);
        if(gameHasErr(apps[i]))drawBadge(r.x+r.w-20,r.y+rowH/2,zoom_<=-1?6:7);   // v1.8.8: chấm đỏ: game này có lỗi
        const int ty=r.y+std::max(2,(rowH-8-(int)(fs*1.3))/2),sy=r.y+std::max(2,(rowH-8-(int)(sm*1.3))/2);
        textPx(selMode_?(sel_.count(apps[i].id)?"[x]":"[ ]"):(i==cursor_?"›":"·"),r.x+12,ty,i==cursor_?TH.accent:TH.muted,fs);
        const int nx=ixx+S+12;const int nMax=(upd?r.x+512:r.x+632)-nx;
        textPx(fitPx((apps[i].fav?"★ ":"")+apps[i].name+(apps[i].prot?"  [bảo vệ]":""),nMax,fs),nx,ty,TH.text,fs);
        if(upd)textPx(fitPx("Có bản mới",116,sm),r.x+520,sy,TH.warn,sm);
        textPx(fitPx(apps[i].group,172,sm),r.x+640,sy,TH.muted,sm);
        textPx(apps[i].hidden?"ẨN":"HIỆN",r.x+820,sy,apps[i].hidden?TH.good:TH.text2,sm);}}
    if(apps.empty())text("Không tìm thấy app: config.json trong Apps/ (Stock, SpruceOS) hoặc .pak trong Tools/<máy>/ (NextUI).",64,230,TH.text2,20);
  }else if(page_==2){text("Chẩn đoán tĩnh — không tự chạy app, không khẳng định sửa được mọi lỗi.",56,174,TH.text2,16);int start=std::min(scroll_,std::max(0,(int)apps.size()-7));for(int i=start;i<(int)apps.size()&&i<start+7;i++){SDL_Rect r{52,198+(i-start)*62,916,54};panel(r,12,i==cursor_?TH.sel:TH.card);text(i==cursor_?"›":"·",r.x+18,r.y+14,i==cursor_?TH.accent:TH.muted,21);text(shortName(apps[i].name),r.x+54,r.y+14,TH.text,18);text("A  Kiểm tra",r.x+790,r.y+16,TH.text2,14);}if(apps.empty())text("Không có ứng dụng để kiểm tra.",64,230,TH.text2,20);
  }else if(page_==5){
    text("Thư giãn  ·  A mở  ·  L1/R1 đổi tab",56,174,TH.text2,16);
    for(int i=0;i<(int)relaxItems_.size()&&i<6;i++){int col=i%3,row=i/3;SDL_Rect r{50+col*312,198+row*232,300,216};panel(r,18,i==cursor_?TH.sel:TH.card);drawIcon(relaxItems_[i],r.x+(r.w-110)/2,r.y+22,110,i==cursor_);const std::string&nm=relaxItems_[i].name;int nch=0;for(unsigned char c:nm)if((c&0xC0)!=0x80)++nch;text(shortName(nm,16),r.x+(r.w-nch*16)/2,r.y+146,TH.textHi,28);text(i==cursor_?"A  Mở":" ",r.x+(r.w-60)/2,r.y+186,TH.accent,15);}
    if(relaxItems_.empty()){text("Chưa có app nào trong thư mục Relax của One All.",64,230,TH.text2,20);text("Cập nhật One All để có TikTok.",64,266,TH.muted,16);}
  }else if(page_==4){renderTools();
  }else{
    renderSettings(s);
  }
  // Physical controls guide, always visible.
  if(showHints_){panel({48,681,924,38},12,TH.card2);if(page_==1&&selMode_)text("A Chọn/Bỏ chọn     X Chọn tất cả / Bỏ hết     SELECT Áp dụng (ẩn↔hiện)     B Thoát chế độ chọn",62,691,TH.text2,14);else if(page_==1)text("A Mở    X Tùy chọn    R3 ★ Yêu thích    Y Chọn nhiều    SELECT Ẩn/Hiện    L1/R1 Tab    START Cài đặt",62,691,TH.text2,14);else if(page_==5)text("D-pad Di chuyển     A Mở app     B Quay lại     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);else if(page_==4)text("D-pad Di chuyển     A Chạy / Mở     B Quay lại     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);else if(page_==3)text(setFocus_==0?"Lên/Xuống Chọn mục     A / Phải Vào mục     B Về Dashboard     L1/R1 Tab":"Lên/Xuống Chọn     Trái/Phải Đổi giá trị     A Áp dụng / Đổi     B Về danh mục",62,691,TH.text2,14);else if(page_==0&&dashAuto())text(dashCur_>=0?std::string("Lên/Xuống/Trái/Phải Chọn widget    A Mở app    B Về đầu Dashboard    X Phát/Dừng nhạc    Y Wi-Fi"):std::string("Lên/Xuống Cuộn (kéo xuống để chọn app)    Trái/Phải Bài trước/sau    A/X Phát/Dừng    R3 Mở Nghe nhạc    Y Wi-Fi"),62,691,TH.text2,14);else if(page_==0)text("Y Bật/Tắt Wi-Fi     B Thoát     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);else text("D-pad Di chuyển     A Kiểm tra     B Quay lại     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);}
  {static Uint32 next=0;if(SDL_GetTicks()>=next){next=SDL_GetTicks()+500;   // báo kết quả dò tivi
    const std::string p=appHome()+"/cast/found.txt";std::ifstream f(p);std::string m;if(std::getline(f,m)){std::remove(p.c_str());setToast(m,6000);}}}
  if(SDL_GetTicks()<toastUntil_&&!toast_.empty()){panel({220,624,584,42},12,TH.toast);text(shortName(toast_,110),236,634,TH.toastText,15);}
  if(detail_){panel({155,160,714,470},20,TH.modal);text(detailKind_>=1?viewerTitle_:std::string("BÁO CÁO CHẨN ĐOÁN"),185,180,TH.accent,23);for(int i=reportScroll_,y=220;i<(int)report_.size()&&y<556;i++){const std::string&l=report_[i];if(l.empty())continue;if(l.rfind("==",0)==0)continue;if(l.rfind("--",0)==0){std::string h=l;h.erase(0,h.find_first_not_of("- "));h.erase(h.find_last_not_of("- ")+1);text(h,193,y+6,TH.muted,14);y+=30;continue;}panel({175,y,674,36},12,TH.card);text(shortName(l,70),193,y+9,TH.text,15);y+=42;}text(detailKind_==2?"Lên/Xuống: cuộn     Trái/Phải: nhảy trang     X: Hỏi AI giải thích     Y: Đã xem     B: đóng":detailKind_==1?"Lên/Xuống: cuộn     Trái/Phải: nhảy trang     B: đóng":"A: đề xuất sửa an toàn (chỉ launcher .sh, có backup)     B: đóng",185,594,TH.muted,14);}
  int selH=0,selR=0,selP=0;for(const auto&a:apps)if(sel_.count(a.id)){if(a.hidden)++selR;else if(a.prot)++selP;else ++selH;}
  if(confirm_){panel({220,260,584,224},20,TH.modal);std::string t1=confirmKind_==9?"TẮT MÁY NGAY?":confirmKind_==10?"KHỞI ĐỘNG LẠI NGAY?":confirmKind_==1?"ẨN TẤT CẢ ỨNG DỤNG?":confirmKind_==2?"KHÔI PHỤC VỀ MẶC ĐỊNH?":confirmKind_==6?"ÁP DỤNG CHO APP ĐÃ CHỌN?":confirmKind_==7?(otaAvail_.empty()?"KIỂM TRA CẬP NHẬT?":"CẬP NHẬT LÊN v"+otaAvail_+"?"):confirmKind_==8?pendingToolTitle_:confirmKind_==5?"BẬT RAM ẢO "+std::to_string(pendingSwapMb_)+" MB?":"SỬA LAUNCHER CÓ BACKUP?";std::string t2=(confirmKind_==9||confirmKind_==10)?"Đồng bộ dữ liệu rồi đóng One All. Chưa ghi có thể mất.":confirmKind_==1?"Chỉ đổi tên config.json. START rồi A để khôi phục.":confirmKind_==2?"Mọi app đã ẩn sẽ hiện lại ngoài menu Apps của máy.":confirmKind_==6?"Ẩn "+std::to_string(selH)+", hiện lại "+std::to_string(selR)+(selP?", bỏ qua "+std::to_string(selP)+" app được bảo vệ.":std::string(".")):confirmKind_==7?(otaAvail_.empty()?std::string("Có backup; tự hoàn tác nếu bản mới lỗi."):std::string("Tải về và cài bản mới. Có backup; tự hoàn tác nếu lỗi.")):confirmKind_==8?pendingToolHelp_:confirmKind_==5?"Swap chậm hơn RAM thật và ghi vào flash/thẻ nhớ.":"Chỉ sửa CRLF/quyền file .sh sau khi sao lưu.";text(t1,252,289,TH.accent,22);text(t2,252,340,TH.text,16);if(confirmKind_==5)text("Dùng ZRAM nếu kernel hỗ trợ, nếu không dùng file swap.",252,368,TH.text2,15);text(confirmYes_?"Trái/Phải: CÓ   ·   A xác nhận   ·   B hủy":"Trái/Phải: KHÔNG   ·   A xác nhận   ·   B hủy",252,402,TH.text2,15);}
  drawHunt();        // v1.8.2: chim rảnh tay thì đi săn sâu (không chạy khi đang báo lỗi/chat)
  drawBirdAlert();   // v1.8.1: chim bay quanh ổ + bong bóng báo lỗi (nằm trên mọi thẻ, dưới cửa sổ chat)
  drawChat();
  renderOverlays();
  if(ringDialogs_&&ringStyle_>0){
    if(confirm_)drawRing({220,260,584,224},20,ringStyle_,5,0.8,true);
    if(detail_)drawRing({155,160,714,470},20,ringStyle_,7,0.8,true);
    if(menu_){int mn=(int)menuItems(viewApps_).size();drawRing({232,140,560,100+mn*40},18,ringStyle_,9,0.8,true);}
  }
  drawBgPicker();
  drawOtaModal();
  if(ringFrame_&&ringStyle_>0)drawRing({24,20,976,728},20,ringStyle_,3,0.85,true); // khung ngoài của mọi màn hình
  if(const char*sd=std::getenv("ONEALL_SHOT_DIR"))debugShot(sd);   // chỉ dùng để chụp ảnh kiểm thử trên máy tính; máy thật không đặt biến này
  SDL_RenderPresent(renderer_);
}
// Chụp ảnh kiểm thử: ONEALL_SHOT_PAGE=n (chuyển tab ở khung 1), ONEALL_SHOT_AT="khung1,khung2,..." (chụp BMP vào ONEALL_SHOT_DIR, thoát sau ảnh cuối),
// ONEALL_SHOT_FAST=1 (chim bay lượn sau 0,3 giây thay vì 15 giây).
void UI::debugShot(const char* dir){
  static int frame=0;++frame;
  if(frame==1){if(const char*p=std::getenv("ONEALL_SHOT_PAGE"))page_=std::atoi(p);if(std::getenv("ONEALL_SHOT_FAST"))huntNext_=SDL_GetTicks()+300;if(const char*sd2=std::getenv("ONEALL_SHOT_SEED"))huntSeed_=(uint32_t)std::atoi(sd2);}
  const char*at=std::getenv("ONEALL_SHOT_AT");if(!at)return;
  std::vector<int> fr;{std::string s=at;size_t i=0;while(i<s.size()){size_t j=s.find(',',i);if(j==std::string::npos)j=s.size();fr.push_back(std::atoi(s.substr(i,j-i).c_str()));i=j+1;}}
  for(size_t k=0;k<fr.size();k++)if(frame==fr[k]){
    int w=0,h=0;SDL_GetRendererOutputSize(renderer_,&w,&h);
    if(SDL_Surface*sf=SDL_CreateRGBSurfaceWithFormat(0,w,h,32,SDL_PIXELFORMAT_ARGB8888)){
      SDL_RenderReadPixels(renderer_,nullptr,SDL_PIXELFORMAT_ARGB8888,sf->pixels,sf->pitch);
      SDL_SaveBMP(sf,(std::string(dir)+"/f"+std::to_string(frame)+".bmp").c_str());SDL_FreeSurface(sf);}
    if(k+1==fr.size())std::exit(0);
  }
}
}
