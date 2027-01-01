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
  for(uint32_t s=1;s<=2000;s++){double d=huntDelaySec(s);if(d<30.0||d>33.0)delayOk=false;distinct.insert((long)(d*100));}
  CK(delayOk,"khoảng cách giữa hai lần bay ra khoảng 30 giây");
  CK(distinct.size()>100,"khoảng cách thay đổi ngẫu nhiên (không cố định)");
  // --- câu nói: không rỗng, không quá dài, ngẫu nhiên
  std::set<std::string> lines;bool lenOk=true;
  for(uint32_t s=1;s<=200;s++){std::string l=huntLine(s);lines.insert(l);if(l.empty()||l.size()>60)lenOk=false;}
  CK(lenOk,"câu nói không rỗng và đủ ngắn để vừa bong bóng");
  CK(lines.size()>=5,"câu nói có nhiều lựa chọn");
  CK(std::string(huntCatchLine()).find("lỗi")!=std::string::npos,"câu khi bắt sâu nhắc tới lỗi");
  // --- bay đến chỗ đậu và đậu (OTA)
  double px,py;perchTarget(px,py);
  CK(px>=513&&px<=660&&py>0&&py<112, "chỗ đậu nằm trên tab Cài đặt");
  HuntPose fa=flyBetween(0,nx,ny,px,py,1200);
  HuntPose fb=flyBetween(600,nx,ny,px,py,1200);
  HuntPose fc=flyBetween(1300,nx,ny,px,py,1200);
  CK(fa.flying && std::hypot(fa.cx-nx,fa.cy-ny)<1e-6, "bắt đầu bay đúng từ ổ");
  CK(fb.flying && std::hypot(fb.cx-nx,fb.cy-ny)>10 && std::hypot(fb.cx-px,fb.cy-py)>10, "giữa đường đang bay");
  CK(!fc.flying && std::hypot(fc.cx-px,fc.cy-py)<1e-6, "đến nơi thì đậu đúng chỗ đậu");
  bool flyCont=true; HuntPose fp=flyBetween(0,nx,ny,px,py,1200);
  for(int i=1;i<=120;i++){HuntPose q=flyBetween(i*10.0,nx,ny,px,py,1200); if(std::hypot(q.cx-fp.cx,q.cy-fp.cy)>14.0)flyCont=false; fp=q;}
  CK(flyCont, "đường bay đến chỗ đậu liên tục");
  // --- câu nói mới có lời nhớ chủ nhân
  bool haveMiss=false; for(uint32_t s=1;s<=300;s++){ if(std::string(huntLine(s)).find("chủ nhân")!=std::string::npos) haveMiss=true; }
  CK(haveMiss, "có câu nói nhớ chủ nhân");
  // --- hành động đáng yêu: liên tục, về đúng vị trí cuối, lời nói có sẵn, lịch 25-45 giây
  bool trickOk=true, trickEnd=true, trickLines=true, trickDelay=true;
  for(int k=0;k<3;k++){
    TrickPose prevT=trickPose(0,k);
    for(int i=1;i<=(int)(trickDurMs(k)/10)+5;i++){
      TrickPose q=trickPose(i*10.0,k);
      if(std::fabs(q.dx-prevT.dx)>2.0||std::fabs(q.dy-prevT.dy)>2.0||std::fabs(q.angle-prevT.angle)>1.5) trickOk=false;
      prevT=q;
    }
    TrickPose endT=trickPose(trickDurMs(k)+50,k);
    if(std::fabs(endT.dx)>1e-9||std::fabs(endT.dy)>1e-9||std::fabs(endT.angle)>1e-9) trickEnd=false;
    if(std::string(trickLine(k)).empty()||std::string(trickLine(k)).size()>60) trickLines=false;
  }
  for(uint32_t s=1;s<=2000;s++){double d=trickDelaySec(s); if(d<25.0||d>45.0) trickDelay=false;}
  CK(trickOk, "hành động đáng yêu chuyển động liên tục");
  CK(trickEnd, "hành động kết thúc đúng vị trí ổ (không lệch)");
  CK(trickLines, "mỗi hành động có câu nói ngắn");
  CK(trickDelay, "lịch hành động trong 25-45 giây");
  // --- v2.5.0: 5 kiểu bay lượn: liên tục, trong màn hình 1024x768, đủ khác nhau, góc nghiêng nhỏ; điểm đậu theo loại cập nhật
  {
    bool fOk=true,fIn=true,fAng=true;std::set<int> sig;
    for(int kind=0;kind<kFlightKinds;kind++){
      double px,py;flightPath(kind,0.0,px,py);double minx=1e9,maxx=-1e9,miny=1e9,maxy=-1e9;
      for(int i=1;i<=1000;i++){
        const double t=i*0.01;double x,y;flightPath(kind,t,x,y);
        if(std::hypot(x-px,y-py)>40.0)fOk=false;                       // tối đa 40 px mỗi 10 ms
        if(x<40||x>984||y<120||y>700)fIn=false;
        if(std::fabs(flightAngle(kind,t))>12.0+1e-9)fAng=false;
        minx=std::min(minx,x);maxx=std::max(maxx,x);miny=std::min(miny,y);maxy=std::max(maxy,y);px=x;py=y;
      }
      sig.insert((int)((maxx-minx)/10)*1000+(int)((maxy-miny)/10));
    }
    CK(fOk,"5 kiểu bay: đường bay liên tục");
    CK(fIn,"5 kiểu bay: luôn trong màn hình");
    CK(fAng,"5 kiểu bay: góc nghiêng <= 12 độ");
    CK((int)sig.size()==kFlightKinds,"5 kiểu bay khác nhau");
    double ax,ay,bx2,by2;perchTarget(ax,ay,false);perchTarget(bx2,by2,true);
    CK(ax>bx2&&ay==by2,"đậu tab Cài đặt (One All mới) khác tab Ứng dụng (app mới)");
  }
  std::printf("%d passed, %d failed\n",passes,fails);
  return fails?1:0;
}
