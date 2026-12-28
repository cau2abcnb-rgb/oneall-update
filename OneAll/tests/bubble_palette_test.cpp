// Kiểm thử bảng màu khung bong bóng (v1.8.4): src/birdflight.hpp
// Chạy: g++ -std=c++17 -Isrc tests/bubble_palette_test.cpp -o /tmp/bp && /tmp/bp
#include "birdflight.hpp"
#include <cstdio>
#include <set>
#include <string>
using namespace oneall;
static int fails=0,passes=0;
#define CK(c,msg) do{ if(c)++passes; else {++fails;std::printf("FAIL: %s\n",msg);} }while(0)
int main(){
  CK(kBubblePalCount>=8, "có ít nhất 8 mục (theo giao diện + 7 màu)");
  CK(std::string(kBubblePals[0].name)=="Theo giao diện", "mục 0 là theo giao diện");
  std::set<std::string> names; bool nameOk=true, distinct=true;
  for(int i=0;i<kBubblePalCount;i++){
    std::string n=kBubblePals[i].name; if(n.empty())nameOk=false; names.insert(n);
    if(i>0){ // màu viền và nền phải khác nhau và đủ sáng/tối để đọc chữ
      const BubblePal& p=kBubblePals[i];
      if(p.br==p.fr&&p.bg==p.fg&&p.bb==p.fb)distinct=false;
      int lumFill=(p.fr*299+p.fg*587+p.fb*114)/1000;
      if(lumFill>110)distinct=false;   // nền tối để chữ trắng đọc được
    }
  }
  CK(nameOk, "mọi mục có tên");
  CK((int)names.size()==kBubblePalCount, "tên các mục không trùng nhau");
  CK(distinct, "viền khác nền, nền đủ tối để đọc chữ");
  // vòng chọn: tiến/lùi có quay vòng, không ra ngoài bảng
  bool cyc=true;
  for(int i=0;i<kBubblePalCount;i++){
    if(bubbleCycle(i,1)!=(i+1)%kBubblePalCount) cyc=false;
    if(bubbleCycle(i,-1)!=(i+kBubblePalCount-1)%kBubblePalCount) cyc=false;
    if(bubbleCycle(i,1)<0||bubbleCycle(i,1)>=kBubblePalCount) cyc=false;
  }
  CK(cyc, "chọn màu tiến/lùi quay vòng trong bảng");
  CK(bubbleCycle(kBubblePalCount-1,1)==0, "cuối bảng quay lại đầu");
  std::printf("%d passed, %d failed\n",passes,fails);
  return fails?1:0;
}
