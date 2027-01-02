// Tab "Cài đặt": tùy chỉnh CHUNG cho toàn bộ One All (giao diện, hệ thống, bảo trì).
// Bố cục chuẩn 2 cột: danh mục bên trái, mục cài đặt bên phải. Lưu vào settings.conf.
#include <sys/stat.h>
#include <ctime>
#include "ui.hpp"
#include "theme.hpp"
#include "wifi.hpp"
#include "iconstyle.hpp"
#include <algorithm>
#include <fstream>
#include <cstdio>
#include <cstdlib>
#include <sys/stat.h>
#include <unistd.h>
#include <ctime>
namespace oneall {
namespace {
const int kSwapMb[5]={256,512,768,1024,2048};
struct Cat{const char*name;const char*sub;};
const char* const kRingNames[12]={"Tắt","Ánh sáng chạy","Lửa cháy","Băng giá","Nước chảy","Cầu vồng","Tia điện","Neon thở","Sao chổi","Đèn LED chạy","Cực quang","Viền sáng tĩnh"};
const char* const kSpeedNames[5]={"Rất chậm","Chậm","Vừa","Nhanh","Rất nhanh"};
const char* const kBrightNames[4]={"Mờ","Vừa","Rực","Rực rỡ"};
const char* const kThickNames[3]={"Mỏng","Vừa","Dày"};
const char* const kHaloNames[3]={"Tắt","Nhẹ","Mạnh"};
const char* const kDirNames[2]={"Thuận kim đồng hồ","Ngược kim đồng hồ"};
// Kiểu nào có chuyển động / hướng chạy thật (để không hiện tùy chọn không có tác dụng).
bool ringHasSpeed(int st){return st>=1&&st!=11;}
bool ringHasDir(int st){return st==1||st==2||st==3||st==4||st==5||st==8||st==9||st==10;}
const Cat kCats[6]={{"Giao diện","Màu, bo góc, icon, ảnh nền"},{"Vòng sáng","Lửa, băng, nước, cầu vồng, điện..."},{"Hệ thống","Wi-Fi, RAM ảo, cập nhật"},{"Bảo trì","Khôi phục, ẩn app, nguồn, trình duyệt"},{"Giới thiệu","Phiên bản, tệp cấu hình"},{"Khóa & Thời tiết","Ảnh nền khóa, thời tiết, chữ"}};
std::string shortS(const std::string&s,size_t n){ // n = số KÝ TỰ (không phải byte) để chữ tiếng Việt không bị cắt sớm
  size_t chars=0;for(unsigned char ch:s)if((ch&0xC0)!=0x80)++chars;if(chars<=n)return s;
  size_t keep=n>3?n-3:n,seen=0,i=0;for(;i<s.size();++i){if((static_cast<unsigned char>(s[i])&0xC0)!=0x80){if(seen==keep)break;++seen;}}
  return s.substr(0,i)+"...";}
std::string settingsPath(){return appHome()+"/settings.conf";}
// Con vật ở menu máy: chimbay đọc chimbay/skin (người dùng chọn ở đây: chim | phuong | rong); chưa chọn lần nào (không có file skin)
// thì dùng chimbay/skin.default đi kèm gói. Gói KHÔNG chứa file skin nên cập nhật/chép đè không làm mất lựa chọn.
const char* const kSkinNames[3]={"Chim","Phượng","Rồng"}; const char* const kSkinIds[3]={"chim","phuong","rong"};
int skinIdx(){std::string s;{std::ifstream f(appHome()+"/chimbay/skin");if(f)f>>s;else{std::ifstream g(appHome()+"/chimbay/skin.default");g>>s;}}return s=="phuong"?1:(s=="rong"?2:0);}
}
int UI::textWidth(const std::string&s,int size){return textWidthPx(s,size>=28?30:(size<=17?16:21));}
int UI::ttsGet(const char* key,int def) const{
  std::ifstream f(appHome()+"/tts.conf");std::string l,k=std::string(key)+"=";
  while(std::getline(f,l))if(l.rfind(k,0)==0)return std::max(0,std::atoi(l.c_str()+k.size()));
  return def;
}
void UI::ttsSet(const char* key,int v){
  std::string out,l,k=std::string(key)+"=";
  {std::ifstream f(appHome()+"/tts.conf");while(std::getline(f,l))if(l.rfind(k,0)!=0)out+=l+"\n";}
  std::ofstream(appHome()+"/tts.conf")<<out<<k<<v<<"\n";
}
// Đang dò tivi: chấm chạy "..."; quá 40 giây mà chưa xong thì coi là lỗi.
static std::string scanLabel(const std::string&c){
  struct stat st{};if(::stat((c+"scan.txt").c_str(),&st)!=0)return "DÒ";
  if(time(nullptr)-st.st_mtime>40)return "LỖI, DÒ LẠI";
  return "ĐANG DÒ"+std::string(1+(SDL_GetTicks()/350)%3,'.');
}
bool UI::castAlive() const{
  std::ifstream f(appHome()+"/cast/cast.pid");int pid=0;if(!(f>>pid)||pid<=1)return false;
  std::ifstream c("/proc/"+std::to_string(pid)+"/cmdline");std::string s((std::istreambuf_iterator<char>(c)),std::istreambuf_iterator<char>());
  return s.find("cast.py")!=std::string::npos;
}
void UI::applyThemeNow(){themeRef()=buildTheme(modeIdx_,accentIdx_,radiusIdx_);clearTextCache();}
void UI::loadSettings(){
  birdSkin_=skinIdx();
  std::ifstream f(settingsPath());std::string line;
  while(std::getline(f,line)){auto eq=line.find('=');if(eq==std::string::npos||line[0]=='#')continue;
    std::string k=trim(line.substr(0,eq));if(k=="lang"){gLang=trim(line.substr(eq+1))=="en"?kLangEn:kLangVi;continue;}if(k=="bg_path"){bgPath_=trim(line.substr(eq+1));continue;}if(k=="font"){fontPath_=trim(line.substr(eq+1));continue;}if(k=="bird_name"){birdName_=cleanBirdName(line.substr(eq+1));continue;}int v=0;try{v=std::stoi(trim(line.substr(eq+1)));}catch(...){continue;}
    if(k=="mode")modeIdx_=std::clamp(v,0,2);else if(k=="accent")accentIdx_=std::clamp(v,0,6);else if(k=="radius")radiusIdx_=std::clamp(v,0,2);
    else if(k=="hints")showHints_=v!=0;else if(k=="grid")grid_=v!=0;else if(k=="zoom")zoom_=std::clamp(v,-2,3);
     else if(k=="ring_style")ringStyle_=std::clamp(v,0,11);
     else if(k=="ring_speed")ringSpeed_=std::clamp(v+1,1,3);else if(k=="ring_bright")ringBright_=std::clamp(v+1,1,3); // file cũ (v1.2.7: 3 mức) → đổi sang thang mới
     else if(k=="ring_speed2")ringSpeed_=std::clamp(v,0,4);else if(k=="ring_bright2")ringBright_=std::clamp(v,0,3);
     else if(k=="ring_color")ringColor_=std::clamp(v,0,10);else if(k=="ring_thick")ringThick_=std::clamp(v,0,2);else if(k=="ring_halo")ringHalo_=std::clamp(v,0,2);else if(k=="ring_dir")ringDir_=v!=0?1:0;
     else if(k=="telex")osk_.telex=v!=0;else if(k=="ring_frame")ringFrame_=v!=0;else if(k=="ring_tabs")ringTabs_=v!=0;else if(k=="ring_dialogs")ringDialogs_=v!=0;else if(k=="icon_style")iconStyle_=std::clamp(v,0,kIconStyleCount-1);else if(k=="icon_fallback")iconFallback_=v!=0;else if(k=="bubble_color")bubbleColor_=std::clamp(v,0,kBubblePalCount-1);else if(k=="bird_alert")birdAlertOn_=v!=0;else if(k=="bg_dim")bgDim_=std::clamp(v,0,3);}
  themeRef()=buildTheme(modeIdx_,accentIdx_,radiusIdx_);
}
void UI::saveSettings(){
  std::string tmp=settingsPath()+".tmp";
  {std::ofstream o(tmp);if(!o)return;
   o<<"# One All - cai dat chung (tu dong ghi)\nmode="<<modeIdx_<<"\naccent="<<accentIdx_<<"\nradius="<<radiusIdx_<<"\ntelex="<<(osk_.telex?1:0)<<"\nhints="<<(showHints_?1:0)<<"\ngrid="<<(grid_?1:0)<<"\nzoom="<<zoom_<<"\nring_style="<<ringStyle_<<"\nring_color="<<ringColor_<<"\nring_speed2="<<ringSpeed_<<"\nring_bright2="<<ringBright_<<"\nring_thick="<<ringThick_<<"\nring_halo="<<ringHalo_<<"\nring_dir="<<ringDir_<<"\nring_frame="<<(ringFrame_?1:0)<<"\nring_tabs="<<(ringTabs_?1:0)<<"\nring_dialogs="<<(ringDialogs_?1:0)<<"\nicon_style="<<iconStyle_<<"\nicon_fallback="<<(iconFallback_?1:0)<<"\nbird_alert="<<(birdAlertOn_?1:0)<<"\nbg_dim="<<bgDim_<<"\nbubble_color="<<bubbleColor_<<"\nbird_name="<<birdName_<<"\nfont="<<fontPath_<<"\nbg_path="<<bgPath_<<"\nlang="<<(gLang==kLangEn?"en":"vi")<<"\n";
   if(!o)return;}
  std::rename(tmp.c_str(),settingsPath().c_str());
}
struct Area{const char* name; const char* lat; const char* lon;};
static const Area kAreas[]={{"Hà Nội","21.03","105.85"},{"TP.HCM","10.78","106.70"},{"Hải Phòng","20.86","106.68"},{"Đà Nẵng","16.05","108.22"},{"Huế","16.46","107.59"},{"Cần Thơ","10.03","105.78"},{"Tuyên Quang","21.82","105.21"},{"Cao Bằng","22.67","106.26"},{"Lai Châu","22.40","103.46"},{"Lào Cai","21.72","104.90"},{"Thái Nguyên","21.59","105.85"},{"Điện Biên","21.39","103.02"},{"Lạng Sơn","21.85","106.76"},{"Sơn La","21.33","103.91"},{"Phú Thọ","21.32","105.40"},{"Bắc Ninh","21.27","106.19"},{"Quảng Ninh","20.95","107.08"},{"Hưng Yên","20.65","106.05"},{"Ninh Bình","20.25","105.97"},{"Thanh Hóa","19.81","105.78"},{"Nghệ An","18.67","105.69"},{"Hà Tĩnh","18.34","105.91"},{"Quảng Trị","17.47","106.60"},{"Quảng Ngãi","15.12","108.80"},{"Gia Lai","13.77","109.22"},{"Khánh Hòa","12.24","109.19"},{"Lâm Đồng","11.94","108.44"},{"Đắk Lắk","12.67","108.04"},{"Đồng Nai","10.95","106.82"},{"Tây Ninh","10.54","106.41"},{"Vĩnh Long","10.25","105.97"},{"Đồng Tháp","10.36","106.36"},{"Cà Mau","9.18","105.15"},{"An Giang","10.01","105.08"}};
static const int kAreaCount=34;
// -1 = tự động theo mạng; mặc định Hà Nội
static int areaIdx(){
  std::ifstream f(appHome()+"/weather.conf");std::string l;int r=0;
  while(std::getline(f,l)){if(l.rfind("AUTO=1",0)==0)return -1;if(l.rfind("NAME=",0)==0){std::string n=l.substr(5);for(int i=0;i<kAreaCount;i++)if(n==kAreas[i].name)r=i;}}
  return r;
}
std::vector<UI::SRow> UI::settingsRows() const {
  std::vector<SRow> v;const SystemSnapshot&s=cachedSnapshot_;
  if(setCat_==0){
    v.push_back({"Ngôn ngữ","Đổi chữ trên toàn bộ One All",gLang==kLangEn?"English":"Tiếng Việt",75,0});
    v.push_back({"Con vật bay ở menu máy","Chim · Phượng · Rồng (◄ ► để đổi). Trong app đổi ngay, menu máy đổi sau khi thoát One All",kSkinNames[skinIdx()],79,0});
    v.push_back({"Chế độ nền","Tối, siêu tối (tiết kiệm pin màn OLED) hoặc sáng",kModeNames[modeIdx_],0,0});
    v.push_back({"Màu nhấn",std::string("Màu chủ đạo của toàn bộ app: ")+kAccentNames[accentIdx_],"",1,0});
    v.push_back({"Bo góc","Độ bo của thẻ, nút và hộp thoại",kRadiusNames[radiusIdx_],2,0});
    v.push_back({"Thanh hướng dẫn phím","Dòng gợi ý nút bấm ở cuối màn hình",showHints_?"BẬT":"TẮT",3,0});
    v.push_back({"Dạng xem ứng dụng","Lưới hoặc danh sách ở tab Ứng dụng",grid_?"Lưới":"Danh sách",4,0});
    v.push_back({"Cỡ chữ","Cỡ chữ toàn bộ One All (Rất bé → Rất to, ◄ ► để đổi); tab Ứng dụng đổi cả số cột",zoomLabel(),5,0});
    {std::string nm="DejaVu Thường";for(const auto&ft:fontList())if(ft.second==fontPath_)nm=ft.first;v.push_back({"Kiểu chữ","◄ ► để đổi · thêm phông .ttf vào thư mục Fonts trên thẻ SD",shortS(nm,22),110,0});}
    v.push_back({"Kiểu icon ứng dụng","Gốc · iOS · 3D · Kính · Tròn · iOS 26 cho icon tab Ứng dụng",kIconStyleNames[iconStyle_],70,0});
    v.push_back({"Icon cho app không có icon",iconFallback_?"Icon mẫu theo nhóm Game, Công cụ, Fix, Khác":"Khung trống, hiện chữ cái đầu của tên app",iconFallback_?"Icon nhóm":"Chữ cái",71,0});
    v.push_back({"Màu khung bong bóng chim & chat","Đổi màu khung nói của chim và tin nhắn chim trong chat (trái/phải để chọn)",kBubblePals[bubbleColor_].name,78,0});
  v.push_back({"Chim báo lỗi","App lỗi/crash: chim bay quanh ổ và nói lỗi trong bong bóng (A báo cáo, X hỏi AI, B đóng)",birdAlertOn_?"Bật":"Tắt",76,0});
    v.push_back({"Thử chim báo lỗi","Xem chim bay quanh ổ và nói thử một lỗi mẫu","Thử",77,1});
    {std::string nm=bgPath_;size_t k=nm.find_last_of('/');if(k!=std::string::npos)nm=nm.substr(k+1);
     v.push_back({"Ảnh nền giao diện",bgHave_?"Đang dùng: "+shortS(nm,34):std::string("Chọn ảnh trong Pictures / Imgs / Screenshots"),bgHave_?"Đổi ảnh":"Chọn ảnh",72,1});}
    v.push_back({"Độ che nền ảnh",bgHave_?"Lớp khung chính che ảnh nền: Nhẹ (rõ) → Rất đậm":"Cần đặt ảnh nền trước",bgHave_?kBgDimNames[bgDim_]:"—",73,bgHave_?0:2});
    v.push_back({"Gỡ ảnh nền","Quay về nền mặc định của chế độ đang chọn","",74,1});
    v.push_back({"Đặt lại giao diện","Về mặc định: tối, xanh ngọc, bo vừa, icon gốc, dạng lưới","",6,1});
  }else if(setCat_==1){
    const bool on=ringStyle_>0;const char* off="Đang tắt vòng sáng: hãy chọn một kiểu";const char* na="Không áp dụng";
    v.push_back({"Kiểu vòng sáng","12 kiểu: lửa, băng, nước, sao chổi, cực quang...",kRingNames[ringStyle_],50,0});
    v.push_back({"Màu vòng sáng",on?"Mặc định = màu riêng từng kiểu":off,on?kRingColorNames[ringColor_]:na,57,on?0:2});
    v.push_back({"Tốc độ vòng sáng",!on?off:(ringHasSpeed(ringStyle_)?"Rất chậm → Rất nhanh":"Kiểu này đứng yên nên không có tốc độ"),on&&ringHasSpeed(ringStyle_)?kSpeedNames[ringSpeed_]:na,51,on&&ringHasSpeed(ringStyle_)?0:2});
    v.push_back({"Độ sáng vòng sáng",on?"Mờ · Vừa · Rực · Rực rỡ (cộng sáng, lõi trắng nóng)":off,on?kBrightNames[ringBright_]:na,52,on?0:2});
    v.push_back({"Độ dày vòng sáng",on?"Độ dày nét và kích thước đốm sáng":off,on?kThickNames[ringThick_]:na,58,on?0:2});
    v.push_back({"Tỏa sáng (quầng)",on?"Quầng sáng mờ lan ra quanh nét sáng":off,on?kHaloNames[ringHalo_]:na,59,on?0:2});
    v.push_back({"Hướng chạy",!on?off:(ringHasDir(ringStyle_)?"Thuận = theo chiều kim đồng hồ":"Kiểu này không có hướng chạy"),on&&ringHasDir(ringStyle_)?kDirNames[ringDir_]:na,60,on&&ringHasDir(ringStyle_)?0:2});
    v.push_back({"Vòng sáng quanh khung chính","Viền ngoài của mọi màn hình trong One All",ringFrame_?"BẬT":"TẮT",53,0});
    v.push_back({"Vòng sáng quanh các tab","Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ",ringTabs_?"BẬT":"TẮT",54,0});
    v.push_back({"Vòng sáng hộp thoại","Hộp xác nhận, menu app, báo cáo, hộp OTA",ringDialogs_?"BẬT":"TẮT",55,0});
    v.push_back({"Đặt lại vòng sáng","Về mặc định: ánh sáng chạy, tốc độ vừa, độ sáng rực, bật hết","",56,1});
  }else if(setCat_==2){
    {const std::string c=appHome()+"/cast/";std::string url,st,sel;{std::ifstream f(c+"status.txt");std::getline(f,url);std::getline(f,st);}{std::ifstream f(c+"tv.sel");std::getline(f,sel);}
     const bool on=castAlive();
     v.push_back({"Chiếu màn hình lên tivi",on?std::string("Vẫn chiếu khi thoát One All"):std::string("Cùng mạng Wi-Fi với tivi"),on?"BẬT":"TẮT",106,0});
     if(!on){std::ifstream f(c+"cast.log");std::string l,last;while(std::getline(f,l))if(!l.empty())last=l;
       if(!last.empty())v.push_back({"Lần bật trước bị lỗi (chụp gửi lại)",last,"",108,1});
       else v.push_back({"Địa chỉ cho tivi","Bật chiếu ở dòng trên thì địa chỉ hiện ở đây","",108,1});}
     if(on)v.push_back({url.empty()?std::string("Đang khởi động..."):url,"Gõ đúng địa chỉ này vào trình duyệt của tivi","",108,1});
     v.push_back({"Dò tìm tivi cùng Wi-Fi",on&&!st.empty()?st:std::string("Bấm A để tìm, đợi vài giây"),scanLabel(c),127,0});
     if(on){std::ifstream f(c+"tvs.txt");std::string l;for(int k=0;std::getline(f,l);++k)
       v.push_back({l,l==sel?"Hình và tiếng phát trên tivi":"Bấm A để kết nối",l==sel?"ĐÃ CHỌN":"KẾT NỐI",400+k,0});}}
    {
     static const char* vo[8]={"Ngọc Ngạn","Phương Trang","Thanh Phương","Thiện Tâm","Trấn Thành","Tài An","Việt Thảo","Google (Wi-Fi)"};static const char* rs[8]={"0.6x","0.75x","0.9x","1x","1.15x","1.3x","1.5x","1.75x"};
     v.push_back({"Giọng đọc truyện","Thư giãn → đọc sách → A để nghe",vo[ttsGet("voice",0)%8],100,0});
     v.push_back({"Tốc độ đọc truyện","Nhanh, chậm",rs[ttsGet("speed",3)%8],101,0});}
    std::uint64_t curMb=s.swapActive?s.swapTotalKb/1024:0;
    {const char* wv=wifiPid_>0?"ĐANG XỬ LÝ":s.wifiState==kWifiOff?"TẮT":(s.wifiState>=kWifiOnNoLink&&s.wifiState<=kWifiConnected)?"BẬT":s.wifiState==kWifiNone?"KHÔNG CÓ":"?";
     v.push_back({"Wi-Fi",s.wifiText+" · A bật/tắt",wv,40,0});}
    v.push_back({"Tắt RAM ảo","Gỡ swap do One All tạo và xóa file swap","",10,1});
    for(int k=0;k<5;k++){bool on=curMb>0&&(std::uint64_t)(kSwapMb[k]*0.95)<=curMb&&curMb<=(std::uint64_t)kSwapMb[k]+8;
      v.push_back({std::string(on?"● ":"")+"Bật RAM ảo "+std::to_string(kSwapMb[k])+" MB",on?"Đang dùng ("+s.swapBackend+"). Chọn lại để áp dụng lại":"Chậm hơn RAM thật; có xác nhận trước khi bật","",11+k,1});}
    v.push_back({otaAvail_.empty()?std::string("Kiểm tra cập nhật One All (OTA)"):"Cập nhật One All lên v"+otaAvail_+" (OTA)",
      otaAvail_.empty()?std::string("Hiện tại v")+ONEALL_VERSION+" · oneall_update.zip hoặc URL trong ota.conf":std::string("CÓ BẢN MỚI · đang dùng v")+ONEALL_VERSION+" · A để tải và cài (có sao lưu)","",16,1});
    v.push_back({"Kiểm tra bản mới của One All và các app",
      appUpd_.empty()?std::string("App có update.conf (hoặc apps_update.conf) sẽ hiện chấm đỏ khi có bản mới"):std::to_string(appUpd_.size())+" app có bản mới (chấm đỏ ở tab Ứng dụng) · A kiểm tra lại","",17,1});
  }else if(setCat_==5){
    {const int a=areaIdx();v.push_back({"Thời tiết: tỉnh / thành","◄ ► để chọn, hoặc Tự động (đoán theo mạng, có thể sai)",a<0?"Tự động":kAreas[a].name,91,0});}
    v.push_back({"Thời tiết: hiện trên màn hình khóa","Bật hoặc tắt",access((appHome()+"/weather.off").c_str(),F_OK)?"BẬT":"TẮT",104,0});
    {struct stat st{};std::string when="Chưa có dữ liệu · cần Wi-Fi";
     if(!stat((appHome()+"/dongho/weather.json").c_str(),&st)){char b[32];tm t{};localtime_r(&st.st_mtime,&t);std::strftime(b,sizeof b,"%H:%M %d/%m",&t);when=std::string("Lần cuối: ")+b;}
     v.push_back({"Thời tiết: cập nhật ngay",when,"",105,1});}
    {clk::Marquee m;m.load(appHome());
     static const char* sp[5]={"Rất chậm","Chậm","Vừa","Nhanh","Rất nhanh"};static const char* co[6]={"Trắng","Vàng","Xanh ngọc","Xanh dương","Hồng","Xanh lá"};
     static const char* sz[3]={"Nhỏ","Vừa","To"};static const char* po[3]={"Trên","Giữa","Dưới"};static const char* aw[4]={"15 giây","1 phút","5 phút","Luôn sáng"};
     v.push_back({"Ảnh nền màn hình khóa","Mở thẻ SD để chọn ảnh","",92,1});
     clk::LockConf lc;lc.load(appHome());
     v.push_back({"Tự khóa màn hình","Không bấm nút thì khóa, khóa 15 giây thì ngủ",lc.idle?std::to_string(lc.idle)+" giây":std::string("Tắt"),102,0});
     v.push_back({"Đóng app đang mở khi ngủ","Game chưa lưu sẽ mất phần chưa lưu",lc.close?"BẬT":"TẮT",103,0});
     v.push_back({"Chữ chạy: viết nội dung",m.text.empty()?std::string("Chưa có chữ"):shortS(m.text,44),"",93,1});
     v.push_back({"Chữ chạy trên màn hình chờ/khóa","Bật hoặc tắt",m.on?"BẬT":"TẮT",94,0});
     v.push_back({"Chữ chạy: tốc độ","◄ ► để đổi",sp[m.speed],95,0});
     v.push_back({"Chữ chạy: màu","◄ ► để đổi",co[m.color],96,0});
     v.push_back({"Chữ chạy: cỡ","◄ ► để đổi",sz[m.size],97,0});
     static const char* fn[4]={"Thường","Uốn lượn","Bay bướm","Nét tròn"};
     v.push_back({"Chữ chạy: kiểu chữ","Chữ bay bướm, lượn sóng",fn[m.font],300,0});
     v.push_back({"Chữ chạy: vị trí","◄ ► để đổi",po[m.pos],98,0});
     v.push_back({"Chữ chạy: giữ màn hình sáng","Lâu hơn sẽ tốn pin hơn",aw[m.awake],99,0});
    }
  }else if(setCat_==3){
    v.push_back({"KHÔI PHỤC MẶC ĐỊNH: đưa mọi app ra launcher gốc","Hiện lại tất cả app đã ẩn (có hộp xác nhận)","",20,1});
    v.push_back({"Ẩn tất cả app khỏi launcher gốc","Đổi tên config.json; app được bảo vệ sẽ được giữ lại","",21,1});
    v.push_back({"Tắt máy","Có xác nhận. One All đóng trước, rồi gọi lệnh tắt của máy","",22,1});
    v.push_back({"Khởi động lại","Có xác nhận. One All đóng trước, rồi khởi động lại máy","",23,1});
    v.push_back({"Mở WPE Browser","Trình duyệt WebKit trong thư mục Apps/WPE","",24,1});
  }else{
    v.push_back({"Phiên bản",std::string("AThu - One All - v")+ONEALL_VERSION,ONEALL_VERSION,30,2});
    v.push_back({"Mở Cài đặt nhanh","Nhấn START ở bất kỳ tab nào để vào thẳng Cài đặt","START",31,2});
    v.push_back({"Tệp cài đặt giao diện",shortS(settingsPath(),70),"",32,2});
    v.push_back({"Lối thoát khẩn cấp","App 'One All - Khôi phục' chạy độc lập, không cần One All","",33,2});
  }
  return v;
}
void UI::settingsApply(int id,int delta,AppManager&manager){
  (void)manager;int d=delta?delta:1;
  auto changed=[&](const std::string&msg){applyThemeNow();saveSettings();setToast(msg);};
  if(id==102||id==103){
    clk::LockConf lc;lc.load(appHome());
    if(id==103)lc.close=!lc.close;
    else{const int o[5]={0,10,30,60,300};int k=1;for(int i=0;i<5;i++)if(o[i]==lc.idle)k=i;lc.idle=o[(k+d+5)%5];}
    lc.save(appHome());return;
  }
  if(id==300){mq_.load(appHome());mq_.font=(mq_.font+d+4)%4;mq_.save(appHome());return;}
  if(id>=94&&id<=99){
    mq_.load(appHome());int* f[6]={&mq_.on,&mq_.speed,&mq_.color,&mq_.size,&mq_.pos,&mq_.awake};const int n[6]={2,5,6,3,3,4};
    int&x=*f[id-94];x=(x+d+n[id-94])%n[id-94];mq_.save(appHome());
    if(id==94&&mq_.on&&mq_.text.empty())setToast("Hãy viết nội dung ở mục phía trên");return;
  }
  if(id>=400){const std::string c=appHome()+"/cast/";std::ifstream f(c+"tvs.txt");std::string l;
    for(int k=0;std::getline(f,l);++k)if(k==id-400){std::ofstream(c+"tv.sel")<<l;setToast("Đang kết nối "+l,4000);break;}
    return;}
  switch(id){
    case 127:{const std::string c=appHome()+"/cast/";std::ofstream(c+"rescan")<<"1\n";std::ofstream(c+"scan.txt")<<"1\n";
      if(!castAlive()){const std::string cmd="setsid sh '"+c+"start.sh' >/dev/null 2>&1 </dev/null &";if(std::system(cmd.c_str())!=0){setToast("Không bật được chiếu màn hình");break;}}
      setToast("Đang dò tivi, chờ vài giây",4000);}break;
    case 108:{std::ifstream f(appHome()+"/cast/status.txt");std::string u;std::getline(f,u);if(!u.empty())setToast(u,10000);}break;
    case 106:{const std::string c=appHome()+"/cast/";
      if(castAlive()){std::ofstream(c+"stop")<<"1\n";std::remove((c+"tv.sel").c_str());}
      else{const std::string cmd="setsid sh '"+c+"start.sh' >/dev/null 2>&1 </dev/null &";if(std::system(cmd.c_str())!=0)setToast("Không bật được chiếu màn hình");else setToast("Đang bật, chờ vài giây",4000);}}break;
    case 104:{const std::string p=appHome()+"/weather.off";if(std::remove(p.c_str())!=0)std::ofstream(p)<<"1\n";}break;
    case 105:std::ofstream(appHome()+"/dongho/weather.now")<<"1\n";setToast("Sẽ cập nhật trong khoảng 10 giây (cần Wi-Fi)",5000);break;
    case 92:lockPick_=true;listLockDir("");break;
    case 93:mq_.load(appHome());osk_.begin(mq_.text);oskPurpose_=5;oskOn_=true;break;
    case 100:ttsSet("voice",(ttsGet("voice",0)+d+8)%8);break;
    case 101:ttsSet("speed",(ttsGet("speed",3)+d+8)%8);break;
    case 91:{const int n=kAreaCount+1;const int k=(areaIdx()+1+d+n)%n-1;
      std::ofstream o(appHome()+"/weather.conf");
      if(k<0)o<<"AUTO=1\n";else o<<"LAT="<<kAreas[k].lat<<"\nLON="<<kAreas[k].lon<<"\nNAME="<<kAreas[k].name<<"\n";
      std::remove((appHome()+"/dongho/weather.json").c_str());
      setToast(std::string("Thời tiết: ")+(k<0?"Tự động theo mạng":kAreas[k].name));}break;
    case 0:modeIdx_=(modeIdx_+d+3)%3;changed(std::string("Chế độ nền: ")+kModeNames[modeIdx_]);break;
    case 1:accentIdx_=(accentIdx_+d+7)%7;changed(std::string("Màu nhấn: ")+kAccentNames[accentIdx_]);break;
    case 2:radiusIdx_=(radiusIdx_+d+3)%3;changed(std::string("Bo góc: ")+kRadiusNames[radiusIdx_]);break;
    case 3:showHints_=!showHints_;saveSettings();setToast(showHints_?"Hiện thanh hướng dẫn phím":"Ẩn thanh hướng dẫn phím");break;
    case 4:grid_=!grid_;saveSettings();setToast(grid_?"Dạng lưới":"Dạng danh sách");break;
    case 110:{const auto l=fontList();const int n=(int)l.size();int i=0;for(int k=0;k<n;k++)if(l[k].second==fontPath_)i=k;fontPath_=l[(i+d+n)%n].second;applyFont();saveSettings();}break;
    case 5:zoom_=std::clamp(zoom_+d,-2,3);saveSettings();setToast("Cỡ chữ: "+zoomLabel());break;
    case 6:modeIdx_=0;accentIdx_=0;radiusIdx_=1;showHints_=true;grid_=true;zoom_=0;fontPath_.clear();applyFont();iconStyle_=0;iconFallback_=true;changed("Đã đặt lại giao diện về mặc định");break;
    case 75:gLang=gLang==kLangEn?kLangVi:kLangEn;saveSettings();setToast(gLang==kLangEn?"Switched to English":"Đã đổi sang tiếng Việt");break;
    case 70:iconStyle_=(iconStyle_+d+kIconStyleCount)%kIconStyleCount;clearIconCache();saveSettings();setToast(std::string("Kiểu icon: ")+kIconStyleNames[iconStyle_]);break;
    case 71:iconFallback_=!iconFallback_;saveSettings();setToast(iconFallback_?"Icon nhóm cho app không có icon":"Hiện chữ cái đầu cho app không có icon");break;
    case 79:{const int k=(skinIdx()+d+3)%3;const std::string p=appHome()+"/chimbay/skin";bool ok;
      {std::ofstream o(p);o<<kSkinIds[k]<<"\n";o.close();ok=!o.fail();}
      if(ok){birdSkin_=k;dropBird();}   // chim trong app đổi ngay; chim ở menu máy đổi sau khi thoát One All
      setToast(ok?std::string("Con vật: ")+kSkinNames[k]+" · menu máy đổi sau khi thoát One All":std::string("Không ghi được file skin"));}break;
    case 78:bubbleColor_=bubbleCycle(bubbleColor_,d);saveSettings();setToast(std::string("Màu khung: ")+kBubblePals[bubbleColor_].name);break;
    case 76:birdAlertOn_=!birdAlertOn_;saveSettings();setToast(birdAlertOn_?"Chim sẽ bay quanh ổ báo lỗi":"Tắt chim báo lỗi: lỗi chỉ hiện thông báo chữ");break;
    case 77:{const bool was=birdAlertOn_;birdAlertOn_=true;birdAlert("Thử nghiệm chim báo lỗi","\"Game mẫu\" bị lỗi truy cập bộ nhớ (SIGSEGV) nên tắt đột ngột sau 3 giây. Đây chỉ là bản thử, không có lỗi thật.");birdAlertOn_=was;if(page_==3){}}break;
    case 72:lockPick_=false;openBgPicker();break;
    case 73:bgDim_=(bgDim_+d+4)%4;saveSettings();setToast(std::string("Độ che nền ảnh: ")+kBgDimNames[bgDim_]);break;
    case 74:clearBackground();break;
    case 50:ringStyle_=(ringStyle_+d+12)%12;saveSettings();setToast(std::string("Vòng sáng: ")+kRingNames[ringStyle_]);break;
    case 51:ringSpeed_=(ringSpeed_+d+5)%5;saveSettings();setToast(std::string("Tốc độ vòng sáng: ")+kSpeedNames[ringSpeed_]);break;
    case 52:ringBright_=(ringBright_+d+4)%4;saveSettings();setToast(std::string("Độ sáng vòng sáng: ")+kBrightNames[ringBright_]);break;
    case 53:ringFrame_=!ringFrame_;saveSettings();setToast(ringFrame_?"Bật vòng sáng khung chính":"Tắt vòng sáng khung chính");break;
    case 54:ringTabs_=!ringTabs_;saveSettings();setToast(ringTabs_?"Bật vòng sáng quanh tab":"Tắt vòng sáng quanh tab");break;
    case 55:ringDialogs_=!ringDialogs_;saveSettings();setToast(ringDialogs_?"Bật vòng sáng hộp thoại":"Tắt vòng sáng hộp thoại");break;
    case 57:ringColor_=(ringColor_+d+11)%11;saveSettings();setToast(std::string("Màu vòng sáng: ")+kRingColorNames[ringColor_]);break;
    case 58:ringThick_=(ringThick_+d+3)%3;saveSettings();setToast(std::string("Độ dày vòng sáng: ")+kThickNames[ringThick_]);break;
    case 59:ringHalo_=(ringHalo_+d+3)%3;saveSettings();setToast(std::string("Tỏa sáng: ")+kHaloNames[ringHalo_]);break;
    case 60:ringDir_=ringDir_?0:1;saveSettings();setToast(std::string("Hướng chạy: ")+kDirNames[ringDir_]);break;
    case 56:ringStyle_=1;ringColor_=0;ringSpeed_=2;ringBright_=2;ringThick_=1;ringHalo_=1;ringDir_=0;ringFrame_=ringTabs_=ringDialogs_=true;saveSettings();setToast("Đã đặt lại vòng sáng");break;
    case 40:startWifiJob("toggle");break;
    case 10:startSwapJob("disable","");break;
    case 11:case 12:case 13:case 14:case 15:pendingSwapMb_=kSwapMb[id-11];confirm_=true;confirmKind_=5;confirmYes_=false;break;
    case 16:confirm_=true;confirmKind_=7;confirmYes_=false;break;
    case 17:startNotifyJob(true);break;
    case 20:confirm_=true;confirmKind_=2;confirmYes_=false;break;
    case 21:confirm_=true;confirmKind_=1;confirmYes_=false;break;
    case 22:confirm_=true;confirmKind_=9;confirmYes_=false;break;
    case 23:confirm_=true;confirmKind_=10;confirmYes_=false;break;
    case 24:{
      const AppEntry* wpe=nullptr;for(const auto& a:cachedApps_)if(a.id=="WPE")wpe=&a;
      if(!wpe)setToast("Không thấy thư mục WPE trong Apps");
      else{std::string m;launchPid_=manager.launch(*wpe,m);setToast(m);}
      break;}
    default:break;
  }
}
bool UI::settingsAction(int action,AppManager&manager){
  if(setFocus_==0){
    if(action==1||action==2){setCat_=(setCat_+(action==2?1:5))%6;cursor_=0;scroll_=0;return true;}
    if(action==5||action==4){setFocus_=1;cursor_=0;scroll_=0;return true;}
    if(action==3)return true;
    return false; // B -> về Dashboard; các nút khác dùng xử lý chung
  }
  auto rows=settingsRows();int n=(int)rows.size();if(n<1)n=1;cursor_=std::clamp(cursor_,0,n-1);
  if(action==1){cursor_=std::max(0,cursor_-1);return true;}
  if(action==2){cursor_=std::min(n-1,cursor_+1);return true;}
  if(action==6){setFocus_=0;return true;}
  if(rows.empty())return action>=3&&action<=5;
  const SRow&r=rows[cursor_];
  if(action==3||action==4){if(r.kind==0)settingsApply(r.id,action==4?1:-1,manager);return true;}
  if(action==5){if(r.kind<2)settingsApply(r.id,1,manager);return true;}
  return false;
}
// Trang Cài đặt phóng theo cùng mục "Cỡ chữ" (zoom_): chữ, ô và khoảng cách cùng tỉ lệ.
double UI::setScale() const{static const double f[6]={0.85,0.92,1.0,1.12,1.25,1.4};return f[std::clamp(zoom_,-2,3)+2];}
// Khung "Xem trước" (cho mục Giao diện và Vòng sáng) cao theo cỡ chữ và nằm sát đáy 666.
static int previewH(double f){return (int)std::lround(112*f);}
static int previewTop(double f){return 666-previewH(f);}
// Hàng một dòng; mô tả của mục đang chọn nằm ở một ô chung dưới danh sách.
static int setStep(double f){return (int)std::lround(52*f);}
static int setInfoH(double f){return (int)std::lround(46*f);}
int UI::settingsVisible() const{
  const double f=setScale();
  const int bottom=(setCat_<=1?previewTop(f)-8:666)-setInfoH(f)-8;
  return std::max(2,std::min(9,(bottom-220+6)/setStep(f)));
}
void UI::renderSettings(const SystemSnapshot&){
  const double f=setScale();
  auto P=[&](int base){return std::max(9,(int)std::lround(base*f));};            // co chu
  auto T=[&](const std::string&s,int x,int y,SDL_Color c,int base,int maxW=0){   // chu co gioi han be rong: cat "..."
    int px=P(base);std::string t=maxW>0?fitPx(s,maxW,px):s;textPx(t,x,y,c,px);};
  auto W=[&](const std::string&s,int base){return textWidthPx(s,P(base));};
  // Cot trai: danh muc (chỉ tên, mô tả hiện ở ô thông tin)
  const int stepL=std::min(70,(int)std::lround(58*f)),hL=stepL-8;
  panel({48,176,236,490},18,TH.card);
  for(int i=0;i<6;i++){
    SDL_Rect r{58,188+i*stepL,216,hL};bool cur=i==setCat_;
    if(cur){panel(r,12,setFocus_==0?TH.sel2:TH.sel);panel({r.x,r.y+10,4,r.h-20},2,TH.accent);}
    {int cs=20;while(cs>12&&W(kCats[i].name,cs)>r.w-20)--cs;T(kCats[i].name,r.x+14,r.y+(r.h-P(cs))/2-2,cur?TH.textHi:TH.text,cs,r.w-20);}
    if(i==2&&(!otaAvail_.empty()||!appUpd_.empty()))drawBadge(r.x+r.w-16,r.y+r.h/2,6);
  }
  {int ss=13;while(ss>9&&W("START: mở nhanh Cài đặt",ss)>212)--ss;T("START: mở nhanh Cài đặt",62,640,TH.muted,ss,212);}
  // Cot phai: noi dung
  auto rows=settingsRows();int n=(int)rows.size();
  const int vis=settingsVisible();
  T(kCats[setCat_].name,308,182,TH.accent,22);
  if(n>vis){const std::string cnt=std::to_string(cursor_+1)+"/"+std::to_string(n);T(cnt,968-W(cnt,14),188,TH.muted,14);}
  int first=std::min(scroll_,std::max(0,n-vis));
  const int step=setStep(f),rowH=step-6;
  for(int i=first;i<n&&i<first+vis;i++){
    const SRow&w=rows[i];SDL_Rect r{300,220+(i-first)*step,668,rowH};bool cur=setFocus_==1&&i==cursor_;
    panel(r,11,cur?TH.sel:TH.card);
    if(cur)panel({r.x,r.y+10,4,r.h-20},2,TH.accent);
    int xr=r.x+r.w-20;
    if(w.id==1){ // hang o mau
      for(int k=6;k>=0;--k){int cs=(int)std::lround(28*f);SDL_Rect c{xr-cs,r.y+(r.h-cs)/2,cs,cs};xr-=cs+6;
        if(k==accentIdx_)panel({c.x-3,c.y-3,c.w+6,c.h+6},17,cur?TH.textHi:TH.text2);
        panel(c,14,SDL_Color{kAccentRgb[k].r,kAccentRgb[k].g,kAccentRgb[k].b,255});}
      xr=r.x+r.w-20-7*((int)std::lround(28*f)+6);
    }else if(w.kind==0||w.kind==2){
      if(w.value.empty())continue;
      bool on=w.value=="BẬT";SDL_Color vc=cur?TH.accent:(on?TH.good:TH.text);
      std::string v=cur&&w.kind==0?"‹  "+w.value+"  ›":w.value;
      const int vMax=r.w*45/100-P(24);                       // ô giá trị không chiếm quá ~45% hàng
      if(W(v,21)>vMax)v=fitPx(v,vMax,P(21));
      int vw=W(v,21);
      int bh=(int)std::lround(36*f);
      panel({xr-vw-24,r.y+(r.h-bh)/2,vw+24,bh},10,cur?TH.sel2:TH.card2);T(v,xr-vw-12,r.y+(r.h-P(21))/2-2,vc,21);
      xr=xr-vw-30;
    }else if(cur){T("Nhấn A",xr-70,r.y+(r.h-P(16))/2,TH.accent,16);xr-=80;}
    T(w.title,r.x+18,r.y+(r.h-P(22))/2-2,cur?TH.textHi:TH.text,22,xr-(r.x+22)-10);
    if((w.id==16&&!otaAvail_.empty())||(w.id==17&&!appUpd_.empty()))drawBadge(r.x+r.w-112,r.y+r.h/2,7);
  }
  {  // ô thông tin: mô tả mục đang chọn (hoặc danh mục khi đang ở cột trái)
    const int ih=setInfoH(f),iy=(setCat_<=1?previewTop(f)-8:666)-ih;
    std::string info=kCats[setCat_].sub;
    if(setFocus_==1&&cursor_<n)info=rows[cursor_].help.empty()?std::string("Trái/Phải đổi giá trị · A áp dụng · B về danh mục"):std::string(rows[cursor_].help);
    else info+="  ·  Áp dụng cho toàn bộ One All, tự lưu khi thay đổi.";
    panel({300,iy,668,ih},11,TH.card2);panel({312,iy+ih/2-4,8,8},4,TH.accent);
    T(info,332,iy+(ih-P(18))/2-2,TH.text2,18,624);
  }
  // Xem truoc (chi o muc Giao dien va Vong sang): khung, o va chu deu co theo cung ti le
  if(setCat_<=1){
    const int ph=previewH(f),py=previewTop(f),pad=P(20),g=P(12),rowY=py+P(30),rowH2=P(40);
    SDL_Rect p{300,py,668,ph};panel(p,16,TH.card);
    const int rightEdge=p.x+p.w-pad;
    if(setCat_==0){
      T("XEM TRƯỚC",p.x+pad,p.y+P(8),TH.muted,14);
      const std::string tabTxt="Tab đang chọn",selTxt="› Hàng được chọn";
      SDL_Rect tabd{p.x+pad,rowY,W(tabTxt,16)+2*P(12),rowH2};
      panel(tabd,12,TH.tabOn);T(tabTxt,tabd.x+P(12),tabd.y+(rowH2-P(16))/2,TH.accent,16,tabd.w-P(16));
      const int selX=tabd.x+tabd.w+g;
      SDL_Rect seld{selX,rowY,std::min(W(selTxt,16)+2*P(12),rightEdge-selX),rowH2};
      panel(seld,12,TH.sel);T(selTxt,seld.x+P(12),seld.y+(rowH2-P(16))/2,TH.textHi,16,seld.w-P(24));
      const int barX=seld.x+seld.w+g;
      if(rightEdge-barX>P(40)){
        SDL_Rect bar{barX,rowY+(rowH2-P(12))/2,rightEdge-barX,P(12)};
        panel(bar,6,TH.track);panel({bar.x,bar.y,bar.w*6/10,bar.h},6,TH.bar);
      }
      // chu chinh / phu / mo: mot hang chu duoi cac o
      const int legY=rowY+rowH2+P(8);int lx=p.x+pad;
      const std::string l1="Chữ chính",l2="Chữ phụ",l3="Mờ";
      T(l1,lx,legY,TH.text,15);lx+=W(l1,15)+P(24);
      T(l2,lx,legY,TH.text2,15);lx+=W(l2,15)+P(24);
      T(l3,lx,legY,TH.muted,15,std::max(0,rightEdge-lx));
    }else{
      SDL_Rect tabd{p.x+pad,rowY,P(150),rowH2};SDL_Rect demo{tabd.x+tabd.w+g,rowY,rightEdge-(tabd.x+tabd.w+g),rowH2};
      panel(tabd,12,TH.tabOn);panel(demo,14,TH.card2);
      T("Tab",tabd.x+(tabd.w-W("Tab",17))/2,tabd.y+(rowH2-P(17))/2,TH.accent,17);
      std::string nm=std::string("Xem trước: ")+kRingNames[ringStyle_];if(ringStyle_>0&&ringColor_>0)nm+=std::string(" · ")+kRingColorNames[ringColor_];
      T(nm,demo.x+P(10),demo.y+(rowH2-P(17))/2,TH.text,17,demo.w-P(20));
      if(ringStyle_>0){drawRing(tabd,12,ringStyle_,17,0.55,true);drawRing(demo,14,ringStyle_,21,0.9,true);}
    }
  }
}
}
