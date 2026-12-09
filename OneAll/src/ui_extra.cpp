// Phần mở rộng giao diện: menu app (X), bàn phím ảo, tab Công cụ, xem log.
#include "ui.hpp"
#include "theme.hpp"
#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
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
    AppEntry a;a.id=id;a.name=id=="TikTokLite"?"TikTok":id=="GiaiTri"?"Giải trí":id=="Music"?"Nghe nhạc":id;a.origName=a.name;a.path=e.path().string();a.launchPath="launch.sh";
    a.iconPath=std::filesystem::exists(e.path()/"icon.png",e2)?"icon.png":"";a.iconSelPath=a.iconPath;
    relaxItems_.push_back(std::move(a));
  }
  std::sort(relaxItems_.begin(),relaxItems_.end(),[](const AppEntry&x,const AppEntry&y){auto rk=[](const std::string&i){return i=="TikTokLite"?0:i=="GiaiTri"?1:2;};if(rk(x.id)!=rk(y.id))return rk(x.id)<rk(y.id);return x.name<y.name;});
  if(cursor_>=(int)relaxItems_.size())cursor_=std::max(0,(int)relaxItems_.size()-1);
}
void UI::rebuildView(){
  std::string key=followId_.empty()&&cursor_>=0&&cursor_<(int)viewApps_.size()?viewApps_[cursor_].id:followId_;
  viewApps_.clear();std::string q=lowerA(search_);
  for(const auto&a:cachedApps_){
    if(groupFilter_==1&&!a.fav)continue;
    if(groupFilter_>=2&&a.group!=kGroups[groupFilter_-2])continue;
    if(!q.empty()&&lowerA(a.name).find(q)==std::string::npos)continue;
    viewApps_.push_back(a);
  }
  if(page_==5)scanRelax();
  if(page_==1||page_==2){
    for(size_t i=0;i<viewApps_.size();++i)if(viewApps_[i].id==key){if(!followId_.empty())cursor_=(int)i;break;}
    followId_.clear();
    cursor_=std::min(cursor_,std::max(0,(int)viewApps_.size()-1));
  }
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
    text(oskPurpose_==1?"TÌM APP":"ĐỔI TÊN HIỂN THỊ  (để trống = dùng tên gốc)",box.x+28,box.y+18,TH.accent,19);
    panel({box.x+28,box.y+58,box.w-56,48},12,TH.key);text(shortName(osk_.text,52)+"_",box.x+44,box.y+70,TH.textHi,21);
    for(int rr=0;rr<5;rr++){auto k=osk_.row(rr);int n=(int)k.size();int kw=rr==4?96:70,gap=rr==4?4:6;int totalW=n*(kw+gap);int x0=box.x+(box.w-totalW)/2;
      for(int cc=0;cc<n;cc++){SDL_Rect kr{x0+cc*(kw+gap),box.y+126+rr*62,kw,54};bool cur=rr==osk_.r&&cc==osk_.c;panel(kr,10,cur?TH.selStrong:TH.key);text(k[cc],kr.x+(rr==4?10:24),kr.y+14,cur?TH.textHi:TH.text,rr==4?16:21);}}
    text("A nhập   B xóa lùi (rỗng = hủy)   X Shift   Y Dấu cách   SELECT ký hiệu   START xong",box.x+28,box.y+box.h-34,TH.muted,14);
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
  Uint32 t=SDL_GetTicks();if(nowRead_&&t-nowRead_<1000)return;nowRead_=t;
  nowAvail_=false;
  std::ifstream f(musicDataDir()+"/now.txt");if(!f)return;
  std::string title,artist,state,pos,dur;
  std::getline(f,title);std::getline(f,artist);std::getline(f,state);std::getline(f,pos);std::getline(f,dur);
  if(title.empty()||state=="none"||state.empty())return;
  nowTitle_=title;nowArtist_=artist;nowState_=state;
  nowPos_=pos.empty()?0:std::atoi(pos.c_str());nowDur_=dur.empty()?0:std::atoi(dur.c_str());
  nowAvail_=true;
}

void UI::sendMusicCmd(const std::string& cmd){
  std::error_code ec;std::filesystem::create_directories(musicDataDir(),ec);
  std::string tmp=musicDataDir()+"/control.tmp";
  {std::ofstream o(tmp);if(!o)return;o<<cmd<<"\n";}
  std::filesystem::rename(tmp,musicDataDir()+"/control.txt",ec);   // ghi xong mới đổi tên: app không đọc file dở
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
    text("A Mở Nghe nhạc",r.x+r.w-170,r.y+22,TH.muted,16);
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
  text("A Mở app",r.x+r.w-170+2,r.y+46,TH.muted,14);
}

// ---------------------------------------------------------------- khung widget Dashboard (bước 1)
// File dashboard.layout (cạnh One All): mỗi dòng một widget, '#' là chú thích:
//   music <x> <y> <w> <h>               dải Nghe nhạc
//   app <thư_mục_app> <x> <y> <w> <h>   icon + tên + trạng thái của một app
// Tọa độ theo màn hình 1024x768. Không có file -> dùng bố cục mặc định (dải Nghe nhạc như cũ).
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
    }else continue;                         // loai la: bo qua
    // gioi han trong man hinh, cỡ toi thieu
    if(w.box.w<kMinW||w.box.h<kMinH)continue;
    w.box.x=std::max(0,std::min(w.box.x,kScreenW-w.box.w));
    w.box.y=std::max(0,std::min(w.box.y,kScreenH-w.box.h));
    out.push_back(w);
  }
  return out;
}

