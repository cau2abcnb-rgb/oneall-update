// Kiem thu bo phan tich bo cuc widget Dashboard (src/ui_extra.cpp). Chay tay: g++ -std=c++17 tests/dash_layout_test.cpp -o /tmp/dl && /tmp/dl
#include <string>
#include <vector>
#include <sstream>
#include <algorithm>
#include <cstdio>
struct SDL_Rect { int x, y, w, h; };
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

int main(){
  int fails=0;
  auto T=[&](const char*name,bool ok){printf("%s %s\n",ok?"PASS":"FAIL",name); if(!ok)fails++;};
  auto v=parseDashLayout("music 48 610 916 64\n");
  T("hop le: music", v.size()==1 && v[0].kind=="music" && v[0].box.x==48 && v[0].box.w==916);
  v=parseDashLayout("# chu thich\napp RetroHub 10 20 300 80\n");
  T("hop le: app co tham so ten thu muc", v.size()==1 && v[0].kind=="app" && v[0].arg=="RetroHub" && v[0].box.y==20);
  v=parseDashLayout("music 2000 -50 916 64\n");
  T("tọa độ ra ngoài man hinh: bi keo vao trong", v.size()==1 && v[0].box.x==1024-916 && v[0].box.y==0);
  v=parseDashLayout("laqua 1 2 3 4\nmusic 0 0 50 50\n");
  T("loai la va cỡ qua nho bi bo", v.empty());
  v=parseDashLayout("app thieu_tham_so 10 20\n");
  T("dong thieu so bi bo", v.empty());
  std::string many; for(int i=0;i<12;i++) many+="app a"+std::to_string(i)+" 0 0 200 80\n";
  v=parseDashLayout(many);
  T("toi da 8 widget", v.size()==8);
  v=parseDashLayout("");
  T("file rong -> khong co widget (mac dinh duoc xu ly o ham goi)", v.empty());
  v=parseDashLayout("music 48 100 916 260 big\n");
  T("music big: co co big = true", v.size()==1 && v[0].big);
  v=parseDashLayout("music 48 610 916 64\n");
  T("music thuong: big = false", v.size()==1 && !v[0].big);
  v=parseDashLayout("# che do o tu dong\nauto\n");
  T("auto: hop le, khong can toa do", v.size()==1 && v[0].kind=="auto");
  v=parseDashLayout("auto 1 2 3\nmusic 48 610 916 64\n");
  T("auto: tham so thua bi bo qua, van doc cac dong sau", v.size()==2 && v[0].kind=="auto" && v[1].kind=="music");
  printf("--- %s\n", fails?"CO LOI":"tat ca dat");
  return fails;
}
