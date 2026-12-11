// Tab "Cài đặt": tùy chỉnh CHUNG cho toàn bộ One All (giao diện, hệ thống, bảo trì).
// Bố cục chuẩn 2 cột: danh mục bên trái, mục cài đặt bên phải. Lưu vào settings.conf.
#include "ui.hpp"
#include "theme.hpp"
#include "wifi.hpp"
#include "iconstyle.hpp"
#include <algorithm>
#include <fstream>
#include <cstdio>
#include <cstdlib>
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
const Cat kCats[5]={{"Giao diện","Màu, bo góc, icon, ảnh nền"},{"Vòng sáng","Lửa, băng, nước, cầu vồng, điện..."},{"Hệ thống","Wi-Fi, RAM ảo, cập nhật"},{"Bảo trì","Khôi phục, ẩn app, nguồn, trình duyệt"},{"Giới thiệu","Phiên bản, tệp cấu hình"}};
std::string shortS(const std::string&s,size_t n){ // n = số KÝ TỰ (không phải byte) để chữ tiếng Việt không bị cắt sớm
  size_t chars=0;for(unsigned char ch:s)if((ch&0xC0)!=0x80)++chars;if(chars<=n)return s;
  size_t keep=n>3?n-3:n,seen=0,i=0;for(;i<s.size();++i){if((static_cast<unsigned char>(s[i])&0xC0)!=0x80){if(seen==keep)break;++seen;}}
  return s.substr(0,i)+"...";}
