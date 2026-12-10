// Kiểm thử chim săn sâu v1.8.2 (src/birdflight.hpp): đường bay liên tục, trong màn hình, bắt sâu, về ổ, lịch 5-10 giây.
// Chạy: g++ -std=c++17 -Isrc tests/bird_hunt_test.cpp -o /tmp/bird_hunt && /tmp/bird_hunt
#include "birdflight.hpp"
#include <cstdio>
#include <set>
#include <string>
using namespace oneall;
static int fails=0,passes=0;
#define CK(c,msg) do{ if(c)++passes; else {++fails;std::printf("FAIL: %s\n",msg);} }while(0)

int main(){
  const double nx=562,ny=62,bw=68,bh=54;
  const double bx=400,by=500;
  // --- đường bay liên tục (tối đa 14 px mỗi 10 ms, góc không nhảy)
  HuntPose prev=huntPose(0.0,nx,ny,bx,by);
  bool contOk=true,inScreen=true,angOk=true;
  double firstCatch=-1;
  for(int i=1;i<=700;i++){
    const double t=i*0.01;
    HuntPose p=huntPose(t,nx,ny,bx,by);
    if(std::hypot(p.cx-prev.cx,p.cy-prev.cy)>14.0||std::fabs(p.scale-prev.scale)>0.02||std::fabs(p.angle-prev.angle)>1.5)contOk=false;
    if(std::fabs(p.angle)>15.0)angOk=false;
    if(p.flying){
      const double w=bw*p.scale*1.06,h=bh*p.scale*1.06;
      if(p.cx-w/2<0||p.cx+w/2>1024||p.cy-h/2<0||p.cy+h/2>720)inScreen=false;
    }
    if(p.caught&&firstCatch<0)firstCatch=t;
    prev=p;
  }
  CK(contOk,"đường bay săn liên tục (không nhảy vị trí/cỡ/góc)");
  CK(inScreen,"chim luôn nằm trong màn hình khi bay");
  CK(angOk,"góc nghiêng không quá 15 độ");
  CK(std::fabs(firstCatch-bf::kHuntCatch)<0.011,"bắt sâu đúng lúc kHuntCatch");
  // --- bắt sâu: đúng tại con sâu
  HuntPose c=huntPose(bf::kHuntCatch+0.05,nx,ny,bx,by);
  CK(std::hypot(c.cx-bx,c.cy-by)<6.0,"lúc bắt sâu chim ở đúng vị trí con sâu");
  CK(c.caught&&c.flying,"sau khi bắt chim vẫn bay (ngoạm sâu)");
  // --- về ổ và đậu lại
  HuntPose rest=huntPose(bf::kHuntEnd+1.0,nx,ny,bx,by);
  CK(!rest.flying&&std::fabs(rest.cx-nx)<1e-9&&std::fabs(rest.cy-ny)<1e-9,"sau khi săn xong chim đậu lại đúng ổ");
  CK(rest.scale>1.14&&rest.scale<1.16,"đậu ở cỡ nghỉ như lúc bình thường");
  // --- bay khỏi ổ rồi mới về: giữa chừng không ở ổ
  CK(std::hypot(huntPose(1.5,nx,ny,bx,by).cx-nx,huntPose(1.5,nx,ny,bx,by).cy-ny)>40.0,"giữa lượt săn chim đã rời ổ");
  // --- mục tiêu sâu luôn trong vùng menu
  bool tgtOk=true;
  for(uint32_t s=1;s<=2000;s++){double tx,ty;huntTarget(s,tx,ty);if(tx<120||tx>900||ty<230||ty>640)tgtOk=false;}
  CK(tgtOk,"con sâu luôn nằm trong vùng menu");
  // --- lịch: mỗi lần săn cách nhau 5-10 giây
  bool delayOk=true;std::set<long> distinct;
  for(uint32_t s=1;s<=2000;s++){double d=huntDelaySec(s);if(d<5.0||d>10.0)delayOk=false;distinct.insert((long)(d*100));}
  CK(delayOk,"khoảng cách giữa hai lần săn trong 5-10 giây");
  CK(distinct.size()>100,"khoảng cách thay đổi ngẫu nhiên (không cố định)");
  // --- câu nói: không rỗng, không quá dài, ngẫu nhiên
  std::set<std::string> lines;bool lenOk=true;
  for(uint32_t s=1;s<=200;s++){std::string l=huntLine(s);lines.insert(l);if(l.empty()||l.size()>60)lenOk=false;}
  CK(lenOk,"câu nói không rỗng và đủ ngắn để vừa bong bóng");
  CK(lines.size()>=5,"câu nói có nhiều lựa chọn");
  CK(std::string(huntCatchLine()).find("lỗi")!=std::string::npos,"câu khi bắt sâu nhắc tới lỗi");
  std::printf("%d passed, %d failed\n",passes,fails);
  return fails?1:0;
}
