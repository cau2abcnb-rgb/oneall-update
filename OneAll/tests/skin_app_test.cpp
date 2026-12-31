// Kiểm thử mục Cài đặt > "Con vật bay ở menu máy" (Chim / Phượng / Rồng) bằng ĐÚNG mã của One All (src/ui_settings.cpp).
// Gọi UI::settingsAction giống lúc bấm ◄ ► A trong app, rồi đọc file chimbay/skin trên đĩa để xem có đúng không.
// Chạy từ thư mục OneAll/:   sh tests/skin_test.sh      (hoặc xem lệnh dịch trong file đó)
#include <fstream>
#include <sstream>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <sys/stat.h>
#include <unistd.h>
#include "ui.hpp"
#include "i18n.hpp"
namespace oneall {
std::string appsRoot(){const char*p=std::getenv("ONEALL_APPS_ROOT");return p&&*p?p:"/mnt/SDCARD/Apps";}
std::string appHome(){const char*p=std::getenv("ONEALL_HOME");if(p&&*p)return p;return appsRoot()+"/ONE_ALL";}
std::string trim(std::string s){auto a=s.find_first_not_of(" \t\r\n");if(a==std::string::npos)return {};auto b=s.find_last_not_of(" \t\r\n");return s.substr(a,b-a+1);}
}
using namespace oneall;
static int fails=0,passes=0;
#define CK(c,msg) do{ if(c)++passes; else {++fails;std::printf("FAIL: %s\n",msg);} }while(0)
static std::string home;
static std::string skinPath(){return home+"/chimbay/skin";}
static bool exists(const std::string&p){struct stat st;return stat(p.c_str(),&st)==0;}
static std::string slurp(const std::string&p){std::ifstream f(p);std::stringstream ss;ss<<f.rdbuf();return ss.str();}
static void put(const std::string&s){std::ofstream o(skinPath());o<<s;}
static void rmSkin(){std::remove(skinPath().c_str());}
static std::string defPath(){return home+"/chimbay/skin.default";}
static void putDef(const std::string&v){std::ofstream o(defPath());o<<v;}
static void rmDef(){std::remove(defPath().c_str());}
static int rowIndex(UI&ui,int id){auto r=ui.settingsRows();for(size_t i=0;i<r.size();++i)if(r[i].id==id)return (int)i;return -1;}
static std::string rowValue(UI&ui,int id){auto r=ui.settingsRows();for(auto&x:r)if(x.id==id)return x.value;return "<khong co dong>";}
// Bấm một phím trong trang Cài đặt, đang đứng ở dòng "Con vật": action 3 = ◄, 4 = ►, 5 = A
static void press(UI&ui,AppManager&m,int action){ui.page_=3;ui.setFocus_=1;ui.setCat_=0;ui.cursor_=rowIndex(ui,79);ui.settingsAction(action,m);}

// Màu trung bình (R,G,B) của các điểm không trong suốt của một texture, đo bằng cách vẽ vào texture đích rồi đọc lại điểm ảnh
static double gPurple=0;   // tỉ lệ điểm tím sẫm của texture vừa đo (đặc trưng của chim cầu vồng)
static bool meanColor(UI&ui,SDL_Texture*t,double&R,double&G,double&B,int&w,int&h){
  if(!t)return false;SDL_QueryTexture(t,nullptr,nullptr,&w,&h);
  SDL_Texture*tg=SDL_CreateTexture(ui.renderer_,SDL_PIXELFORMAT_ARGB8888,SDL_TEXTUREACCESS_TARGET,w,h);if(!tg)return false;
  SDL_SetTextureBlendMode(tg,SDL_BLENDMODE_BLEND);SDL_SetRenderTarget(ui.renderer_,tg);SDL_SetRenderDrawColor(ui.renderer_,0,0,0,0);SDL_RenderClear(ui.renderer_);
  SDL_RenderCopy(ui.renderer_,t,nullptr,nullptr);
  std::vector<Uint32> px((size_t)w*h);SDL_RenderReadPixels(ui.renderer_,nullptr,SDL_PIXELFORMAT_ARGB8888,px.data(),w*4);
  SDL_SetRenderTarget(ui.renderer_,nullptr);SDL_DestroyTexture(tg);
  double r=0,g=0,b=0;long n=0,pu=0;for(Uint32 v:px){const unsigned a=v>>24;if(a<200)continue;const int rr=(v>>16)&255,gg=(v>>8)&255,bb=v&255;r+=rr;g+=gg;b+=bb;++n;if(bb>150&&gg<95&&bb>rr+30)++pu;}
  if(n<500)return false;R=r/n;G=g/n;B=b/n;gPurple=(double)pu/n;return true;}