std::string settingsPath(){return appHome()+"/settings.conf";}
}
int UI::textWidth(const std::string&s0,int size){const std::string s=tr(s0);
  if(!font_.ok())return 0;
  return font_.width(s, basePxFor(size)*tk());   // cung co chu voi text() de can le/dong khung khop
}
void UI::applyThemeNow(){themeRef()=buildTheme(modeIdx_,accentIdx_,radiusIdx_);clearTextCache();}
void UI::loadSettings(){
  std::ifstream f(settingsPath());std::string line;
  while(std::getline(f,line)){auto eq=line.find('=');if(eq==std::string::npos||line[0]=='#')continue;
    std::string k=trim(line.substr(0,eq));if(k=="lang"){gLang=trim(line.substr(eq+1))=="en"?kLangEn:kLangVi;continue;}if(k=="bg_path"){bgPath_=trim(line.substr(eq+1));continue;}if(k=="bird_name"){birdName_=cleanBirdName(line.substr(eq+1));continue;}int v=0;try{v=std::stoi(trim(line.substr(eq+1)));}catch(...){continue;}
    if(k=="mode")modeIdx_=std::clamp(v,0,2);else if(k=="accent")accentIdx_=std::clamp(v,0,6);else if(k=="radius")radiusIdx_=std::clamp(v,0,2);
    else if(k=="hints")showHints_=v!=0;else if(k=="grid")grid_=v!=0;else if(k=="zoom"){zoom_=std::clamp(v,-2,3);applyZoomText();}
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
   o<<"# One All - cai dat chung (tu dong ghi)\nmode="<<modeIdx_<<"\naccent="<<accentIdx_<<"\nradius="<<radiusIdx_<<"\ntelex="<<(osk_.telex?1:0)<<"\nhints="<<(showHints_?1:0)<<"\ngrid="<<(grid_?1:0)<<"\nzoom="<<zoom_<<"\nring_style="<<ringStyle_<<"\nring_color="<<ringColor_<<"\nring_speed2="<<ringSpeed_<<"\nring_bright2="<<ringBright_<<"\nring_thick="<<ringThick_<<"\nring_halo="<<ringHalo_<<"\nring_dir="<<ringDir_<<"\nring_frame="<<(ringFrame_?1:0)<<"\nring_tabs="<<(ringTabs_?1:0)<<"\nring_dialogs="<<(ringDialogs_?1:0)<<"\nicon_style="<<iconStyle_<<"\nicon_fallback="<<(iconFallback_?1:0)<<"\nbird_alert="<<(birdAlertOn_?1:0)<<"\nbg_dim="<<bgDim_<<"\nbubble_color="<<bubbleColor_<<"\nbird_name="<<birdName_<<"\nbg_path="<<bgPath_<<"\nlang="<<(gLang==kLangEn?"en":"vi")<<"\n";
   if(!o)return;}
  std::rename(tmp.c_str(),settingsPath().c_str());
}
std::vector<UI::SRow> UI::settingsRows() const {
  std::vector<SRow> v;const SystemSnapshot&s=cachedSnapshot_;
  if(setCat_==0){
    v.push_back({"Ngôn ngữ","Đổi chữ trên toàn bộ One All",gLang==kLangEn?"English":"Tiếng Việt",75,0});
    v.push_back({"Chế độ nền","Tối, siêu tối (tiết kiệm pin màn OLED) hoặc sáng",kModeNames[modeIdx_],0,0});
    v.push_back({"Màu nhấn",std::string("Màu chủ đạo của toàn bộ app: ")+kAccentNames[accentIdx_],"",1,0});
    v.push_back({"Bo góc","Độ bo của thẻ, nút và hộp thoại",kRadiusNames[radiusIdx_],2,0});
    v.push_back({"Thanh hướng dẫn phím","Dòng gợi ý nút bấm ở cuối màn hình",showHints_?"BẬT":"TẮT",3,0});
    v.push_back({"Dạng xem ứng dụng","Lưới hoặc danh sách ở tab Ứng dụng",grid_?"Lưới":"Danh sách",4,0});
    v.push_back({"Cỡ hiển thị ứng dụng","Cỡ chữ + số cột ở tab Ứng dụng: Rất bé - Bé - Vừa - Khá to - To - Rất to (◄ ► để đổi)",zoomLabel(),5,0});
    v.push_back({"Kiểu icon ứng dụng","Gốc · iOS · 3D · Kính · Tròn cho icon tab Ứng dụng",kIconStyleNames[iconStyle_],70,0});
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
  switch(id){
    case 0:modeIdx_=(modeIdx_+d+3)%3;changed(std::string("Chế độ nền: ")+kModeNames[modeIdx_]);break;
    case 1:accentIdx_=(accentIdx_+d+7)%7;changed(std::string("Màu nhấn: ")+kAccentNames[accentIdx_]);break;
    case 2:radiusIdx_=(radiusIdx_+d+3)%3;changed(std::string("Bo góc: ")+kRadiusNames[radiusIdx_]);break;
    case 3:showHints_=!showHints_;saveSettings();setToast(showHints_?"Hiện thanh hướng dẫn phím":"Ẩn thanh hướng dẫn phím");break;
    case 4:grid_=!grid_;saveSettings();setToast(grid_?"Dạng lưới":"Dạng danh sách");break;
    case 5:zoom_=std::clamp(zoom_+d,-2,3);applyZoomText();saveSettings();setToast("Cỡ hiển thị ứng dụng: "+zoomLabel());break;
    case 6:modeIdx_=0;accentIdx_=0;radiusIdx_=1;showHints_=true;grid_=true;zoom_=0;applyZoomText();iconStyle_=0;iconFallback_=true;changed("Đã đặt lại giao diện về mặc định");break;
    case 75:gLang=gLang==kLangEn?kLangVi:kLangEn;saveSettings();setToast(gLang==kLangEn?"Switched to English":"Đã đổi sang tiếng Việt");break;
    case 70:iconStyle_=(iconStyle_+d+kIconStyleCount)%kIconStyleCount;clearIconCache();saveSettings();setToast(std::string("Kiểu icon: ")+kIconStyleNames[iconStyle_]);break;
    case 71:iconFallback_=!iconFallback_;saveSettings();setToast(iconFallback_?"Icon nhóm cho app không có icon":"Hiện chữ cái đầu cho app không có icon");break;
    case 78:bubbleColor_=bubbleCycle(bubbleColor_,d);saveSettings();setToast(std::string("Màu khung: ")+kBubblePals[bubbleColor_].name);break;
    case 76:birdAlertOn_=!birdAlertOn_;saveSettings();setToast(birdAlertOn_?"Chim sẽ bay quanh ổ báo lỗi":"Tắt chim báo lỗi: lỗi chỉ hiện thông báo chữ");break;
    case 77:{const bool was=birdAlertOn_;birdAlertOn_=true;birdAlert("Thử nghiệm chim báo lỗi","\"Game mẫu\" bị lỗi truy cập bộ nhớ (SIGSEGV) nên tắt đột ngột sau 3 giây. Đây chỉ là bản thử, không có lỗi thật.");birdAlertOn_=was;if(page_==3){}}break;
    case 72:openBgPicker();break;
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
    if(action==1||action==2){setCat_=(setCat_+(action==2?1:4))%5;cursor_=0;scroll_=0;return true;}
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
void UI::renderSettings(const SystemSnapshot&){
  // Cột trái: danh mục
  panel({48,176,236,490},TH.card.a?18:18,TH.card);
  for(int i=0;i<5;i++){
    SDL_Rect r{58,188+i*68,216,60};bool cur=i==setCat_;
    if(cur){panel(r,12,setFocus_==0?TH.sel2:TH.sel);panel({r.x,r.y+12,4,r.h-24},2,TH.accent);}
    text(kCats[i].name,r.x+18,r.y+8,cur?TH.textHi:TH.text,18);
    if(i==2&&(!otaAvail_.empty()||!appUpd_.empty()))drawBadge(r.x+r.w-16,r.y+16,6); // có cập nhật trong mục Hệ thống
    text(shortS(kCats[i].sub,30),r.x+18,r.y+34,cur?TH.text2:TH.muted,14);
  }
  text("START: mở nhanh Cài đặt",62,628,TH.muted,14);
  // Cột phải: nội dung
  auto rows=settingsRows();int n=(int)rows.size();
  text(kCats[setCat_].name,308,182,TH.accent,22);
  text("Áp dụng cho toàn bộ One All, tự lưu khi thay đổi.",308+textWidth(kCats[setCat_].name,22)+18,188,TH.muted,14);
  int first=std::min(scroll_,std::max(0,n-5));
  for(int i=first;i<n&&i<first+5;i++){
    const SRow&w=rows[i];SDL_Rect r{300,220+(i-first)*68,668,60};bool cur=setFocus_==1&&i==cursor_;
    panel(r,13,cur?TH.sel:TH.card);
    if(cur)panel({r.x,r.y+12,4,r.h-24},2,TH.accent);
    text(shortS(w.title,w.kind==1?46:34),r.x+22,r.y+7,cur?TH.textHi:TH.text,18);
    if((w.id==16&&!otaAvail_.empty())||(w.id==17&&!appUpd_.empty()))drawBadge(r.x+r.w-112,r.y+r.h/2,7);
    text(shortS(w.help,w.kind==1?64:(w.kind==2?64:52)),r.x+22,r.y+34,TH.muted,14);
    int xr=r.x+r.w-20;
    if(w.id==1){ // hàng ô màu
      for(int k=6;k>=0;--k){SDL_Rect c{xr-28,r.y+16,28,28};xr-=34;
        if(k==accentIdx_)panel({c.x-3,c.y-3,c.w+6,c.h+6},17,cur?TH.textHi:TH.text2);
        panel(c,14,SDL_Color{kAccentRgb[k].r,kAccentRgb[k].g,kAccentRgb[k].b,255});}
    }else if(w.kind==0||w.kind==2){
      if(w.value.empty())continue;
      bool on=w.value=="BẬT";SDL_Color vc=cur?TH.accent:(on?TH.good:TH.text);
      std::string v=cur&&w.kind==0?"‹  "+w.value+"  ›":w.value;int tw=textWidth(v,18);
      panel({xr-tw-24,r.y+13,tw+24,34},10,cur?TH.sel2:TH.card2);text(v,xr-tw-12,r.y+19,vc,18);
    }else if(cur){text("Nhấn A",xr-70,r.y+20,TH.accent,16);}
  }
  if(n>5){text(std::to_string(cursor_+1)+"/"+std::to_string(n),920,182,TH.muted,14);}
  // Xem trước (chỉ ở mục Giao diện)
  if(setCat_==0){
    SDL_Rect p{300,566,668,100};panel(p,16,TH.card);
    text("XEM TRƯỚC",p.x+20,p.y+10,TH.muted,14);
    panel({p.x+20,p.y+36,150,44},12,TH.tabOn);text("Tab đang chọn",p.x+32,p.y+46,TH.accent,16);
    panel({p.x+184,p.y+36,200,44},12,TH.sel);text("› Hàng được chọn",p.x+198,p.y+46,TH.textHi,16);
    panel({p.x+398,p.y+36,246,12},6,TH.track);panel({p.x+398,p.y+36,160,12},6,TH.bar);
    text("Chữ chính",p.x+398,p.y+54,TH.text,15);text("Chữ phụ",p.x+500,p.y+54,TH.text2,15);text("Mờ",p.x+590,p.y+54,TH.muted,15);
  }else if(setCat_==1){
    SDL_Rect p{300,566,668,100};panel(p,16,TH.card);
    SDL_Rect tabd{322,590,150,52},demo{496,586,452,60};panel(tabd,12,TH.tabOn);panel(demo,14,TH.card2);
    text("Tab",tabd.x+(tabd.w-textWidth("Tab",17))/2,tabd.y+15,TH.accent,17);
    std::string nm=std::string("Xem trước: ")+kRingNames[ringStyle_];if(ringStyle_>0&&ringColor_>0)nm+=std::string(" · ")+kRingColorNames[ringColor_];
    text(shortS(nm,44),demo.x+(demo.w-textWidth(shortS(nm,44),17))/2,demo.y+20,TH.text,17);
    if(ringStyle_>0){drawRing(tabd,12,ringStyle_,17,0.55,true);drawRing(demo,14,ringStyle_,21,0.9,true);}
  }else{
    text("Trái/Phải đổi giá trị · A áp dụng · B về danh mục",308,590,TH.muted,15);
  }
}
}
