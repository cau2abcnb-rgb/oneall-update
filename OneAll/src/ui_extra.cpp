// Phần mở rộng giao diện: menu app (X), bàn phím ảo, tab Công cụ, xem log.
#include "ui.hpp"
#include "theme.hpp"
#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <cstdint>
#include <set>
#include "imagefile.hpp"
#include <fstream>
#include <sstream>
#include <filesystem>
#include <fcntl.h>
#include <unistd.h>
#include <sys/wait.h>
namespace oneall {
namespace {
SDL_Color C(Uint8 r,Uint8 g,Uint8 b,Uint8 a=255){return SDL_Color{r,g,b,a};}
std::string shortName(const std::string&s,size_t n=34){if(s.size()<=n)return s;size_t c=n-3;while(c>0&&(static_cast<unsigned char>(s[c])&0xC0)==0x80)--c;return s.substr(0,c)+"...";}
std::string lowerA(std::string s){for(auto&c:s)c=(char)std::tolower((unsigned char)c);return s;}
std::string sdRoot(){const char*p=std::getenv("ONEALL_SD");return p&&*p?p:"/mnt/SDCARD";}
const char* kGroups[]={"Game","Công cụ","Fix","Khác"};
const char* kFilters[]={"Tất cả","★ Yêu thích","Game","Công cụ","Fix","Khác"};
struct ToolRow{const char*title;const char*help;const char*cmd;int kind;}; // kind: 0 chạy ngay, 1 hỏi xác nhận, 2 xem log
const ToolRow kTools[]={
  {"Dung lượng từng app (chỉ đọc)","Xem app nào chiếm bao nhiêu, cache bao nhiêu, thẻ còn trống","storage",0},
  {"Xóa cache","Ảnh bìa, poster, video tạm; giữ truyện, nhạc, đăng nhập, cài đặt","clearcache",1},
  {"Nhận diện firmware đang chạy (chỉ đọc)","Stock / CrossMix / StockMix / NextUI / SpruceOS: tên, phiên bản, kiểu app","fwdetect",0},
  {"Kiểm tra One All có khớp firmware này không","Quyền chạy, CRLF, config.json/.pak, thư viện SDL, glibc; chỉ đọc","fwcheck",0},
  {"Fix FW: sửa One All cho khớp firmware này","Sửa quyền, CRLF, config.json/.pak, đường dẫn thư viện, thư mục app","fwfix",1},
  {"Báo cáo FW đầy đủ (gửi cho người hỗ trợ)","Ghi oneall_fw_report.txt ở gốc thẻ SD; chỉ đọc","fwreport",0},
  {"Sửa Loading (xóa cache DB 0-byte)","Xóa file *cache*.db rỗng làm MainUI treo 'Loading'","fixloading",1},
  {"Sửa D-pad RetroArch (có sao lưu)","Đặt nút D-pad 11-14; sao lưu từng file trước khi sửa","fixdpad",1},
  {"Hoàn tác sửa D-pad","Trả các file cấu hình về bản sao lưu trước khi sửa","undodpad",1},
  {"Chẩn đoán RetroArch (chỉ đọc)","Chip, binary, wrapper, bản sao lưu; không đổi gì","radiag",0},
  {"Khôi phục RetroArch từ backup_orig","Chỉ khi có ra64.bin.backup_orig; giữ lại bản hiện tại","raundo",1},
  {"Sao lưu cấu hình One All","App ẩn, nhóm, yêu thích, cài đặt, dữ liệu trình duyệt","backup",1},
  {"Khôi phục cấu hình từ bản sao lưu","Dùng bản sao lưu mới nhất, áp lại danh sách app ẩn","restorecfg",1},
  {"Tự bật RAM ảo khi mở máy","","autostart",1},
  {"Kiểm tra engine/ABI trình duyệt","Liệt kê thư viện web có trên máy; chỉ đọc","probe",0},
  {"Xem log One All","oneall.log","oneall.log",2},
  {"Xem log OTA","ota.log","ota.log",2},
  {"Xem log RAM ảo","swap.log","swap.log",2},
  {"Xem log gỡ lỗi (gốc thẻ SD)","oneall_debug.log","@oneall_debug.log",2},
  {"Xem log trình duyệt WPE","Apps/WPE/wpe-tsp.log (xóa và ghi lại mỗi lần mở WPE)","@Apps/WPE/wpe-tsp.log",2},
  {"Xem log trình duyệt cũ (ONE_ALL_WEB)","Apps/ONE_ALL_WEB/oneweb.log","@Apps/ONE_ALL_WEB/oneweb.log",2},
};
}
std::vector<std::pair<std::string,std::string>> UI::toolRows() const {
  std::vector<std::pair<std::string,std::string>> v;
  for(const auto&t:kTools){
    std::string title=t.title,help=t.help;
    if(std::string(t.cmd)=="autostart"){title=std::string("Tự bật RAM ảo khi mở máy: ")+(autostartOn_?"ĐANG BẬT":"đang tắt");help=startsDirOk_?"Dùng thư mục System/starts của firmware (A để đổi)":"Firmware này không có System/starts; mục này không dùng được";}
    v.push_back({title,help});
  }
  return v;
}
void UI::refreshAutostart(){
  std::string d=sdRoot()+"/System/starts";startsDirOk_=access(d.c_str(),F_OK)==0;autostartOn_=startsDirOk_&&access((d+"/02_oneall_swap.sh").c_str(),F_OK)==0;
}
// Tab Thư giãn: app dựng sẵn trong One All (thư mục Relax/<tên>/ có launch.sh), chạy thẳng từ đó, không chép sang Apps/.
void UI::scanRelax(){
  Uint32 now=SDL_GetTicks();if(relaxScanned_&&now-relaxScan_<2000)return;relaxScan_=now;relaxScanned_=true;
  relaxItems_.clear();std::error_code ec;std::string root=appHome()+"/Relax";
  for(const auto&e:std::filesystem::directory_iterator(root,ec)){
    if(ec)break;std::error_code e2;if(!e.is_directory(e2))continue;std::string id=e.path().filename().string();if(id.empty()||id[0]=='.')continue;
    if(!std::filesystem::is_regular_file(e.path()/"launch.sh",e2))continue;
    AppEntry a;a.id=id;a.name=id=="TikTokLite"?"TikTok":id=="GiaiTri"?"Giải trí":id=="Music"?"Nghe nhạc":id=="RetroBooks"?"Đọc sách":id;a.origName=a.name;a.path=e.path().string();a.launchPath="launch.sh";
    a.iconPath=std::filesystem::exists(e.path()/"icon.png",e2)?"icon.png":"";a.iconSelPath=a.iconPath;
    relaxItems_.push_back(std::move(a));
  }
  std::sort(relaxItems_.begin(),relaxItems_.end(),[](const AppEntry&x,const AppEntry&y){auto rk=[](const std::string&i){return i=="TikTokLite"?0:i=="GiaiTri"?1:2;};if(rk(x.id)!=rk(y.id))return rk(x.id)<rk(y.id);return x.name<y.name;});
  if(cursor_>=(int)relaxItems_.size())cursor_=std::max(0,(int)relaxItems_.size()-1);
}
void UI::rebuildView(){
  std::string key=followId_.empty()&&cursor_>=0&&cursor_<(int)viewApps_.size()?viewApps_[cursor_].id:followId_;
  viewApps_.clear();std::string q=telex::foldVi(search_);
  for(const auto&a:cachedApps_){
    if(groupFilter_==1&&!a.fav)continue;
    if(groupFilter_>=2&&a.group!=kGroups[groupFilter_-2])continue;
    if(!q.empty()&&telex::foldVi(a.name).find(q)==std::string::npos)continue;
    viewApps_.push_back(a);
  }
  if(page_==5)scanRelax();
  if(page_==1||page_==2){
    for(size_t i=0;i<viewApps_.size();++i)if(viewApps_[i].id==key){if(!followId_.empty())cursor_=(int)i;break;}
    followId_.clear();
    cursor_=std::min(cursor_,std::max(0,(int)viewApps_.size()-1));
  }
  rebuildDashTiles();
}
std::vector<std::string> UI::menuItems(const std::vector<AppEntry>&apps) const {
  std::vector<std::string> m;bool has=cursor_>=0&&cursor_<(int)apps.size();
  const AppEntry*a=has?&apps[cursor_]:nullptr;
  m.push_back(a?(a->fav?"★ Yêu thích: BẬT (A để tắt)":"★ Yêu thích: tắt (A để bật)"):"★ Yêu thích (không có app)");
  m.push_back(a?(a->prot?"Bảo vệ khỏi ẩn hàng loạt: BẬT":"Bảo vệ khỏi ẩn hàng loạt: tắt"):"Bảo vệ (không có app)");
  m.push_back(a?"Nhóm: "+(a->group.empty()?std::string("(chưa có)"):a->group)+"  (A để đổi)":"Nhóm (không có app)");
  m.push_back("Đổi tên hiển thị...");
  m.push_back("Chuyển lên trên");
  m.push_back("Chuyển xuống dưới");
  m.push_back(a?(a->hidden?"Hiện lại app này":"Ẩn app này"):"Ẩn/Hiện (không có app)");
  m.push_back(search_.empty()?"Tìm app...":"Tìm app: \""+shortName(search_,14)+"\" (A để đổi)");
  m.push_back(std::string("Lọc nhóm: ")+kFilters[groupFilter_]+"  (A để đổi)");
  m.push_back(grid_?"Chế độ xem: Lưới (A đổi sang Danh sách)":"Chế độ xem: Danh sách (A đổi sang Lưới)");
  return m;
}
void UI::menuAction(int idx,AppManager&manager,const std::vector<AppEntry>&apps){
  bool has=cursor_>=0&&cursor_<(int)apps.size();const AppEntry*a=has?&apps[cursor_]:nullptr;
  auto needApp=[&](){if(!a){setToast("Không có app nào được chọn");return false;}return true;};
  switch(idx){
    case 0:if(!needApp())return;{bool v=!a->fav;manager.updateMeta(a->id,[&](Meta&m){m.fav=v;});followId_=a->id;setToast(v?"Đã ghim yêu thích":"Đã bỏ yêu thích");}break;
    case 1:if(!needApp())return;{bool v=!a->prot;manager.updateMeta(a->id,[&](Meta&m){m.prot=v;});setToast(v?"Đã bảo vệ: Ẩn tất cả sẽ bỏ qua app này":"Đã bỏ bảo vệ");}break;
    case 2:if(!needApp())return;{std::string cur=a->group,nx;if(cur.empty())nx=kGroups[0];else{nx="";for(int i=0;i<4;i++)if(cur==kGroups[i]){nx=i+1<4?kGroups[i+1]:"";break;}}manager.updateMeta(a->id,[&](Meta&m){m.group=nx;});setToast(nx.empty()?"Đã bỏ nhóm":"Nhóm: "+nx);}break;
    case 3:if(!needApp())return;renameId_=a->id;osk_.begin(a->name);oskPurpose_=2;oskOn_=true;menu_=false;return;
    case 4:if(!needApp())return;if(manager.moveApp(cachedApps_,a->id,-1)){followId_=a->id;setToast("Đã chuyển lên");}else setToast("Không chuyển được (đầu danh sách hoặc khác nhóm ★)");break;
    case 5:if(!needApp())return;if(manager.moveApp(cachedApps_,a->id,+1)){followId_=a->id;setToast("Đã chuyển xuống");}else setToast("Không chuyển được (cuối danh sách hoặc khác nhóm ★)");break;
    case 6:if(!needApp())return;{std::string msg;manager.toggleHidden(*a,msg);setToast(msg);}menu_=false;break;
    case 7:osk_.begin(search_);oskPurpose_=1;oskOn_=true;menu_=false;return;
    case 8:groupFilter_=(groupFilter_+1)%6;cursor_=0;scroll_=0;setToast(std::string("Lọc: ")+kFilters[groupFilter_]);break;
    case 9:grid_=!grid_;saveSettings();cursor_=0;scroll_=0;setToast(grid_?"Dạng lưới":"Dạng danh sách");menu_=false;break;
  }
  lastScan_=0;
}
void UI::startTool(const std::string&cmd,const std::string&title){
  if(toolPid_>0){setToast("Một công cụ khác đang chạy, đợi xong đã");return;}
  std::string script=appHome()+"/scripts/tools.sh";if(access(script.c_str(),R_OK)!=0){setToast("Thiếu scripts/tools.sh");return;}
  std::string out=appHome()+"/tools.out";
  pid_t pid=fork();
  if(pid==0){int nul=::open("/dev/null",O_RDONLY);if(nul>=0)dup2(nul,0);int fd=::open(out.c_str(),O_WRONLY|O_CREAT|O_TRUNC,0644);if(fd>=0){dup2(fd,1);dup2(fd,2);}
    setenv("ONEALL_HOME",appHome().c_str(),1);execl("/bin/sh","sh",script.c_str(),cmd.c_str(),(char*)nullptr);_exit(127);}
  if(pid<0){setToast("Không chạy được công cụ");return;}
  toolPid_=pid;toolTitle_=title;setToast("Đang chạy: "+title+"...",8000);
}
void UI::pollTool(){
  if(toolPid_<=0)return;
  int st=0;if(waitpid(toolPid_,&st,WNOHANG)!=toolPid_)return;toolPid_=-1;lastScan_=0;lastSnapshot_=0;
  showFile(toolTitle_,appHome()+"/tools.out",300,false);
}
void UI::showFile(const std::string&title,const std::string&path,int tail,bool atEnd){
  report_.clear();std::ifstream f(path,std::ios::binary);
  if(!f){report_.push_back("Chưa có file: "+path);}
  else{
    f.seekg(0,std::ios::end);std::streamoff sz=f.tellg();std::streamoff off=sz>65536?sz-65536:0;f.seekg(off);
    std::string data((std::istreambuf_iterator<char>(f)),{});if(off>0){auto p=data.find('\n');if(p!=std::string::npos)data.erase(0,p+1);}
    std::vector<std::string> lines;std::string cur;for(char ch:data){if(ch=='\n'){lines.push_back(cur);cur.clear();}else if(ch!='\r')cur.push_back(ch);}if(!cur.empty())lines.push_back(cur);
    if((int)lines.size()>tail)lines.erase(lines.begin(),lines.end()-tail);
    for(const auto&ln:lines){ // ngắt dòng theo ký tự UTF-8, 76 cột
      size_t i=0;if(ln.empty()){report_.push_back("");continue;}
      while(i<ln.size()){size_t j=i;int cols=0;while(j<ln.size()&&cols<76){unsigned char c=(unsigned char)ln[j];size_t l=c<0x80?1:(c>>5)==6?2:(c>>4)==14?3:4;j=std::min(ln.size(),j+l);++cols;}report_.push_back(ln.substr(i,j-i));i=j;}
    }
  }
  if(report_.empty())report_.push_back("(file rỗng)");
  detail_=true;detailKind_=1;viewerTitle_=title;reportScroll_=atEnd?std::max(0,(int)report_.size()-12):0;
}
void UI::toolAction(int row){
  auto rows=toolRows();if(row<0||row>=(int)rows.size())return;const ToolRow&t=kTools[row];
  if(t.kind==2){std::string p=t.cmd[0]=='@'?sdRoot()+"/"+(t.cmd+1):appHome()+"/"+t.cmd;showFile(t.title,p,300,true);return;}
  std::string cmd=t.cmd;
  if(cmd=="autostart"){if(!startsDirOk_){setToast("Firmware không có System/starts: không bật được");return;}cmd=autostartOn_?"autostart_off":"autostart_on";}
  if(t.kind==1){pendingTool_=cmd;pendingToolTitle_=rows[row].first;pendingToolHelp_=rows[row].second.size()>48?"Xem kết quả sau khi chạy; có thể hoàn tác.":rows[row].second;confirm_=true;confirmKind_=8;confirmYes_=false;return;}
  startTool(cmd,rows[row].first);
}
void UI::renderTools(){
  auto rows=toolRows();text("Công cụ sửa lỗi, sao lưu và xem log. Việc thay đổi file đều có hộp xác nhận.",56,174,TH.text2,16);
  int first=std::min(scroll_,std::max(0,(int)rows.size()-5));
  for(int i=first;i<(int)rows.size()&&i<first+5;i++){SDL_Rect r{52,195+(i-first)*76,916,64};panel(r,13,i==cursor_?TH.sel:TH.card);text(i==cursor_?"›":"·",r.x+18,r.y+18,i==cursor_?TH.accent:TH.muted,22);text(rows[i].first,r.x+54,r.y+9,TH.text,18);text(shortName(rows[i].second,92),r.x+54,r.y+37,TH.muted,14);}
  text("Mục "+std::to_string(cursor_+1)+"/"+std::to_string(rows.size())+"  ·  RetroArch: chỉ chẩn đoán/khôi phục, không áp bản vá Smart Pro S (A523).",62,590,TH.muted,15);
}
void UI::renderOverlays(){
  if(menu_){
    auto items=menuItems(viewApps_);int n=(int)items.size();SDL_Rect box{232,140,560,100+n*40};panel({0,0,1024,768},0,C(0,0,0,150));panel(box,18,TH.modal);
    std::string who=cursor_>=0&&cursor_<(int)viewApps_.size()?viewApps_[cursor_].name:"(không có app)";text("TÙY CHỌN APP  ·  "+shortName(who,30),box.x+24,box.y+18,TH.accent,19);
    for(int i=0;i<n;i++){SDL_Rect r{box.x+14,box.y+56+i*40,box.w-28,36};if(i==menuCursor_)panel(r,10,TH.sel2);text(shortName(items[i],60),r.x+16,r.y+8,i==menuCursor_?TH.textHi:TH.text,17);}
    text("A chọn     B/X đóng",box.x+24,box.y+box.h-26,TH.muted,14);
  }
  if(oskOn_){
    panel({0,0,1024,768},0,C(0,0,0,185));SDL_Rect box{96,120,832,500};panel(box,20,TH.modal);
    text(oskPurpose_==1?"TÌM APP":oskPurpose_==3?"HỎI CHIM ATHU  (gõ Telex để có dấu)":oskPurpose_==4?"ĐẶT TÊN CHO CON VẬT  (để trống = tên mặc định)":"ĐỔI TÊN HIỂN THỊ  (để trống = dùng tên gốc)",box.x+28,box.y+18,TH.accent,19);
    panel({box.x+28,box.y+58,box.w-56,48},12,TH.key);text(shortName(osk_.text,52)+"_",box.x+44,box.y+70,TH.textHi,21);text(osk_.telex?"Telex: BẬT":"Telex: TẮT",box.x+box.w-196,box.y+73,osk_.telex?TH.accent:TH.muted,16);
    for(int rr=0;rr<5;rr++){auto k=osk_.row(rr);int n=(int)k.size();int kw=rr==4?96:70,gap=rr==4?4:6;int totalW=n*(kw+gap);int x0=box.x+(box.w-totalW)/2;
      for(int cc=0;cc<n;cc++){SDL_Rect kr{x0+cc*(kw+gap),box.y+126+rr*62,kw,54};bool cur=rr==osk_.r&&cc==osk_.c;panel(kr,10,cur?TH.selStrong:TH.key);text(k[cc],kr.x+(rr==4?10:24),kr.y+14,cur?TH.textHi:TH.text,rr==4?16:21);}}
    text("A nhập   B xóa lùi (rỗng = hủy)   X Shift   Y Dấu cách   L1 Telex   SELECT ký hiệu   START xong",box.x+28,box.y+box.h-34,TH.muted,14);
  }
}

// ---------------------------------------------------------------- widget Nghe nhạc (Dashboard)
// Đường dẫn dữ liệu của app Nghe nhạc (Relax/Music/data). Chỉ dùng file text đơn giản, không có JSON.
static std::string musicDataDir(){return appHome()+"/Relax/Music/data";}

// Cắt chuỗi UTF-8 không vỡ ký tự (không cắt giữa byte tiếp theo của một ký tự).
static std::string clipUtf8(const std::string&s,std::size_t maxBytes){
  if(s.size()<=maxBytes)return s;
  std::size_t n=maxBytes;
  while(n>0&&(static_cast<unsigned char>(s[n])&0xC0)==0x80)--n;
  return s.substr(0,n)+"...";
}

void UI::readNowPlaying(){
  Uint32 t=SDL_GetTicks();if(nowRead_&&t-nowRead_<400)return;nowRead_=t;
  nowAvail_=false;
  if(!musicAlive())return;                       // v1.8.0: không có tiến trình giữ mpv (đã thoát/chết) thì bỏ qua now.txt cũ
  std::ifstream f(musicDataDir()+"/now.txt");if(!f)return;
  std::string title,artist,state,pos,dur,cover;
  std::getline(f,title);std::getline(f,artist);std::getline(f,state);std::getline(f,pos);std::getline(f,dur);std::getline(f,cover);
  while(!cover.empty()&&(cover.back()=='\r'||cover.back()==' '))cover.pop_back();
  if(title.empty()||state=="none"||state.empty())return;
  nowTitle_=title;nowArtist_=artist;nowState_=state;nowCover_=cover;
  nowPos_=pos.empty()?0:std::atoi(pos.c_str());nowDur_=dur.empty()?0:std::atoi(dur.c_str());
  if(nowPos_!=nowPosPrev_||state!=nowPrevState_){nowTickAt_=t;nowPosPrev_=nowPos_;nowPrevState_=state;} // mốc để thanh tiến trình chạy mượt giữa 2 lần đọc
  nowAvail_=true;
}

void UI::sendMusicCmd(const std::string& cmd){
  ctlFlashAt_=SDL_GetTicks();ctlKind_=cmd=="prev"?-1:(cmd=="next"?1:0);
  std::error_code ec;std::filesystem::create_directories(musicDataDir(),ec);
  std::string tmp=musicDataDir()+"/control.tmp";
  {std::ofstream o(tmp);if(!o)return;o<<cmd<<"\n";}
  std::filesystem::rename(tmp,musicDataDir()+"/control.txt",ec);   // ghi xong mới đổi tên: app không đọc file dở
}

// v1.8.0: app Nghe nhạc / dịch vụ nền ghi data/player.pid; còn sống khi /proc/<pid> tồn tại.
bool UI::musicAlive(){
  std::ifstream f(musicDataDir()+"/player.pid");long pid=0;if(!(f>>pid)||pid<=1)return false;
  std::error_code ec;return std::filesystem::exists("/proc/"+std::to_string(pid),ec);
}
// Bật dịch vụ phát nhạc nền (Relax/Music/launch.sh bg): mpv không cửa sổ + ui.py --daemon, phát tiếp bài gần nhất (data/last.json).
bool UI::startMusicService(bool autoplay){
  const std::string dir=appHome()+"/Relax/Music",script=dir+"/launch.sh";
  std::error_code ec;if(!std::filesystem::is_regular_file(script,ec))return false;
  pid_t c=fork();if(c<0)return false;
  if(c==0){ // fork đôi: tiến trình nền không còn là con của One All (không thành zombie), sống tiếp khi mở app khác
    pid_t g=fork();if(g<0)_exit(1);if(g>0)_exit(0);
    setsid();int nul=::open("/dev/null",O_RDWR);if(nul>=0){dup2(nul,0);dup2(nul,1);dup2(nul,2);}
    if(chdir(dir.c_str())!=0)_exit(126);
    setenv("MUSIC_AUTOPLAY",autoplay?"1":"0",1);
    execl("/bin/sh","sh",script.c_str(),"bg",(char*)nullptr);_exit(127);}
  int st=0;waitpid(c,&st,0);return true;
}
// A trên thẻ Nghe nhạc (Dashboard): không mở app. Đang phát -> tạm dừng, đang tạm dừng -> phát tiếp, chưa chạy -> bật dịch vụ nền phát bài gần nhất.
// v1.8.3: có ít nhất một file nhạc trong thư mục Music trên thẻ (quét nông, có giới hạn để không treo máy).
static bool musicRootHasAudio(){
  static const char* const kExt[]={".mp3",".flac",".ogg",".m4a",".aac",".wav",".opus"};
  std::error_code ec;
  const std::filesystem::path root="/mnt/SDCARD/Music";
  if(!std::filesystem::is_directory(root,ec))return false;
  int seen=0;
  std::filesystem::recursive_directory_iterator it(root,std::filesystem::directory_options::skip_permission_denied,ec),end;
  for(;!ec&&it!=end;it.increment(ec)){
    if(++seen>20000)break;
    if(!it->is_regular_file(ec))continue;
    std::string ext=it->path().extension().string();
    for(auto& c:ext)c=(char)std::tolower((unsigned char)c);
    for(const char* e:kExt)if(ext==e)return true;
  }
  return false;
}
void UI::playFromDash(AppManager& manager){
  (void)manager;nowRead_=0;readNowPlaying();
  if(nowAvail_){const bool wasPaused=nowState_=="pause";sendMusicCmd(wasPaused?"play":"toggle");setToast(wasPaused?"Phát tiếp":"Tạm dừng");return;}
  // Chưa phát bao giờ (không có last.json) thì phát theo thứ tự từ thư mục Music; đã có bài thì tiếp tục bài gần nhất.
  if(!musicRootHasAudio()){setToast("Không thấy nhạc trong thẻ Music. Bấm R3 để tìm nhạc trên mạng");return;}
  setToast(startMusicService(true)?"Đang phát nhạc trong thẻ Music...":"Không bật được trình phát nhạc nền");
}
bool UI::openMusic(AppManager& manager){
  for(const auto& a:relaxItems_){
    if(a.id=="Music"){std::string msg;launchPid_=manager.launchBuiltin(a,msg);setToast(msg);return true;}
  }
  setToast("Chưa có app Nghe nhạc trong thư mục Relax");
  return false;
}

void UI::drawMusicStrip(SDL_Rect box){
  // Widget Nghe nhạc: thẻ bo góc, avatar tròn, tên bài + ca sĩ, thanh tiến trình, nút gợi ý.
  readNowPlaying();
  const SDL_Color kAcc{254,44,85,255}, kAcc2{37,244,238,255};
  SDL_Rect r=box;
  panel(r,16,TH.card);
  if(!nowAvail_){
    SDL_Rect av{r.x+14,r.y+10,44,44};panel(av,22,TH.muted);
    text("Nghe nhạc: chưa phát bài nào",r.x+72,r.y+22,TH.text2,18);
    text("A Phát nhạc",r.x+r.w-170,r.y+22,TH.muted,16);
    return;
  }
  const bool paused=(nowState_=="pause");
  SDL_Rect av{r.x+14,r.y+10,44,44};panel(av,22,paused?TH.muted:kAcc);
  text(paused?"II":">",av.x+(paused?12:17),av.y+12,TH.text,18);
  std::string head=clipUtf8(nowTitle_,48);
  text(head,r.x+72,r.y+10,TH.text,18);
  if(!nowArtist_.empty())text(clipUtf8(nowArtist_,52),r.x+72,r.y+32,TH.muted,14);
  // thoi gian canh phai
  auto fmt=[](int sec){char b[16];std::snprintf(b,sizeof b,"%d:%02d",sec/60,sec%60);return std::string(b);};
  std::string tm=fmt(nowPos_)+" / "+fmt(nowDur_);
  text(tm,r.x+r.w-330,r.y+10,TH.muted,14);
  // thanh tien trinh (nen + phan da chay)
  SDL_Rect track{r.x+72,r.y+r.h-12,r.w-272,4};   // chua cho goi y nut o ben phai
  panel(track,2,TH.key);
  if(nowDur_>0){
    double f=std::min(1.0,std::max(0.0,double(nowPos_)/double(nowDur_)));
    SDL_Rect fill{track.x,track.y,int(track.w*f),track.h};
    if(fill.w>0)panel(fill,2,kAcc2);
  }
  // goi y nut (widget cho X va A)
  text("X Phát/Dừng",r.x+r.w-170,r.y+30,TH.muted,14);
  text("A Phát/Dừng",r.x+r.w-170+2,r.y+46,TH.muted,14);
}

// ---- Hàm vẽ phụ cho widget Nghe nhạc (v1.6.6). Toạ độ truyền vào đã gồm độ lệch cuộn.
namespace {
SDL_Color hsvc(double h,double sat,double v,int a=255){
  h=std::fmod(h,360.0);if(h<0)h+=360.0;
  double c=v*sat,x=c*(1-std::fabs(std::fmod(h/60.0,2.0)-1)),m=v-c,r=0,g=0,b=0;
  switch((int)(h/60.0)){case 0:r=c;g=x;break;case 1:r=x;g=c;break;case 2:g=c;b=x;break;case 3:g=x;b=c;break;case 4:r=x;b=c;break;default:r=c;b=x;}
  return SDL_Color{(Uint8)((r+m)*255),(Uint8)((g+m)*255),(Uint8)((b+m)*255),(Uint8)a};
}
SDL_Color lerpc(SDL_Color a,SDL_Color b,double t){
  auto m=[&](Uint8 x,Uint8 y){return (Uint8)(x+(y-x)*t);};
  return SDL_Color{m(a.r,b.r),m(a.g,b.g),m(a.b,b.b),m(a.a,b.a)};
}
void fillCircleRaw(SDL_Renderer*rd,int cx,int cy,int rad,SDL_Color c){
  if(rad<=0)return;SDL_SetRenderDrawColor(rd,c.r,c.g,c.b,c.a);
  for(int dy=-rad;dy<=rad;dy++){int dx=(int)std::sqrt((double)rad*rad-(double)dy*dy+0.5);SDL_RenderDrawLine(rd,cx-dx,cy+dy,cx+dx,cy+dy);}
}
void ringRaw(SDL_Renderer*rd,int cx,int cy,int rad,SDL_Color c){
  if(rad<=0)return;SDL_SetRenderDrawColor(rd,c.r,c.g,c.b,c.a);
  std::vector<SDL_Point> pts;pts.reserve((size_t)rad*8);
  int x=rad,y=0,err=1-rad;
  while(x>=y){
    const int px[8]={x,y,-y,-x,-x,-y,y,x},py[8]={y,x,x,y,-y,-x,-x,-y};
    for(int i=0;i<8;i++)pts.push_back(SDL_Point{cx+px[i],cy+py[i]});
    ++y;if(err<0)err+=2*y+1;else{--x;err+=2*(y-x)+1;}
  }
  SDL_RenderDrawPoints(rd,pts.data(),(int)pts.size());
}
// Hình chữ nhật bo góc tô gradient dọc (top -> bot)
void gradRoundRaw(SDL_Renderer*rd,SDL_Rect r,int rad,SDL_Color top,SDL_Color bot){
  rad=std::clamp(rad,0,std::min(r.w/2,r.h/2));
  for(int y=0;y<r.h;y++){
    SDL_Color c=lerpc(top,bot,r.h>1?double(y)/(r.h-1):0.0);
    int inset=0,d=0;if(y<rad)d=rad-y;else if(y>=r.h-rad)d=y-(r.h-rad-1);
    if(d>0)inset=rad-(int)std::sqrt((double)rad*rad-(double)d*d);
    SDL_SetRenderDrawColor(rd,c.r,c.g,c.b,c.a);SDL_RenderDrawLine(rd,r.x+inset,r.y+y,r.x+r.w-1-inset,r.y+y);
  }
}
// Tam giác đặc cân, đáy dọc, tip hướng phải/trái. x = mép trái hộp bao, cy = tâm dọc.
void triRaw(SDL_Renderer*rd,int x,int cy,int w,int h,bool right,SDL_Color c){
  SDL_SetRenderDrawColor(rd,c.r,c.g,c.b,c.a);
  for(int i=0;i<=w;i++){int half=(int)(h/2.0*(1.0-double(i)/w)+0.5);int xx=right?x+i:x+w-i;SDL_RenderDrawLine(rd,xx,cy-half,xx,cy+half);}
}
}  // namespace

void UI::drawMusicCard(SDL_Rect box){
  // Thẻ Nghe nhạc lớn (gộp từ 1.6.6, v1.7.3 bỏ đĩa quay): gradient theo màu bài hát, ảnh bìa tĩnh, EQ nhảy, thanh tiến trình mượt,
  // nút Trước / Phát-Dừng / Sau. Co giãn theo `box` (khuyến nghị 916x268; cao tối thiểu ~160). dyOff_ lo phần cuộn.
  readNowPlaying();
  SDL_Renderer* rd=renderer_;if(!rd)return;
  const SDL_Rect r=box;
  const int oy=dyOff_;const Uint32 now=SDL_GetTicks();const double tsec=now/1000.0;
  const double k=std::clamp(r.h/268.0,0.6,1.0);                     // hệ số co theo chiều cao
  auto sc=[&](int v){return (int)std::lround(v*k);};
  const bool avail=nowAvail_,paused=avail&&nowState_=="pause",playing=avail&&!paused;
  // màu chủ đạo sinh từ tên bài (ổn định giữa các lần mở)
  unsigned hsh=2166136261u;for(unsigned char ch:nowTitle_+nowArtist_)hsh=(hsh^ch)*16777619u;
  const double hue=avail?double(hsh%360):215.0;
  const SDL_Color top=avail?hsvc(hue,0.55,paused?0.30:0.42):SDL_Color{34,42,60,255};
  const SDL_Color bot=avail?hsvc(hue+35,0.60,paused?0.14:0.20):SDL_Color{16,20,32,255};
  const SDL_Color acc=avail?hsvc(hue,0.50,1.0):TH.accent;
  const SDL_Color acc2=avail?hsvc(hue+45,0.45,1.0):TH.info;
  const SDL_Color white{245,247,252,255},subtle{190,200,220,255},faint{150,162,186,255};
  gradRoundRaw(rd,SDL_Rect{r.x,r.y+oy,r.w,r.h},22*TH.radiusPct/100,top,bot);
  auto rect=[&](int x,int y,int w,int h,SDL_Color c){SDL_SetRenderDrawBlendMode(rd,SDL_BLENDMODE_BLEND);SDL_SetRenderDrawColor(rd,c.r,c.g,c.b,c.a);SDL_Rect q{x,y+oy,w,h};SDL_RenderFillRect(rd,&q);};
  auto circ=[&](int x,int y,int rr,SDL_Color c){fillCircleRaw(rd,x,y+oy,rr,c);};

  // ---------------- ảnh bìa bên trái (tĩnh, không quay)
  const int S=std::min(sc(192),r.h-24),ax=r.x+28,ay=r.y+(r.h-S)/2;
  // ảnh bìa lấy từ tag file nhạc (ID3/FLAC/M4A), ảnh cùng thư mục hoặc ảnh tải về: nạp 1 lần mỗi khi đổi bài
  if(nowCover_!=coverLoaded_){
    coverLoaded_=nowCover_;
    if(coverTex_){SDL_DestroyTexture(coverTex_);coverTex_=nullptr;}
    if(!nowCover_.empty()){
      Image im;std::string err;
      if(loadBackgroundFile(musicDataDir()+"/cover.img",160,160,im,err)&&im.w==160&&im.h==160){
        coverTex_=textureFromImage(im);if(coverTex_)SDL_SetTextureBlendMode(coverTex_,SDL_BLENDMODE_BLEND);
      }
    }
  }
  circ(ax+S/2,ay+S/2,S/2+sc(14),SDL_Color{acc.r,acc.g,acc.b,(Uint8)(avail?10:4)});       // quầng sáng nhẹ
  gradRoundRaw(rd,SDL_Rect{ax-2,ay-2+oy,S+4,S+4},14*TH.radiusPct/100,SDL_Color{0,0,0,90},SDL_Color{0,0,0,90}); // viền tối
  if(avail&&coverTex_){
    SDL_Rect dst{ax,ay+oy,S,S};SDL_RenderCopy(rd,coverTex_,nullptr,&dst);
  }else{
    gradRoundRaw(rd,SDL_Rect{ax,ay+oy,S,S},12*TH.radiusPct/100,avail?hsvc(hue,0.62,0.88):SDL_Color{70,82,108,255},avail?hsvc(hue+35,0.7,0.55):SDL_Color{44,52,72,255});
    if(avail&&!nowTitle_.empty()){                                                         // chữ cái đầu của bài
      unsigned char c0=(unsigned char)nowTitle_[0];size_t n=c0<0x80?1:((c0>>5)==6?2:((c0>>4)==14?3:4));
      std::string letter=nowTitle_.substr(0,std::min(n,nowTitle_.size()));if(n==1)letter[0]=(char)std::toupper(c0);
      int tw=textWidth(letter,56);text(letter,ax+S/2-tw/2,ay+S/2-34,hsvc(hue,0.65,0.20),56);
    }else{int tw=textWidth("♪",56);text("♪",ax+S/2-tw/2,ay+S/2-34,SDL_Color{255,255,255,110},56);}
  }

  // ---------------- khu vực bên phải
  const int x0=ax+S+32,x1=r.x+r.w-30,wR=std::max(60,x1-x0);
  // nhãn trạng thái + EQ
  circ(x0+5,r.y+sc(34),5,playing?acc:faint);
  text(playing?"ĐANG PHÁT":(paused?"TẠM DỪNG":"NGHE NHẠC"),x0+20,r.y+sc(24),playing?acc:subtle,16);
  for(int i=0;i<5;i++){
    int h=playing?(int)(5+17*(0.5+0.5*std::sin(tsec*(3.1+i*0.9)+i*1.7))):4;
    rect(x1-46+i*10,r.y+sc(44)-h,6,h,playing?acc:SDL_Color{255,255,255,60});
  }
  // tên bài + ca sĩ (cắt gọn theo bề rộng thật, có cache)
  const std::string title=avail?nowTitle_:std::string("Chưa phát bài nào");
  const std::string artist=avail?nowArtist_:std::string("Bấm A để mở Nghe nhạc và chọn bài hát");
  {
    auto fitTo=[&](const std::string&src,int size,int maxW,std::string&cs,std::string&co)->const std::string&{
      if(cs==src&&!co.empty())return co;cs=src;std::string t=src;
      if(textWidth(t,size)>maxW){while(!t.empty()){size_t n=t.size()-1;while(n>0&&(static_cast<unsigned char>(t[n])&0xC0)==0x80)--n;t.resize(n);if(textWidth(t+"...",size)<=maxW){t+="...";break;}}}
      co=t;return co;};
    text(fitTo(title,32,wR,fitTitleSrc_,fitTitle_),x0,r.y+sc(54),white,32);
    if(!artist.empty())text(fitTo(artist,20,wR,fitArtistSrc_,fitArtist_),x0,r.y+sc(100),subtle,20);
  }
  // thanh tiến trình (nội suy giữa các lần đọc để chạy mượt)
  double p=avail?double(nowPos_):0.0;
  if(playing)p+=std::min(1.0,(now-nowTickAt_)/1000.0);
  if(nowDur_>0)p=std::min(p,double(nowDur_));
  const int by=r.y+sc(150);
  rect(x0,by,wR,10,SDL_Color{255,255,255,40});
  if(avail&&nowDur_>0){
    double f=std::clamp(p/double(nowDur_),0.0,1.0);int fw=std::max(10,(int)(wR*f));
    for(int i=0;i<fw;i++){SDL_Color c=lerpc(acc,acc2,double(i)/std::max(1,wR));SDL_SetRenderDrawColor(rd,c.r,c.g,c.b,255);SDL_RenderDrawLine(rd,x0+i,by+oy+1,x0+i,by+oy+8);}
    circ(x0+fw,by+5,9,SDL_Color{0,0,0,60});circ(x0+fw,by+5,7,white);
  }
  auto fmt=[](int sec){if(sec<0)sec=0;char b[16];std::snprintf(b,sizeof b,"%d:%02d",sec/60,sec%60);return std::string(b);};
  text(fmt((int)p),x0,r.y+sc(166),subtle,16);
  {std::string d=fmt(nowDur_);text(d,x1-textWidth(d,16),r.y+sc(166),subtle,16);}

  // nút điều khiển: Trước / Phát-Dừng / Sau
  const int xc=x0+wR/2,cyc=r.y+sc(212),gap=std::min(110,wR/3);
  const SDL_Color ic=avail?white:SDL_Color{255,255,255,70};
  const int cp=xc-gap,cn=xc+gap;
  rect(cp-12,cyc-11,3,22,ic);triRaw(rd,cp-7,cyc+oy,18,22,false,ic);
  triRaw(rd,cn-11,cyc+oy,18,22,true,ic);rect(cn+9,cyc-11,3,22,ic);
  circ(xc,cyc,27,avail?white:SDL_Color{255,255,255,50});
  const SDL_Color dark=avail?hsvc(hue,0.6,0.25):SDL_Color{40,48,66,255};
  if(playing){rect(xc-11,cyc-12,7,24,dark);rect(xc+4,cyc-12,7,24,dark);}
  else triRaw(rd,xc-8,cyc+oy,22,26,true,dark);
  // nháy vòng sáng khi vừa bấm
  if(ctlFlashAt_&&now-ctlFlashAt_<280){
    double t=double(now-ctlFlashAt_)/280.0;int bx=ctlKind_<0?cp:(ctlKind_>0?cn:xc);int base=ctlKind_==0?27:20;
    SDL_Color fc=acc;fc.a=(Uint8)(220*(1.0-t));ringRaw(rd,bx,cyc+oy,base+(int)(10*t),fc);ringRaw(rd,bx,cyc+oy,base+1+(int)(10*t),fc);
  }
  {const std::string full="Trái  Bài trước        A / X  Phát/Dừng        Phải  Bài sau        R3  Mở app Nghe nhạc";
   const std::string shortH="A/X Phát/Dừng   R3 Mở app";
   text(textWidth(full,14)<=wR?full:shortH,x0,r.y+sc(246),faint,14);}
}

// ---------------------------------------------------------------- khung widget Dashboard (bước 1)
// File dashboard.layout (cạnh One All): mỗi dòng một widget, '#' là chú thích:
//   music <x> <y> <w> <h>               dải Nghe nhạc
//   app <thư_mục_app> <x> <y> <w> <h>   icon + tên + trạng thái của một app
// Tọa độ theo màn hình 1024x768. Không có file -> chế độ ô tự động (Dashboard cuộn được, thẻ nhạc + thẻ mọi app).
namespace {
struct DashWidget{std::string kind,arg;SDL_Rect box;bool big{false};};
constexpr int kScreenW=1024,kScreenH=768,kMaxWidgets=8,kMinW=120,kMinH=40;

std::vector<DashWidget> parseDashLayout(const std::string& text){
  std::vector<DashWidget> out;
  std::istringstream in(text);std::string line;
  while(std::getline(in,line)&&(int)out.size()<kMaxWidgets){
    if(!line.empty()&&line.back()=='\r')line.pop_back();
    if(line.empty()||line[0]=='#')continue;
    std::istringstream ls(line);std::string kind;ls>>kind;
    DashWidget w;w.kind=kind;
    if(kind=="music"){
      if(!(ls>>w.box.x>>w.box.y>>w.box.w>>w.box.h))continue;
      std::string mode;if(ls>>mode)w.big=(mode=="big");       // "music x y w h big" = the nhac lon kieu dia than
    }else if(kind=="app"){
      if(!(ls>>w.arg>>w.box.x>>w.box.y>>w.box.w>>w.box.h))continue;
    }else if(kind=="auto"){out.push_back(w);continue;}   // "auto" = che do o tu dong (cuon + the cho moi app), khong can toa do
    else continue;                          // loai la: bo qua
    // gioi han trong man hinh, cỡ toi thieu
    if(w.box.w<kMinW||w.box.h<kMinH)continue;
    w.box.x=std::max(0,std::min(w.box.x,kScreenW-w.box.w));
    w.box.y=std::max(0,std::min(w.box.y,kScreenH-w.box.h));
    out.push_back(w);
  }
  return out;
}

std::vector<DashWidget> defaultDashLayout(){
  return {DashWidget{"auto","",SDL_Rect{0,0,kScreenW,kScreenH}}};   // mac dinh: Dashboard cuon (the nhac lon + the he thong + the moi app)
}
}  // namespace

// Doc lai file bố cục moi 2 giay (sua file la thay ngay, khong can khoi dong lai).
static std::vector<DashWidget> g_dashLayout;
static Uint32 g_dashLayoutRead=0;
static bool g_dashLayoutLoaded=false;

static void refreshDashLayout(){
  Uint32 t=SDL_GetTicks();
  if(g_dashLayoutLoaded&&t-g_dashLayoutRead<2000)return;
  g_dashLayoutRead=t;g_dashLayoutLoaded=true;
  std::string text;
  std::ifstream f(appHome()+"/dashboard.layout");
  if(f){std::ostringstream ss;ss<<f.rdbuf();text=ss.str();}
  g_dashLayout=text.empty()?defaultDashLayout():parseDashLayout(text);
  if(!text.empty()&&g_dashLayout.empty())g_dashLayout=defaultDashLayout();   // file hong -> mac dinh
}
bool UI::dashAuto(){refreshDashLayout();for(const auto&w:g_dashLayout)if(w.kind=="auto")return true;return false;}
bool UI::dashHasMusic(){refreshDashLayout();for(const auto&w:g_dashLayout)if(w.kind=="music"||w.kind=="auto")return true;return false;}

void UI::drawDashWidgets(const std::vector<AppEntry>& apps){
  refreshDashLayout();
  for(const auto& w:g_dashLayout){
    if(w.kind=="music"){if(w.big)drawMusicCard(w.box);else drawMusicStrip(w.box);continue;}
    if(w.kind=="app"){
      const AppEntry* found=nullptr;
      for(const auto& a:apps)if(a.id==w.arg){found=&a;break;}
      if(!found)for(const auto& a:relaxItems_)if(a.id==w.arg){found=&a;break;}   // TikTok, Giai tri, Nghe nhac (Relax/)
      if(found)drawAppWidget(*found,w.box);
      else{panel(w.box,14,TH.card);text("Không tìm thấy app: "+clipUtf8(w.arg,40),w.box.x+14,w.box.y+w.box.h/2-9,TH.muted,14);}
    }
  }
}

// Du lieu song cua app (spec): <app>/data/widget.txt (hoac <app>/widget.txt), dang key=value:
//   title=  sub=  value=  progress=pos/tong  ts=
// Khong co file hoac khong doc duoc -> rong.
struct WidgetData{std::string title,sub,value;bool hasProgress{false};double frac{0.0};};

static WidgetData parseWidgetKv(std::istream& in){
  WidgetData w;std::string line;
  while(std::getline(in,line)){
    if(!line.empty()&&line.back()=='\r')line.pop_back();
    auto eq=line.find('=');if(eq==std::string::npos)continue;
    std::string k=line.substr(0,eq),v=line.substr(eq+1);
    if(k=="title")w.title=v.substr(0,80);
    else if(k=="sub")w.sub=v.substr(0,80);
    else if(k=="value")w.value=v.substr(0,20);
    else if(k=="progress"){
      auto sl=v.find('/');
      if(sl!=std::string::npos){
        double pos=std::atof(v.substr(0,sl).c_str()),tot=std::atof(v.substr(sl+1).c_str());
        if(tot>0){w.hasProgress=true;w.frac=std::min(1.0,std::max(0.0,pos/tot));}
      }
    }
  }
  return w;
}

static WidgetData readWidgetData(const std::string& appPath){
  std::ifstream f(appPath+"/data/widget.txt");
  if(!f)f.open(appPath+"/widget.txt");
  if(!f)return WidgetData{};
  return parseWidgetKv(f);
}

void UI::drawAppWidget(const AppEntry& a, SDL_Rect box){
  panel(box,14,TH.card);
  int S=std::min(48,box.h-16);
  drawIcon(a,box.x+12,box.y+(box.h-S)/2,S,false);
  int tx=box.x+12+S+12;
  WidgetData w=readWidgetData(a.path);
  bool live=!w.title.empty()||!w.sub.empty();
  text(clipUtf8(a.name,30),tx,box.y+8,TH.text,18);
  if(live){
    if(!w.sub.empty())text(clipUtf8(w.sub,46),tx,box.y+30,TH.text2,14);
    if(!w.value.empty())text(clipUtf8(w.value,40),tx,box.y+48,TH.muted,13);
    if(w.hasProgress){                       // thanh tien trinh thay cho dong chu
      int bw=box.w-(tx-box.x)-16;
      panel({tx,box.y+box.h-16,bw,6},3,TH.key);
      int fw=int(bw*w.frac);
      if(fw>0)panel({tx,box.y+box.h-16,fw,6},3,TH.text);
    }
  }else{
    text(a.hidden?"Đã ẩn · A mở":"Lối tắt · A mở",tx,box.y+box.h-24,a.hidden?TH.muted:TH.text2,14);
  }
}
// ---------------------------------------------------------------- widget tự tạo cho mọi app (Dashboard, v1.6.6)
int UI::dashLimit() const{
  const int n=(int)dashTiles_.size();const int bottom=n?936+((n+2)/3)*124-12:936;
  return std::max(0,bottom+8-672);
}
// Dựng lại danh sách thẻ: app Relax (trừ Nghe nhạc, đã có widget lớn) + mọi app đã cài, bỏ app đang ẩn và chính One All.
void UI::rebuildDashTiles(){
  std::string curId=dashCur_>=0&&dashCur_<(int)dashTiles_.size()?dashTiles_[dashCur_].app.id:std::string();
  dashTiles_.clear();std::set<std::string> seen;
  {DashTile gt;gt.app.id="__guard__";gt.app.name="Tổng quản";gt.guard=true;dashTiles_.push_back(gt);}   // thẻ Tổng quản: luôn là thẻ đầu, cùng cấp thẻ app
  for(const auto&a:relaxItems_){if(a.id=="Music"||!seen.insert(a.id).second)continue;dashTiles_.push_back(DashTile{a,true});}
  const size_t firstNormal=dashTiles_.size();
  for(const auto&a:cachedApps_){
    if(dashTiles_.size()>=36)break;                       // giới hạn để máy 1 GB RAM không nặng
    const std::string l=lowerA(a.id);if(a.hidden||l.rfind("oneall",0)==0||l.rfind("one_all",0)==0)continue;
    if(!seen.insert(a.id).second)continue;dashTiles_.push_back(DashTile{a,false});
  }
  std::stable_partition(dashTiles_.begin()+firstNormal,dashTiles_.end(),[](const DashTile&t){return t.app.fav;}); // ★ yêu thích lên trước
  if(!curId.empty()){int f=-1;for(size_t i=0;i<dashTiles_.size();++i)if(dashTiles_[i].app.id==curId){f=(int)i;break;}dashCur_=f;}
  if(dashCur_>=(int)dashTiles_.size())dashCur_=dashTiles_.empty()?-1:(int)dashTiles_.size()-1;
  dashScroll_=std::min(dashScroll_,dashLimit());
}
// Cuộn để thẻ đang chọn luôn nằm trong khung nhìn
void UI::dashFollow(){
  if(dashCur_<0)return;const int y=936+(dashCur_/3)*124;
  if(y-8-dashScroll_<176)dashScroll_=std::max(0,y-8-176);else if(y+112+8-dashScroll_>672)dashScroll_=y+112+8-672;
  dashScroll_=std::clamp(dashScroll_,0,dashLimit());
}
void UI::drawDashTiles(){
  const int n=(int)dashTiles_.size(),so=-dyOff_;const Uint32 now=SDL_GetTicks();
  text(n?"ỨNG DỤNG TRÊN MÁY  ·  "+std::to_string(n)+" widget, tự tạo cho mọi app":std::string("Chưa có app nào để tạo widget"),56,906,TH.text2,17);
  const int cols=3,tw=297,th=112,gap=12,top=936;
  auto fit=[&](const std::string&src,int size,int maxW)->std::string{
    std::string key=std::to_string(size)+"|"+std::to_string(maxW)+"|"+src;auto it=dashFit_.find(key);if(it!=dashFit_.end())return it->second;
    if(dashFit_.size()>200)dashFit_.clear();
    std::string t=src;if(textWidth(t,size)>maxW){while(!t.empty()){size_t k=t.size()-1;while(k>0&&(static_cast<unsigned char>(t[k])&0xC0)==0x80)--k;t.resize(k);if(textWidth(t+"...",size)<=maxW){t+="...";break;}}}
    dashFit_[key]=t;return t;};
  for(int i=0;i<n;i++){
    const DashTile&dt=dashTiles_[i];const AppEntry&a=dt.app;
    SDL_Rect r{48+(i%cols)*(tw+gap),top+(i/cols)*(th+gap),tw,th};
    const int sy=r.y-so;if(sy+th<168||sy>678)continue;                      // ngoài khung nhìn thì không vẽ
    const bool cur=i==dashCur_;
    if(cur)panel({r.x-3,r.y-3,r.w+6,r.h+6},18,TH.selStrong);
    panel(r,16,cur?TH.sel:TH.card);
    if(dt.guard){drawGuardTile(r,cur);continue;}
    drawIcon(a,r.x+14,r.y+(th-64)/2,64,cur);
    if(appUpd_.count(a.id))drawBadge(r.x+14+61,r.y+(th-64)/2+3,7);
    const int tx=r.x+90,mw=tw-90-14;
    text(fit((a.fav?"★ ":"")+a.name,20,mw),tx,r.y+12,TH.textHi,20);
    // dữ liệu sống: app tự ghi data/widget.txt (hoặc widget.txt) dạng key=value: title, sub, value, progress=pos/tổng
    LiveW&lw=dashLive_[a.id];
    if(!lw.at||now-lw.at>1500){
      lw.at=now?now:1;lw.ok=false;lw.title.clear();lw.sub.clear();lw.value.clear();lw.p=lw.d=0;
      std::error_code ec;std::filesystem::path base(a.path);if(!std::filesystem::is_directory(base,ec))base=base.parent_path();
      std::ifstream f(base/"data"/"widget.txt");if(!f)f.open(base/"widget.txt");
      if(f){std::string ln;int cnt=0;long long ts=0;while(std::getline(f,ln)&&cnt++<12){size_t e=ln.find('=');if(e==std::string::npos)continue;std::string k=ln.substr(0,e),v=ln.substr(e+1);
          while(!v.empty()&&(v.back()=='\r'||v.back()==' '))v.pop_back();
          if(k=="title")lw.title=v.substr(0,80);else if(k=="sub")lw.sub=v.substr(0,80);else if(k=="value")lw.value=v.substr(0,20);
          else if(k=="ts")ts=std::atoll(v.c_str());
          else if(k=="progress"){size_t sl=v.find('/');if(sl!=std::string::npos){lw.p=std::atoi(v.substr(0,sl).c_str());lw.d=std::atoi(v.c_str()+sl+1);}}}
        lw.ok=!lw.title.empty()||!lw.sub.empty()||!lw.value.empty();
        if(ts>0&&std::time(nullptr)-(std::time_t)ts>90)lw.ok=false;}   // app ghi lâu rồi (đã thoát) thì quay về thẻ lối tắt
    }
    if(lw.ok){
      std::string l2=lw.value.empty()?lw.title:(lw.title.empty()?lw.value:lw.value+"  "+lw.title);
      if(!l2.empty())text(fit(l2,16,mw),tx,r.y+44,cur?TH.textHi:TH.text,16);
      if(!lw.sub.empty())text(fit(lw.sub,14,mw),tx,r.y+66,TH.muted,14);
      if(lw.d>0){SDL_Rect tr{tx,r.y+th-22,mw,6};panel(tr,3,TH.track);double f=std::clamp(double(lw.p)/lw.d,0.0,1.0);if(f>0)panel({tx,tr.y,std::max(6,(int)(mw*f)),6},3,TH.accent);}
    }else{
      text(dt.relax?"App dựng sẵn":"Lối tắt",tx,r.y+46,TH.text2,15);
      if(!a.group.empty())text(fit(a.group,14,mw),tx,r.y+68,TH.muted,14);
    }
    if(cur&&!(lw.ok&&lw.d>0))text("A  Mở",tx,r.y+th-26,TH.accent,15);   // có thanh tiến trình thì nhường chỗ (footer đã ghi A Mở app)
  }
}
}  // namespace oneall