std::vector<DashWidget> defaultDashLayout(){
  return {DashWidget{"music","",SDL_Rect{48,610,916,64}}};
}
}  // namespace

// Doc lai file bố cục moi 2 giay (sua file la thay ngay, khong can khoi dong lai).
static std::vector<DashWidget> g_dashLayout;
static Uint32 g_dashLayoutRead=0;
static bool g_dashLayoutLoaded=false;

void UI::drawDashWidgets(const std::vector<AppEntry>& apps){
  Uint32 t=SDL_GetTicks();
  if(!g_dashLayoutLoaded||t-g_dashLayoutRead>=2000){
    g_dashLayoutRead=t;g_dashLayoutLoaded=true;
    std::string text;
    std::ifstream f(appHome()+"/dashboard.layout");
    if(f){std::ostringstream ss;ss<<f.rdbuf();text=ss.str();}
    g_dashLayout=text.empty()?defaultDashLayout():parseDashLayout(text);
    if(!text.empty()&&g_dashLayout.empty())g_dashLayout=defaultDashLayout();   // file hong -> mac dinh
  }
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

// Dong 2 va 3 cua <app>/widget.txt (app tu ghi trang thai). Khong co file -> rong.
static std::vector<std::string> readWidgetLines(const std::string& appPath){
  std::vector<std::string> out;
  std::ifstream f(appPath+"/widget.txt");
  std::string line;
  while(out.size()<3&&std::getline(f,line)){
    if(!line.empty()&&line.back()=='\r')line.pop_back();
    out.push_back(line);
  }
  return out;
}

// The nhac lon: dia than (vong tron long nhau), ten bai, thanh tien trinh, nut dieu khien. Chi dung panel/text.
void UI::drawMusicCard(SDL_Rect box){
  readNowPlaying();
  const SDL_Color kAcc{254,44,85,255}, kAcc2{37,244,238,255}, kDisc{20,20,24,255}, kGroove{34,34,40,255};
  panel(box,18,TH.card);
  if(!nowAvail_){
    text("Nghe nhạc: chưa phát bài nào",box.x+24,box.y+box.h/2-10,TH.text2,20);
    text("A mở Nghe nhạc",box.x+24,box.y+box.h/2+18,TH.muted,15);
    return;
  }
  const bool paused=(nowState_=="pause");
  // dia than: hinh vuong bo tron het = hinh tron (panel tu cat ban kinh)
  int D=std::min(box.h-32,240);
  int vx=box.x+18,vy=box.y+(box.h-D)/2;
  panel({vx,vy,D,D},D/2,kDisc);
  for(int k=1;k<=6;k++){
    int inset=k*(D/16);
    panel({vx+inset,vy+inset,D-2*inset,D-2*inset},(D-2*inset)/2,(k%2)?kGroove:kDisc);
  }
  int L=D/3;                                   // nhan giua dia (mau nhan manh)
  panel({vx+(D-L)/2,vy+(D-L)/2,L,L},L/2,paused?TH.muted:kAcc);
  panel({vx+D/2-4,vy+D/2-4,8,8},4,kDisc);      // truc
  // cot thong tin
  int tx=vx+D+28, tw=box.x+box.w-tx-24;
  text(paused?"TẠM DỪNG":"ĐANG PHÁT",tx,box.y+22,paused?TH.muted:kAcc2,13);
  text(clipUtf8(nowTitle_,36),tx,box.y+44,TH.text,26);
  if(!nowArtist_.empty())text(clipUtf8(nowArtist_,44),tx,box.y+80,TH.text2,16);
  // thanh tien trinh + thoi gian
  auto fmt=[](int sec){char b[16];std::snprintf(b,sizeof b,"%d:%02d",sec/60,sec%60);return std::string(b);};
  int ty=box.y+box.h-86;
  panel({tx,ty,tw,6},3,TH.key);
  if(nowDur_>0){
    double f=std::min(1.0,std::max(0.0,double(nowPos_)/double(nowDur_)));
    int fw=int(tw*f);
    if(fw>0)panel({tx,ty,fw,6},3,kAcc2);
  }
  text(fmt(nowPos_),tx,ty+12,TH.muted,13);
  text(fmt(nowDur_),tx+tw-40,ty+12,TH.muted,13);
  // nut dieu khien (ky tu ASCII, khong dung bieu tuong)
  int by=box.y+box.h-46;                        // chu giua nut 44px nam trong card, khong cham mep
  text("<<",tx+tw/2-110,by,TH.text,20);
  panel({tx+tw/2-22,box.y+box.h-58,44,44},22,kAcc);
  text(paused?">":"II",tx+tw/2-(paused?8:12),by,TH.text,20);
  text(">>",tx+tw/2+70,by,TH.text,20);
}

void UI::drawAppWidget(const AppEntry& a, SDL_Rect box){
  panel(box,14,TH.card);
  int S=std::min(48,box.h-16);
  drawIcon(a,box.x+12,box.y+(box.h-S)/2,S,false);
  int tx=box.x+12+S+12;
  auto wl=readWidgetLines(a.path);
  text(clipUtf8(a.name,30),tx,box.y+8,TH.text,18);
  if(wl.size()>=2&&!wl[1].empty()){
    text(clipUtf8(wl[1],46),tx,box.y+box.h-40,TH.text2,14);
    if(wl.size()>=3&&!wl[2].empty())text(clipUtf8(wl[2],46),tx,box.y+box.h-22,TH.muted,13);
  }else{
    text(a.hidden?"Đã ẩn · A mở":"Đang hiện · A mở",tx,box.y+box.h-24,a.hidden?TH.muted:TH.text2,14);
  }
}
}  // namespace oneall
