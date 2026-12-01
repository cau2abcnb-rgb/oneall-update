#define ONEALL_STB_IMPL 1
#include "ui.hpp"
#include "wifi.hpp"
#include "theme.hpp"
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
std::string shortName(const std::string&s,size_t n=34){if(s.size()<=n)return s;size_t c=n-3;while(c>0&&(static_cast<unsigned char>(s[c])&0xC0)==0x80)--c;return s.substr(0,c)+"...";}
}
UI::UI(){loadSettings();}UI::~UI(){close();}
bool UI::open(){
  if(window_)return true;
  if(SDL_InitSubSystem(SDL_INIT_VIDEO|SDL_INIT_EVENTS)!=0){setToast(SDL_GetError());std::fprintf(stderr,"SDL_Init: %s\n",SDL_GetError());return false;}
  SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY,"1");
  SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
  window_=SDL_CreateWindow("AThu - One All - v" ONEALL_VERSION,SDL_WINDOWPOS_UNDEFINED,SDL_WINDOWPOS_UNDEFINED,1024,768,SDL_WINDOW_FULLSCREEN_DESKTOP|SDL_WINDOW_SHOWN);
  if(!window_){std::fprintf(stderr,"SDL_CreateWindow: %s\n",SDL_GetError());SDL_QuitSubSystem(SDL_INIT_VIDEO|SDL_INIT_EVENTS);return false;}
  renderer_=SDL_CreateRenderer(window_,-1,SDL_RENDERER_ACCELERATED|SDL_RENDERER_PRESENTVSYNC);if(!renderer_){std::fprintf(stderr,"Accelerated renderer failed (%s); dùng software renderer\n",SDL_GetError());renderer_=SDL_CreateRenderer(window_,-1,SDL_RENDERER_SOFTWARE);}
  if(!renderer_){std::fprintf(stderr,"SDL_CreateRenderer: %s\n",SDL_GetError());close();return false;}SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);SDL_RenderSetLogicalSize(renderer_,1024,768);SDL_ShowCursor(SDL_DISABLE);
  std::vector<std::string> paths;
  paths.push_back(appHome()+"/assets/DejaVuSans.ttf");
  for(const char*p:{"/usr/trimui/res/DejaVuSans.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/usr/share/fonts/TTF/DejaVuSans.ttf","/usr/share/fonts/dejavu/DejaVuSans.ttf","/mnt/SDCARD/Apps/ONE_ALL/assets/DejaVuSans.ttf"})paths.push_back(p);
  for(const auto&p:paths)if(!font_.ok()&&font_.load(p,21)){smallFont_.copyFrom(font_,16);largeFont_.copyFrom(font_,30);std::fprintf(stderr,"Font: %s\n",p.c_str());}
  if(!font_.ok())std::fprintf(stderr,"CANH BAO: khong tim thay font; chu se khong hien thi. Chep DejaVuSans.ttf vao %s/assets/\n",appHome().c_str());
  loadJoyMap();
  openJs();
  if(!useJs_){if(SDL_InitSubSystem(SDL_INIT_JOYSTICK|SDL_INIT_GAMECONTROLLER)!=0)std::fprintf(stderr,"SDL joystick init: %s\n",SDL_GetError());else openPads();}
  page_=0;cursor_=0;return true;
}
void UI::close(){clearIconCache();clearTextCache();closePads();if(renderer_){SDL_DestroyRenderer(renderer_);renderer_=nullptr;}if(window_){SDL_DestroyWindow(window_);window_=nullptr;}SDL_QuitSubSystem(SDL_INIT_VIDEO|SDL_INIT_JOYSTICK|SDL_INIT_GAMECONTROLLER|SDL_INIT_EVENTS);}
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
UI::IconTex* UI::iconFor(const AppEntry&a,bool selected,int box){
  if(!renderer_||box<=0||a.path.empty())return nullptr;
  const std::string&f=(selected&&!a.iconSelPath.empty())?a.iconSelPath:a.iconPath;
  std::string full=f.empty()?a.path+"/icon.png":(f[0]=='/'?f:a.path+"/"+f);
  std::string key=full+"|"+std::to_string(box);
  Uint32 now=SDL_GetTicks();
  auto it=iconCache_.find(key);
  if(it!=iconCache_.end()){
    if(it->second.tex)return &it->second;
    if(now-it->second.tried<30000)return nullptr; // lần trước lỗi/không có: thử lại sau 30 giây
    iconCache_.erase(it);
  }
  if(iconLoads_>=2)return nullptr; // dàn việc giải PNG ra nhiều khung hình, tránh khựng khi mở trang
  ++iconLoads_;
  if(iconCache_.size()>160)clearIconCache();
  IconTex t;t.tried=now;Image img;std::string err;
  if(loadPngFile(full,img,err)){
    Image th=fitBox(img,box,box);
    SDL_Surface*s=SDL_CreateRGBSurfaceWithFormat(0,th.w,th.h,32,SDL_PIXELFORMAT_ARGB8888); // cùng định dạng với phần vẽ chữ (fontrender.hpp)
    if(s){SDL_LockSurface(s);for(int y=0;y<th.h;y++){Uint8*d=static_cast<Uint8*>(s->pixels)+(size_t)y*s->pitch;const Uint8*q=&th.rgba[(size_t)y*th.w*4];for(int x=0;x<th.w;x++,d+=4,q+=4){d[0]=q[2];d[1]=q[1];d[2]=q[0];d[3]=q[3];}} // RGBA -> BGRA (byte order của ARGB8888 trên little-endian)
      SDL_UnlockSurface(s);t.tex=SDL_CreateTextureFromSurface(renderer_,s);t.w=th.w;t.h=th.h;SDL_FreeSurface(s);}
  }else if(debugOn())std::fprintf(stderr,"Icon %s: %s\n",full.c_str(),err.c_str());
  return &iconCache_.emplace(key,t).first->second;
}
void UI::drawIcon(const AppEntry&a,int x,int y,int S,bool sel){
  if(!renderer_||S<=0)return;
  IconTex*t=iconFor(a,sel,S);if(!t&&sel&&!a.iconSelPath.empty())t=iconFor(a,false,S);
  if(t&&t->tex){SDL_Rect d{x+(S-t->w)/2,y+(S-t->h)/2,t->w,t->h};SDL_RenderCopy(renderer_,t->tex,nullptr,&d);return;}
  // Chưa có icon (đang nạp / không có file / PNG hỏng): khung trống kèm chữ cái đầu của tên app
  panel({x,y,S,S},std::max(6,S/6),TH.card2);
  const std::string&nm=a.origName.empty()?a.name:a.origName;
  if(!nm.empty()){size_t n=1;unsigned char c0=(unsigned char)nm[0];if(c0>=0xF0)n=4;else if(c0>=0xE0)n=3;else if(c0>=0xC0)n=2;n=std::min(n,nm.size());
    std::string ch=nm.substr(0,n);if(n==1)ch[0]=(char)std::toupper(c0);int sz=S>=56?28:(S>=40?20:16);int tw=textWidth(ch,sz);text(ch,x+(S-tw)/2,y+(int)((S-sz*1.25)/2),TH.accent,sz);}
}
void UI::clearTextCache(){for(auto&kv:textCache_)if(kv.second.tex)SDL_DestroyTexture(kv.second.tex);textCache_.clear();}
void UI::text(const std::string&s,int x,int y,SDL_Color color,int size){
  if(!renderer_||s.empty())return;
  int sel=size>=28?2:(size<=17?0:1);const FontFace*f=sel==2?&largeFont_:(sel==0?&smallFont_:&font_);if(!f->ok())f=&font_;if(!f->ok())return;
  char head[24];std::snprintf(head,sizeof(head),"%d|%02x%02x%02x%02x|",sel,color.r,color.g,color.b,color.a);std::string key=head+s;
  auto it=textCache_.find(key);
  if(it==textCache_.end()){
    if(textCache_.size()>700)clearTextCache(); // giữ RAM thấp trên máy 1 GB
    SDL_Surface*surf=f->render(s,color);TextTex tt;if(surf){tt.tex=SDL_CreateTextureFromSurface(renderer_,surf);tt.w=surf->w;tt.h=surf->h;SDL_FreeSurface(surf);}
    it=textCache_.emplace(key,tt).first;
  }
  if(it->second.tex){SDL_Rect r{x,y,it->second.w,it->second.h};SDL_RenderCopy(renderer_,it->second.tex,nullptr,&r);}
}
void UI::panel(SDL_Rect r,int rad,SDL_Color color){if(!renderer_||r.w<=0||r.h<=0)return;rad=rad*TH.radiusPct/100;rad=std::clamp(rad,0,std::min(r.w/2,r.h/2));SDL_SetRenderDrawColor(renderer_,color.r,color.g,color.b,color.a);if(rad==0){SDL_RenderFillRect(renderer_,&r);return;}SDL_Rect middle{r.x,r.y+rad,r.w,r.h-2*rad};SDL_RenderFillRect(renderer_,&middle);for(int y=0;y<rad;y++){int d=rad-y;int inset=rad-(int)std::sqrt((double)rad*rad-(double)d*d);SDL_RenderDrawLine(renderer_,r.x+inset,r.y+y,r.x+r.w-1-inset,r.y+y);SDL_RenderDrawLine(renderer_,r.x+inset,r.y+r.h-1-y,r.x+r.w-1-inset,r.y+r.h-1-y);}}
bool UI::draw(AppManager&manager,SystemMonitor&monitor){if(!window_&&!open())return false;pollSwapJob();pollWifiJob();pollOtaProgress();Uint32 now=SDL_GetTicks();if(!lastScan_||now-lastScan_>=2000){cachedApps_=manager.scan();lastScan_=now;pollOta();refreshAutostart();rebuildView();}pollTool();if(!hasSnapshot_||now-lastSnapshot_>=1000){cachedSnapshot_=monitor.snapshot();lastSnapshot_=now;hasSnapshot_=true;}input(manager,viewApps_);if(!window_)return false;renderPage(manager,viewApps_,cachedSnapshot_);return window_!=nullptr;}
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
    int action=0;
    if(e.type==SDL_KEYDOWN){
      if(e.key.repeat){int k=e.key.keysym.sym;if(k==SDLK_UP)action=1;else if(k==SDLK_DOWN)action=2;else if(k==SDLK_LEFT)action=3;else if(k==SDLK_RIGHT)action=4;}
      else switch(e.key.keysym.sym){case SDLK_UP:action=1;break;case SDLK_DOWN:action=2;break;case SDLK_LEFT:action=3;break;case SDLK_RIGHT:action=4;break;case SDLK_RETURN:case SDLK_SPACE:action=5;break;case SDLK_ESCAPE:case SDLK_BACKSPACE:action=6;break;case SDLK_x:action=7;break;case SDLK_y:action=8;break;case SDLK_MINUS:action=9;break;case SDLK_PAGEUP:action=10;break;case SDLK_PAGEDOWN:action=11;break;case SDLK_HOME:action=12;break;case SDLK_TAB:action=13;break;}
    }else if(e.type==SDL_CONTROLLERBUTTONDOWN){
      switch(e.cbutton.button){case SDL_CONTROLLER_BUTTON_DPAD_UP:action=1;break;case SDL_CONTROLLER_BUTTON_DPAD_DOWN:action=2;break;case SDL_CONTROLLER_BUTTON_DPAD_LEFT:action=3;break;case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:action=4;break;case SDL_CONTROLLER_BUTTON_A:action=5;break;case SDL_CONTROLLER_BUTTON_B:action=6;break;case SDL_CONTROLLER_BUTTON_BACK:action=13;break;case SDL_CONTROLLER_BUTTON_X:action=7;break;case SDL_CONTROLLER_BUTTON_Y:action=8;break;case SDL_CONTROLLER_BUTTON_LEFTSTICK:action=9;break;case SDL_CONTROLLER_BUTTON_LEFTSHOULDER:action=10;break;case SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:action=11;break;case SDL_CONTROLLER_BUTTON_START:action=12;break;}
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
  if(window_&&(page_==3||page_==4)){if(cursor_<scroll_)scroll_=cursor_;if(cursor_>=scroll_+5)scroll_=cursor_-4;}
  if(window_&&(page_==1||page_==2)){int rowH=zoom_>=2?80:(zoom_<=-1?46:62);int visible=page_==1&&grid_?(zoom_>=2?6:(zoom_<=-1?12:9)):std::max(1,466/rowH);if(cursor_<scroll_)scroll_=cursor_;if(cursor_>=scroll_+visible)scroll_=cursor_-visible+1;}
}
void UI::handleAction(int action,AppManager&manager,const std::vector<AppEntry>&apps){
  if(otaModal_){if(otaDone_&&(action==5||action==6)){otaModal_=false;lastScan_=0;}return;} // đang chạy: giữ hộp, chưa cho thao tác
  if(oskOn_){
    int r=osk_.handle(action);
    if(r==1){std::string t=trim(osk_.text);oskOn_=false;
      if(oskPurpose_==1){search_=t;cursor_=0;scroll_=0;lastScan_=0;setToast(t.empty()?"Đã xóa tìm kiếm":"Tìm: "+t);}
      else if(oskPurpose_==2){manager.updateMeta(renameId_,[&](Meta&m){m.alias=t;});lastScan_=0;setToast(t.empty()?"Đã bỏ tên riêng":"Đã đổi tên: "+t);}}
    else if(r==2){oskOn_=false;setToast("Đã hủy");}
    return;
  }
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
    else if(detailKind_==1&&action==3)reportScroll_=std::max(0,reportScroll_-12);
    else if(detailKind_==1&&action==4)reportScroll_=std::min(reportScroll_+12,maxScroll);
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
  if(action==10||action==11){page_=(page_+(action==11?1:4))%5;cursor_=0;scroll_=0;setFocus_=0;detail_=false;selMode_=false;sel_.clear();return;}
  if(action==12){page_=3;cursor_=0;scroll_=0;setFocus_=0;selMode_=false;sel_.clear();return;}
  if(page_==3&&settingsAction(action,manager))return;
  if(action==6){if(page_!=0){page_=0;cursor_=0;}else{close();}return;}
  int count=page_==1||page_==2?(int)apps.size():page_==3?1:page_==4?(int)toolRows().size():4;if(count<1)count=1;
  if(page_==1&&grid_&&action>=1&&action<=4){int cols=zoom_>=2?2:(zoom_<=-1?4:3);if(action==1)cursor_=std::max(0,cursor_-cols);else if(action==2)cursor_=std::min(count-1,cursor_+cols);else if(action==3&&cursor_>0)--cursor_;else if(action==4&&cursor_+1<count)++cursor_;return;}
  if(action==1){cursor_=std::max(0,cursor_-1);return;}
  if(action==2){cursor_=std::min(count-1,cursor_+1);return;}
  if(page_==1&&action==13&&cursor_<(int)apps.size()){std::string msg;manager.toggleHidden(apps[cursor_],msg);setToast(msg);lastScan_=0;return;}
  if(page_==1&&action==7){menu_=true;menuCursor_=0;return;}
  if(page_==1&&action==8){selMode_=true;sel_.clear();setToast("Chế độ chọn nhiều: A chọn, X tất cả, SELECT áp dụng");return;}
  if(page_==0&&action==8){startWifiJob("toggle");return;}
  if((action==8||action==9)&&(page_==1||page_==3)){zoom_=std::clamp(zoom_+(action==8?1:-1),-2,3);saveSettings();setToast("Mức phóng to "+std::to_string(zoom_));return;}
  if(action!=5)return;
  if(page_==1){if(cursor_<(int)apps.size()){std::string msg;launchPid_=manager.launch(apps[cursor_],msg);setToast(msg);}return;}
  if(page_==2){if(cursor_<(int)apps.size()){report_=manager.diagnose(apps[cursor_]);detail_=true;detailKind_=0;reportScroll_=0;}return;}
  if(page_==4){toolAction(cursor_);return;}
}
// Viền sáng chạy quanh tab: tab đang chọn sáng + nhấp nháy nhẹ + đầu sáng chạy nhanh có đuôi; tab khác chỉ có đốm mờ chạy chậm.
void UI::drawTabGlow(SDL_Rect r,bool active,int idx){
  if(!renderer_)return;
  const Uint32 t=SDL_GetTicks();SDL_Color a=TH.accent;
  SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);
  if(active){ // quầng sáng thở quanh tab
    int pulse=(int)(40+30*(1+std::sin(t/350.0))/2*2); // 40..100
    for(int k=1;k<=3;k++){SDL_Rect g{r.x-k,r.y-k,r.w+2*k,r.h+2*k};SDL_SetRenderDrawColor(renderer_,a.r,a.g,a.b,(Uint8)std::max(8,pulse/(k+1)));SDL_RenderDrawRect(renderer_,&g);}
  }
  SDL_SetRenderDrawColor(renderer_,a.r,a.g,a.b,active?150:45);SDL_RenderDrawRect(renderer_,&r);
  // đốm sáng chạy quanh chu vi
  const int per=2*(r.w+r.h);const int tail=active?16:8;const int step=active?7:5;
  const double speed=active?0.00055:0.00018;
  int head=(int)(std::fmod(t*speed+idx*0.19,1.0)*per);
  for(int k=0;k<tail;k++){
    int d=((head-k*step)%per+per)%per;int x,y;
    if(d<r.w){x=r.x+d;y=r.y;}else if(d<r.w+r.h){x=r.x+r.w-1;y=r.y+(d-r.w);}
    else if(d<2*r.w+r.h){x=r.x+r.w-1-(d-r.w-r.h);y=r.y+r.h-1;}else{x=r.x;y=r.y+r.h-1-(d-2*r.w-r.h);}
    int al=(active?230:90)*(tail-k)/tail;int sz=k==0?5:4;
    SDL_Color c=k<3?SDL_Color{255,255,255,255}:a;
    SDL_Rect dot{x-sz/2,y-sz/2,sz,sz};SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,(Uint8)al);SDL_RenderFillRect(renderer_,&dot);
  }
}
// Hộp trạng thái OTA: hiện suốt lúc kiểm tra/tải/cài; có thanh % khi tải; lỗi hoặc thiếu dữ liệu thì báo rõ và giữ đến khi bấm A/B.
void UI::drawOtaModal(){
  if(!otaModal_||!renderer_)return;
  SDL_SetRenderDrawBlendMode(renderer_,SDL_BLENDMODE_BLEND);
  panel({0,0,1024,768},0,SDL_Color{0,0,0,170});
  SDL_Rect box{192,222,640,300};panel(box,22,TH.modal);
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
  iconLoads_=0;
  SDL_SetRenderDrawColor(renderer_,TH.bg.r,TH.bg.g,TH.bg.b,255);SDL_RenderClear(renderer_);panel({22,18,980,732},22,TH.win);
  panel({42,32,940,62},16,TH.card2);text(std::string("ATHU  ·  ONE ALL  ·  v")+ONEALL_VERSION,62,49,TH.accent,22);text(s.timeText,892,52,TH.text,17);drawWifiBar(834,77,s);
  const char* tabs[]={"Dashboard","Ứng dụng","Chẩn đoán","Cài đặt","Công cụ"};for(int i=0;i<5;i++){SDL_Rect r{48+i*188,112,180,48};panel(r,12,page_==i?TH.tabOn:TH.card2);drawTabGlow(r,page_==i,i);text(tabs[i],r.x+12,r.y+13,page_==i?TH.accent:TH.text,19);}
  if(page_==0){
    std::uint64_t total=s.memTotalKb*1024,avail=s.memAvailableKb*1024,used=total>avail?total-avail:0;unsigned mPct=total?(unsigned)std::min<std::uint64_t>(100,used*100/total):0;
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
  }else if(page_==1){
    if(selMode_)text("CHỌN NHIỀU  ·  đã chọn "+std::to_string(sel_.size())+"/"+std::to_string(apps.size())+"  ·  A chọn  ·  X tất cả  ·  SELECT áp dụng  ·  B thoát",56,174,TH.warn,16);else {static const char* gn[]={"Tất cả","★ Yêu thích","Game","Công cụ","Fix","Khác"};text("Ứng dụng: "+std::to_string(apps.size())+"  ·  Nhóm: "+gn[groupFilter_]+(search_.empty()?std::string():"  ·  Tìm: \""+shortName(search_,16)+"\"")+"  ·  A mở  ·  X tùy chọn",56,174,TH.text2,16);}
    int base=194;if(grid_){int cols=zoom_>=2?2:(zoom_<=-1?4:3);int visible=cols*3;int cardW=(916-(cols-1)*12)/cols;int start=std::min(scroll_,std::max(0,(int)apps.size()-visible));int shown=0;for(int i=start;i<(int)apps.size()&&shown<visible;i++,shown++){int col=shown%cols,row=shown/cols;SDL_Rect r{50+col*(cardW+12),base+row*145,cardW,128};panel(r,16,i==cursor_?TH.sel:TH.card);int titleSize=cols==2?21:16;int S=cols==2?72:(cols==3?60:44);int ix=r.x+r.w-S-12;drawIcon(apps[i],ix,r.y+(r.h-S)/2,S,i==cursor_);size_t maxTitle=(size_t)std::max(6,(int)((ix-(r.x+38)-6)/(titleSize*0.56)));text(selMode_?(sel_.count(apps[i].id)?"[x]":"[ ]"):(i==cursor_?"●":"○"),r.x+13,r.y+18,i==cursor_?TH.accent:TH.muted,16);text(shortName((apps[i].fav?"★ ":"")+apps[i].name,maxTitle),r.x+38,r.y+17,TH.text,titleSize);text(shortName(std::string(apps[i].hidden?"Đã ẩn":"Đang hiện")+(apps[i].prot?" · Bảo vệ":"")+(apps[i].group.empty()?std::string():" · "+apps[i].group),(size_t)std::max(8,(int)((ix-(r.x+17)-6)/8.2))),r.x+17,r.y+60,apps[i].hidden?TH.good:TH.text2,15);text("A  Mở",r.x+17,r.y+91,TH.muted,15);}}
    else{int rowH=zoom_>=2?80:(zoom_<=-1?46:62);int visible=std::max(1,466/rowH);int start=std::min(scroll_,std::max(0,(int)apps.size()-visible));for(int i=start;i<(int)apps.size()&&i<start+visible;i++){SDL_Rect r{52,base+(i-start)*rowH,916,rowH-8};panel(r,12,i==cursor_?TH.sel:TH.card);int fs=zoom_>=2?21:(zoom_<=-1?16:18);int S=rowH-16;drawIcon(apps[i],r.x+46,r.y+(rowH-8-S)/2,S,i==cursor_);text(selMode_?(sel_.count(apps[i].id)?"[x]":"[ ]"):(i==cursor_?"›":"·"),r.x+12,r.y+std::max(8,(rowH-30)/2),i==cursor_?TH.accent:TH.muted,fs);text(shortName((apps[i].fav?"★ ":"")+apps[i].name+(apps[i].prot?"  [bảo vệ]":"")),r.x+46+S+12,r.y+std::max(8,(rowH-30)/2),TH.text,fs);text(apps[i].group,r.x+640,r.y+std::max(8,(rowH-24)/2),TH.muted,14);text(apps[i].hidden?"ẨN":"HIỆN",r.x+820,r.y+std::max(8,(rowH-24)/2),apps[i].hidden?TH.good:TH.text2,14);}}
    if(apps.empty())text("Không tìm thấy app có config.json trong /mnt/SDCARD/Apps.",64,230,TH.text2,20);
  }else if(page_==2){text("Chẩn đoán tĩnh — không tự chạy app, không khẳng định sửa được mọi lỗi.",56,174,TH.text2,16);int start=std::min(scroll_,std::max(0,(int)apps.size()-7));for(int i=start;i<(int)apps.size()&&i<start+7;i++){SDL_Rect r{52,198+(i-start)*62,916,54};panel(r,12,i==cursor_?TH.sel:TH.card);text(i==cursor_?"›":"·",r.x+18,r.y+14,i==cursor_?TH.accent:TH.muted,21);text(shortName(apps[i].name),r.x+54,r.y+14,TH.text,18);text("A  Kiểm tra",r.x+790,r.y+16,TH.text2,14);}if(apps.empty())text("Không có ứng dụng để kiểm tra.",64,230,TH.text2,20);
  }else if(page_==4){renderTools();
  }else{
    renderSettings(s);
  }
  // Physical controls guide, always visible.
  if(showHints_){panel({48,681,924,38},12,TH.card2);if(page_==1&&selMode_)text("A Chọn/Bỏ chọn     X Chọn tất cả / Bỏ hết     SELECT Áp dụng (ẩn↔hiện)     B Thoát chế độ chọn",62,691,TH.text2,14);else if(page_==1)text("A Mở    X Tùy chọn app    Y Chọn nhiều    SELECT Ẩn/Hiện    L1/R1 Tab    START Cài đặt",62,691,TH.text2,14);else if(page_==4)text("D-pad Di chuyển     A Chạy / Mở     B Quay lại     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);else if(page_==3)text(setFocus_==0?"Lên/Xuống Chọn mục     A / Phải Vào mục     B Về Dashboard     L1/R1 Tab":"Lên/Xuống Chọn     Trái/Phải Đổi giá trị     A Áp dụng / Đổi     B Về danh mục",62,691,TH.text2,14);else if(page_==0)text("Y Bật/Tắt Wi-Fi     B Thoát     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);else text("D-pad Di chuyển     A Chọn / Mở     B Quay lại     Y Zoom     L1/R1 Tab     START Cài đặt",62,691,TH.text2,14);}
  if(SDL_GetTicks()<toastUntil_&&!toast_.empty()){panel({220,624,584,42},12,TH.toast);text(shortName(toast_,110),236,634,TH.toastText,15);}
  if(detail_){panel({155,160,714,470},20,TH.modal);text(detailKind_==1?viewerTitle_:std::string("BÁO CÁO CHẨN ĐOÁN"),185,180,TH.accent,23);for(int i=reportScroll_;i<(int)report_.size()&&i<reportScroll_+12;i++)text(shortName(report_[i],76),185,224+(i-reportScroll_)*27,TH.text,15);text(detailKind_==1?"Lên/Xuống: cuộn     Trái/Phải: nhảy trang     B: đóng":"A: đề xuất sửa an toàn (chỉ launcher .sh, có backup)     B: đóng",185,594,TH.muted,14);}
  int selH=0,selR=0,selP=0;for(const auto&a:apps)if(sel_.count(a.id)){if(a.hidden)++selR;else if(a.prot)++selP;else ++selH;}
  if(confirm_){panel({220,260,584,224},20,TH.modal);std::string t1=confirmKind_==9?"TẮT MÁY NGAY?":confirmKind_==10?"KHỞI ĐỘNG LẠI NGAY?":confirmKind_==1?"ẨN TẤT CẢ ỨNG DỤNG?":confirmKind_==2?"KHÔI PHỤC VỀ MẶC ĐỊNH?":confirmKind_==6?"ÁP DỤNG CHO APP ĐÃ CHỌN?":confirmKind_==7?"KIỂM TRA CẬP NHẬT?":confirmKind_==8?pendingToolTitle_:confirmKind_==5?"BẬT RAM ẢO "+std::to_string(pendingSwapMb_)+" MB?":"SỬA LAUNCHER CÓ BACKUP?";std::string t2=(confirmKind_==9||confirmKind_==10)?"Đồng bộ dữ liệu rồi đóng One All. Chưa ghi có thể mất.":confirmKind_==1?"Chỉ đổi tên config.json. START rồi A để khôi phục.":confirmKind_==2?"Mọi app đã ẩn sẽ hiện lại ngoài menu Apps của máy.":confirmKind_==6?"Ẩn "+std::to_string(selH)+", hiện lại "+std::to_string(selR)+(selP?", bỏ qua "+std::to_string(selP)+" app được bảo vệ.":std::string(".")):confirmKind_==7?"Có backup; tự hoàn tác nếu bản mới lỗi.":confirmKind_==8?pendingToolHelp_:confirmKind_==5?"Swap chậm hơn RAM thật và ghi vào flash/thẻ nhớ.":"Chỉ sửa CRLF/quyền file .sh sau khi sao lưu.";text(t1,252,289,TH.accent,22);text(t2,252,340,TH.text,16);if(confirmKind_==5)text("Dùng ZRAM nếu kernel hỗ trợ, nếu không dùng file swap.",252,368,TH.text2,15);text(confirmYes_?"Trái/Phải: CÓ   ·   A xác nhận   ·   B hủy":"Trái/Phải: KHÔNG   ·   A xác nhận   ·   B hủy",252,402,TH.text2,15);}
  renderOverlays();
  drawOtaModal();
  SDL_RenderPresent(renderer_);
}
}
