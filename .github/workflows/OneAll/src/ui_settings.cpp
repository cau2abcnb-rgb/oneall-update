// Tab "Cài đặt": tùy chỉnh CHUNG cho toàn bộ One All (giao diện, hệ thống, bảo trì).
// Bố cục chuẩn 2 cột: danh mục bên trái, mục cài đặt bên phải. Lưu vào settings.conf.
#include "ui.hpp"
#include "theme.hpp"
#include "wifi.hpp"
#include <algorithm>
#include <fstream>
#include <cstdio>
#include <cstdlib>
namespace oneall {
namespace {
const int kSwapMb[5]={256,512,768,1024,2048};
struct Cat{const char*name;const char*sub;};
const char* const kRingNames[8]={"Tắt","Ánh sáng chạy","Lửa cháy","Băng giá","Nước chảy","Cầu vồng","Tia điện","Neon thở"};
const char* const kSpeedNames[3]={"Chậm","Vừa","Nhanh"};
const char* const kBrightNames[3]={"Mờ","Vừa","Rực"};
const Cat kCats[5]={{"Giao diện","Màu sắc, bo góc, hiển thị"},{"Vòng sáng","Lửa, băng, nước, cầu vồng, điện..."},{"Hệ thống","Wi-Fi, RAM ảo, cập nhật"},{"Bảo trì","Khôi phục, ẩn app, nguồn, trình duyệt"},{"Giới thiệu","Phiên bản, tệp cấu hình"}};
std::string shortS(const std::string&s,size_t n){if(s.size()<=n)return s;size_t c=n-3;while(c>0&&(static_cast<unsigned char>(s[c])&0xC0)==0x80)--c;return s.substr(0,c)+"...";}
std::string settingsPath(){return appHome()+"/settings.conf";}
}
int UI::textWidth(const std::string&s,int size){
  int sel=size>=28?2:(size<=17?0:1);const FontFace*f=sel==2?&largeFont_:(sel==0?&smallFont_:&font_);if(!f->ok())f=&font_;return f->ok()?f->width(s):0;
}
void UI::applyThemeNow(){themeRef()=buildTheme(modeIdx_,accentIdx_,radiusIdx_);clearTextCache();}
void UI::loadSettings(){
  std::ifstream f(settingsPath());std::string line;
  while(std::getline(f,line)){auto eq=line.find('=');if(eq==std::string::npos||line[0]=='#')continue;
    std::string k=trim(line.substr(0,eq));int v=0;try{v=std::stoi(trim(line.substr(eq+1)));}catch(...){continue;}
    if(k=="mode")modeIdx_=std::clamp(v,0,2);else if(k=="accent")accentIdx_=std::clamp(v,0,6);else if(k=="radius")radiusIdx_=std::clamp(v,0,2);
    else if(k=="hints")showHints_=v!=0;else if(k=="grid")grid_=v!=0;else if(k=="zoom")zoom_=std::clamp(v,-2,3);
     else if(k=="ring_style")ringStyle_=std::clamp(v,0,7);else if(k=="ring_speed")ringSpeed_=std::clamp(v,0,2);else if(k=="ring_bright")ringBright_=std::clamp(v,0,2);
     else if(k=="ring_frame")ringFrame_=v!=0;else if(k=="ring_tabs")ringTabs_=v!=0;else if(k=="ring_dialogs")ringDialogs_=v!=0;}
  themeRef()=buildTheme(modeIdx_,accentIdx_,radiusIdx_);
}
void UI::saveSettings(){
  std::string tmp=settingsPath()+".tmp";
  {std::ofstream o(tmp);if(!o)return;
   o<<"# One All - cai dat chung (tu dong ghi)\nmode="<<modeIdx_<<"\naccent="<<accentIdx_<<"\nradius="<<radiusIdx_<<"\nhints="<<(showHints_?1:0)<<"\ngrid="<<(grid_?1:0)<<"\nzoom="<<zoom_<<"\nring_style="<<ringStyle_<<"\nring_speed="<<ringSpeed_<<"\nring_bright="<<ringBright_<<"\nring_frame="<<(ringFrame_?1:0)<<"\nring_tabs="<<(ringTabs_?1:0)<<"\nring_dialogs="<<(ringDialogs_?1:0)<<"\n";
   if(!o)return;}
  std::rename(tmp.c_str(),settingsPath().c_str());
}
std::vector<UI::SRow> UI::settingsRows() const {
  std::vector<SRow> v;const SystemSnapshot&s=cachedSnapshot_;
  if(setCat_==0){
    v.push_back({"Chế độ nền","Tối, siêu tối (tiết kiệm pin màn OLED) hoặc sáng",kModeNames[modeIdx_],0,0});
    v.push_back({"Màu nhấn",std::string("Màu chủ đạo của toàn bộ app: ")+kAccentNames[accentIdx_],"",1,0});
    v.push_back({"Bo góc","Độ bo của thẻ, nút và hộp thoại",kRadiusNames[radiusIdx_],2,0});
    v.push_back({"Thanh hướng dẫn phím","Dòng gợi ý nút bấm ở cuối màn hình",showHints_?"BẬT":"TẮT",3,0});
    v.push_back({"Dạng xem ứng dụng","Lưới hoặc danh sách ở tab Ứng dụng",grid_?"Lưới":"Danh sách",4,0});
    v.push_back({"Cỡ hiển thị ứng dụng","Số cột/chiều cao hàng ở tab Ứng dụng (-2 đến 3)",std::to_string(zoom_),5,0});
    v.push_back({"Đặt lại giao diện","Về mặc định: tối, xanh ngọc, bo vừa, dạng lưới","",6,1});
  }else if(setCat_==1){
    v.push_back({"Kiểu vòng sáng","Tắt · Ánh sáng chạy · Lửa · Băng · Nước · Cầu vồng · Tia điện · Neon",kRingNames[ringStyle_],50,0});
    v.push_back({"Tốc độ vòng sáng","Chậm, vừa hoặc nhanh",kSpeedNames[ringSpeed_],51,0});
    v.push_back({"Độ sáng vòng sáng","Mờ, vừa hoặc rực",kBrightNames[ringBright_],52,0});
    v.push_back({"Vòng sáng quanh khung chính","Viền ngoài của mọi màn hình trong One All",ringFrame_?"BẬT":"TẮT",53,0});
    v.push_back({"Vòng sáng quanh các tab","Dashboard, Ứng dụng, Chẩn đoán, Cài đặt, Công cụ",ringTabs_?"BẬT":"TẮT",54,0});
    v.push_back({"Vòng sáng hộp thoại","Hộp xác nhận, menu app, báo cáo, hộp OTA",ringDialogs_?"BẬT":"TẮT",55,0});
    v.push_back({"Đặt lại vòng sáng","Về mặc định: ánh sáng chạy, tốc độ vừa, độ sáng vừa, bật hết","",56,1});
  }else if(setCat_==2){
    std::uint64_t curMb=s.swapActive?s.swapTotalKb/1024:0;
    {const char* wv=wifiPid_>0?"ĐANG XỬ LÝ":s.wifiState==kWifiOff?"TẮT":(s.wifiState>=kWifiOnNoLink&&s.wifiState<=kWifiConnected)?"BẬT":s.wifiState==kWifiNone?"KHÔNG CÓ":"?";
     v.push_back({"Wi-Fi",s.wifiText+" · A bật/tắt",wv,40,0});}
    v.push_back({"Tắt RAM ảo","Gỡ swap do One All tạo và xóa file swap","",10,1});
    for(int k=0;k<5;k++){bool on=curMb>0&&(std::uint64_t)(kSwapMb[k]*0.95)<=curMb&&curMb<=(std::uint64_t)kSwapMb[k]+8;
      v.push_back({std::string(on?"● ":"")+"Bật RAM ảo "+std::to_string(kSwapMb[k])+" MB",on?"Đang dùng ("+s.swapBackend+"). Chọn lại để áp dụng lại":"Chậm hơn RAM thật; có xác nhận trước khi bật","",11+k,1});}
    v.push_back({"Kiểm tra cập nhật One All (OTA)",std::string("Hiện tại v")+ONEALL_VERSION+" · oneall_update.zip hoặc URL trong ota.conf","",16,1});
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
    case 5:zoom_=std::clamp(zoom_+d,-2,3);saveSettings();setToast("Cỡ hiển thị ứng dụng: "+std::to_string(zoom_));break;
    case 6:modeIdx_=0;accentIdx_=0;radiusIdx_=1;showHints_=true;grid_=true;zoom_=0;changed("Đã đặt lại giao diện về mặc định");break;
    case 50:ringStyle_=(ringStyle_+d+8)%8;saveSettings();setToast(std::string("Vòng sáng: ")+kRingNames[ringStyle_]);break;
    case 51:ringSpeed_=(ringSpeed_+d+3)%3;saveSettings();setToast(std::string("Tốc độ vòng sáng: ")+kSpeedNames[ringSpeed_]);break;
    case 52:ringBright_=(ringBright_+d+3)%3;saveSettings();setToast(std::string("Độ sáng vòng sáng: ")+kBrightNames[ringBright_]);break;
    case 53:ringFrame_=!ringFrame_;saveSettings();setToast(ringFrame_?"Bật vòng sáng khung chính":"Tắt vòng sáng khung chính");break;
    case 54:ringTabs_=!ringTabs_;saveSettings();setToast(ringTabs_?"Bật vòng sáng quanh tab":"Tắt vòng sáng quanh tab");break;
    case 55:ringDialogs_=!ringDialogs_;saveSettings();setToast(ringDialogs_?"Bật vòng sáng hộp thoại":"Tắt vòng sáng hộp thoại");break;
    case 56:ringStyle_=1;ringSpeed_=1;ringBright_=1;ringFrame_=ringTabs_=ringDialogs_=true;saveSettings();setToast("Đã đặt lại vòng sáng");break;
    case 40:startWifiJob("toggle");break;
    case 10:startSwapJob("disable","");break;
    case 11:case 12:case 13:case 14:case 15:pendingSwapMb_=kSwapMb[id-11];confirm_=true;confirmKind_=5;confirmYes_=false;break;
    case 16:confirm_=true;confirmKind_=7;confirmYes_=false;break;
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
    text(shortS(w.title,w.id==20?46:40),r.x+22,r.y+7,cur?TH.textHi:TH.text,18);
    text(shortS(w.help,w.kind==1?78:58),r.x+22,r.y+34,TH.muted,14);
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
    SDL_Rect demo{420,586,428,60};panel(demo,14,TH.card2);
    std::string nm=std::string("Xem trước: ")+kRingNames[ringStyle_];text(nm,demo.x+(demo.w-textWidth(nm,17))/2,demo.y+20,TH.text,17);
    if(ringStyle_>0)drawRing(demo,ringStyle_,21,0.9,true);
  }else{
    text("Trái/Phải đổi giá trị · A áp dụng · B về danh mục",308,590,TH.muted,15);
  }
}
}