// 0 = chim xanh-hồng, 1 = phượng (chim lông cầu vồng: nhiều điểm tím sẫm), 2 = rồng cam-vàng/kem; -1 = không rõ
static int classify(double R,double G,double B){if(gPurple>=0.012)return 1;if(B>R+15)return 0;if(R>=B)return 2;return -1;}
int main(){
  char tmpl[]="/tmp/oneall_skin_XXXXXX";char*d=mkdtemp(tmpl);if(!d){std::perror("mkdtemp");return 2;}
  home=d;setenv("ONEALL_HOME",d,1);mkdir((home+"/chimbay").c_str(),0755);
  UI ui;AppManager mgr;gLang=kLangVi;

  // --- dòng có trong Cài đặt > Giao diện, đúng loại (◄ ► đổi được)
  CK(rowIndex(ui,79)>=0,"Cài đặt > Giao diện có dòng 'Con vật bay ở menu máy'");
  { auto r=ui.settingsRows();int i=rowIndex(ui,79);CK(i>=0&&r[i].kind==0,"dòng Con vật là loại tuỳ chọn ◄ ► (kind 0)");
    CK(i>=0&&r[i].title=="Con vật bay ở menu máy","tiêu đề dòng đúng"); }

  // --- bản cài mới: chưa chọn (không có file skin) -> theo skin.default của gói; không có cả hai -> Chim
  rmSkin();rmDef();CK(rowValue(ui,79)=="Chim","không có skin, không có skin.default: hiện 'Chim'");
  rmSkin();putDef("rong\n");CK(rowValue(ui,79)=="Rồng","bản cài mới: theo skin.default = rong -> hiện 'Rồng'");
  rmSkin();putDef("phuong\n");CK(rowValue(ui,79)=="Phượng","skin.default = phuong -> hiện 'Phượng'");
  putDef("rong\n");put("chim\n");CK(rowValue(ui,79)=="Chim","người dùng đã chọn Chim (skin=chim) thắng skin.default=rong");
  put("phuong\n");CK(rowValue(ui,79)=="Phượng","người dùng chọn Phượng thắng skin.default=rong");

  // --- bấm ► từ trạng thái mặc định gói (Rồng): Rồng -> Chim -> Phượng -> Rồng, mỗi lần file skin ghi đúng
  rmSkin();putDef("rong\n");
  press(ui,mgr,4);CK(rowValue(ui,79)=="Chim","► từ Rồng (mặc định gói): sang 'Chim'");CK(slurp(skinPath())=="chim\n","► sang Chim: file skin = 'chim' (KHÔNG xoá file)");
  press(ui,mgr,4);CK(rowValue(ui,79)=="Phượng","► tiếp: 'Phượng'");CK(slurp(skinPath())=="phuong\n","► sang Phượng: file skin = 'phuong'");
  press(ui,mgr,4);CK(rowValue(ui,79)=="Rồng","► tiếp: 'Rồng'");CK(slurp(skinPath())=="rong\n","► sang Rồng: file skin = 'rong'");
  press(ui,mgr,4);CK(rowValue(ui,79)=="Chim","► tiếp: lại 'Chim' (vòng lặp bền)");
  CK(slurp(defPath())=="rong\n","skin.default của gói không bị app đụng tới");

  // --- bấm ◄ từ Chim: -> Rồng -> Phượng -> Chim
  put("chim\n");
  press(ui,mgr,3);CK(rowValue(ui,79)=="Rồng","◄ từ Chim: sang 'Rồng'");CK(slurp(skinPath())=="rong\n","◄ sang Rồng: file = 'rong'");
  press(ui,mgr,3);CK(rowValue(ui,79)=="Phượng","◄ từ Rồng: sang 'Phượng'");CK(slurp(skinPath())=="phuong\n","◄ sang Phượng: file = 'phuong'");
  press(ui,mgr,3);CK(rowValue(ui,79)=="Chim","◄ từ Phượng: về 'Chim'");CK(slurp(skinPath())=="chim\n","◄ về Chim: file = 'chim'");

  // --- nút A (action 5) cũng đổi tiến
  put("chim\n");press(ui,mgr,5);CK(rowValue(ui,79)=="Phượng","A từ Chim: sang 'Phượng'");press(ui,mgr,5);CK(rowValue(ui,79)=="Rồng","A từ Phượng: sang 'Rồng'");

  // --- file do bản cài sẵn (rong + xuống dòng), chữ hoa/thường lạ, rác
  put("rong\n");CK(rowValue(ui,79)=="Rồng","file 'rong\\n' như trong gói: hiện 'Rồng'");
  put("phuong");CK(rowValue(ui,79)=="Phượng","file 'phuong' không xuống dòng: hiện 'Phượng'");
  putDef("rong\n");
  put("rac\n");CK(rowValue(ui,79)=="Chim","file skin chứa chữ lạ: coi như 'Chim' (không rơi về mặc định), không lỗi");
  put("");CK(rowValue(ui,79)=="Chim","file skin rỗng: coi như 'Chim', không lỗi");
  put("rac\n");press(ui,mgr,4);CK(rowValue(ui,79)=="Phượng","từ file rác bấm ►: sang 'Phượng'");

  // --- thông báo (toast) sau khi đổi
  put("chim\n");press(ui,mgr,4);CK(ui.toast_.find("Phượng")!=std::string::npos&&ui.toast_.find("thoát One All")!=std::string::npos,"toast nói rõ đã chọn Phượng và cần thoát One All");
  press(ui,mgr,4);CK(ui.toast_.find("Rồng")!=std::string::npos,"toast nói đã chọn Rồng");

  // --- ghi file thất bại (skin là một thư mục): báo lỗi bằng toast, không sập, không đổi giá trị
  rmSkin();mkdir(skinPath().c_str(),0755);
  press(ui,mgr,4);CK(ui.toast_=="Không ghi được file skin","không ghi được file: hiện đúng thông báo lỗi, app không sập");
  CK(rowValue(ui,79)=="Chim","ghi lỗi: giá trị không đổi (vẫn 'Chim')");
  rmdir(skinPath().c_str());
  // --- thư mục chimbay bị mất hẳn: báo lỗi, không sập
  rmSkin();std::string bak=home+"/chimbay_bak";std::rename((home+"/chimbay").c_str(),bak.c_str());
  press(ui,mgr,4);CK(ui.toast_=="Không ghi được file skin","không có thư mục chimbay: báo lỗi rõ, app không sập");
  std::rename(bak.c_str(),(home+"/chimbay").c_str());

  // --- tiếng Anh
  gLang=kLangEn;
  { auto r=ui.settingsRows();int i=rowIndex(ui,79);CK(i>=0&&tr(r[i].title)=="Mascot on the device menu","tiêu đề có bản tiếng Anh");
    CK(i>=0&&tr(r[i].help).find("Dragon")!=std::string::npos&&tr(r[i].help).find("Phoenix")!=std::string::npos,"mô tả tiếng Anh có Phoenix và Dragon"); }
  gLang=kLangVi;

  // --- các cài đặt khác không bị ảnh hưởng: lưu settings.conf vẫn ra file, không đụng skin
  rmSkin();put("rong\n");ui.saveSettings();CK(slurp(skinPath())=="rong\n","saveSettings không ghi đè file skin");
  CK(exists(home+"/settings.conf"),"settings.conf vẫn được ghi");


  // ======== BIỂU CẢM TRONG APP: 3 con vật x 6 biểu cảm nạp thật qua birdTexFor, đúng bộ ảnh ========
  std::system(("mkdir -p "+home+"/assets && cp -r assets/bird "+home+"/assets/bird").c_str());
  if(ui.open()){
    const char* nm[3]={"chim","phượng","rồng"};const char* mn[6]={"happy","blink","sad","bored","think","talk"};   // thứ tự enum Mood: kHappy,kBlink,kSad,kBored,kThink,kTalk (talk=5)
    for(int sk=0;sk<3;++sk)for(int m=0;m<6;++m){
      ui.birdSkin_=sk;ui.dropBird();SDL_Texture*t=ui.birdTexFor(m);double R=0,G=0,B=0;int w=0,h=0;
      char msg[160];std::snprintf(msg,sizeof msg,"%s/%s: nạp được ảnh 161x128",nm[sk],mn[m]);
      CK(meanColor(ui,t,R,G,B,w,h)&&w==161&&h==128,msg);
      std::snprintf(msg,sizeof msg,"%s/%s: đúng bộ ảnh của %s (màu chủ đạo)",nm[sk],mn[m],nm[sk]);CK(classify(R,G,B)==sk,msg);}
    // đổi ở Cài đặt thì chim trong app đổi NGAY (không cần thoát)
    put("chim\n");ui.loadSettings();CK(ui.birdSkin_==0,"nạp lại cài đặt: skin=chim -> birdSkin_=0");ui.dropBird();
    { double R,G,B;int w,h;meanColor(ui,ui.birdTexFor(0),R,G,B,w,h);CK(classify(R,G,B)==0,"trước khi đổi: chim xanh"); }
    press(ui,mgr,4);CK(ui.birdSkin_==1,"► : birdSkin_ = phượng ngay");
    { double R,G,B;int w,h;meanColor(ui,ui.birdTexFor(0),R,G,B,w,h);CK(classify(R,G,B)==1,"► : chim trong app hiện PHƯỢNG (cầu vồng) ngay lập tức"); }
    press(ui,mgr,4);CK(ui.birdSkin_==2,"► : birdSkin_ = rồng ngay");
    { double R,G,B;int w,h;meanColor(ui,ui.birdTexFor(2),R,G,B,w,h);CK(classify(R,G,B)==2,"► : chim trong app hiện RỒNG ngay lập tức (biểu cảm buồn)"); }
    press(ui,mgr,4);CK(ui.birdSkin_==0,"► : về chim");
    { double R,G,B;int w,h;meanColor(ui,ui.birdTexFor(4),R,G,B,w,h);CK(classify(R,G,B)==0,"về chim: biểu cảm nghĩ vẫn là chim"); }
    // ghi file lỗi thì KHÔNG đổi con vật đang hiển thị
    rmSkin();mkdir(skinPath().c_str(),0755);ui.birdSkin_=1;ui.dropBird();press(ui,mgr,4);CK(ui.birdSkin_==1,"ghi file lỗi: con vật trong app giữ nguyên");rmdir(skinPath().c_str());
    // thiếu ảnh của skin: dùng ảnh chim cùng biểu cảm, không vẽ vòng tròn trống
    std::remove((home+"/assets/bird/rong_sad.png").c_str());ui.birdSkin_=2;ui.dropBird();
    { double R,G,B;int w,h;const bool okm=meanColor(ui,ui.birdTexFor(2),R,G,B,w,h);CK(okm&&classify(R,G,B)==0,"thiếu rong_sad.png: dự phòng bằng bird_sad.png (chim), không sập"); }
    // thiếu cả hai: không sập, trả null
    std::remove((home+"/assets/bird/bird_sad.png").c_str());ui.dropBird();CK(ui.birdTexFor(2)==nullptr,"thiếu cả ảnh skin lẫn ảnh chim: trả null (app vẽ vòng tròn thay thế), không sập");
    ui.close();
  }else{++fails;std::printf("FAIL: không mở được SDL dummy để thử texture\n");}

  // ======== TÊN MẶC ĐỊNH THEO CON VẬT ========
  { ui.birdName_.clear();ui.birdSkin_=0;CK(ui.birdTitle()=="Chim AThu","tên mặc định chim");ui.birdSkin_=1;CK(ui.birdTitle()=="Phượng AThu","tên mặc định phượng");ui.birdSkin_=2;CK(ui.birdTitle()=="Rồng AThu","tên mặc định rồng");
    ui.birdName_="Bé Na";CK(ui.birdTitle()=="Bé Na","tên người dùng đặt luôn thắng tên mặc định");ui.birdName_.clear();
    gLang=kLangEn;CK(tr("Phượng AThu")=="AThu Phoenix"&&tr("Rồng AThu")=="AThu Dragon","tên mặc định có bản tiếng Anh");gLang=kLangVi; }

  std::string cmd="rm -rf "+home;int rc=std::system(cmd.c_str());(void)rc;
  std::printf("skin_app_test: %d dat, %d loi\n",passes,fails);
  return fails?1:0;
}
