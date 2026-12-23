// Kiem thu bo doc widget.txt (key=value) cua widget app (src/ui_extra.cpp). Chay tay: g++ -std=c++17 tests/widget_kv_test.cpp -o /tmp/wk && /tmp/wk
#include <string>
#include <sstream>
#include <istream>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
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


int main(){
  int fails=0;
  auto T=[&](const char*name,bool ok){printf("%s %s\n",ok?"PASS":"FAIL",name); if(!ok)fails++;};
  std::istringstream a("title=TikTok\nsub=Dang xem: video #3 / 12\nvalue=Dành cho bạn\nprogress=3/12\nts=1\n");
  WidgetData w=parseWidgetKv(a);
  T("doc title/sub/value", w.title=="TikTok" && w.sub.find("video #3")!=std::string::npos && w.value=="Dành cho bạn");
  T("progress=3/12 -> frac 0.25", w.hasProgress && w.frac>0.24 && w.frac<0.26);
  std::istringstream b("title=X\r\nprogress=50/0\n");
  WidgetData w2=parseWidgetKv(b);
  T("progress tong=0 bi bo qua", !w2.hasProgress && w2.title=="X");
  std::istringstream c("progress=300/100\n");
  T("progress vuot 100% bi kep ve 1", parseWidgetKv(c).frac==1.0);
  std::istringstream d("khong co dau bang\ntitle=ok\n");
  T("dong sai khong co = bi bo", parseWidgetKv(d).title=="ok");
  std::istringstream e("");
  T("file rong -> rong", parseWidgetKv(e).title.empty());
  printf("--- %s\n", fails?"CO LOI":"tat ca dat");
  return fails;
}
