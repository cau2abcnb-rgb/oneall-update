// Kiểm thử chim báo lỗi v1.8.1 (src/birdflight.hpp): đường bay liên tục + trong màn hình, chữ chạy UTF-8, mô tả lỗi app.
// Chạy: g++ -std=c++17 -Isrc tests/bird_alert_test.cpp -o /tmp/bird_alert && /tmp/bird_alert
#include "birdflight.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
using namespace oneall;
static int fails=0,passes=0;
#define CK(c,msg) do{ if(c)++passes; else {++fails;std::printf("FAIL: %s\n",msg);} }while(0)
static bool contains(const std::string&s,const char*k){return s.find(k)!=std::string::npos;}
static bool boundary(const std::string&s,size_t i){return i>=s.size()||(((unsigned char)s[i])&0xC0)!=0x80;}
int main(){
  const double nx=562,ny=62,bw=68,bh=54;
  // --- đường bay
  BirdPose prev=birdPose(0.0,nx,ny);bool maxOk=true,contOk=true,inScreen=true;double worstStep=0;
  CK(!prev.flying&&prev.scale==1.0,"t=0: chim còn ở ổ, cỡ gốc");
  for(int i=1;i<=1000;i++){
    const double t=i*0.01;BirdPose p=birdPose(t,nx,ny);
    const double step=std::hypot(p.cx-prev.cx,p.cy-prev.cy);worstStep=std::max(worstStep,step);
    if(step>8.0||std::fabs(p.scale-prev.scale)>0.02||std::fabs(p.angle-prev.angle)>1.5)contOk=false;
    const double w=bw*p.scale*1.06,h=bh*p.scale*1.06;   // 1.06: biên độ vỗ cánh
    if(p.cx-w/2<0||p.cx+w/2>1024||p.cy-h/2<0||p.cy+h/2>140)inScreen=false;
    if(std::fabs(p.angle)>15.0)maxOk=false;
    prev=p;
  }
  CK(contOk,"đường bay liên tục (không nhảy vị trí/cỡ/góc)");
  CK(inScreen,"chim luôn nằm trong màn hình và trong dải header+tab (y<140)");
  CK(maxOk,"góc nghiêng không quá 15 độ");
  BirdPose rest=birdPose(30.0,nx,ny);
  CK(!rest.flying&&std::fabs(rest.scale-1.15)<1e-9&&std::fabs(rest.cx-nx)<1e-9&&std::fabs(rest.cy-ny)<=6.0,"sau khi bay xong chim đậu lại cạnh ổ");
  BirdPose mid=birdPose(2.6,nx,ny);
  CK(mid.flying&&mid.scale>1.2,"giữa pha bay: đang bay và to hơn lúc ở ổ");
  double minX=1e9,maxX=-1e9;for(int i=0;i<500;i++){BirdPose p=birdPose(0.6+i*0.008,nx,ny);minX=std::min(minX,p.cx);maxX=std::max(maxX,p.cx);}
  CK(minX<nx-150&&maxX>nx+150,"chim bay qua cả hai bên của ổ (số 8)");
  // --- chữ chạy
  const std::string vi="Lỗi bộ nhớ (SIGSEGV) – app tắt đột ngột";
  CK(revealBytes(vi,0.0)==0,"t=0: chưa nói gì");
  bool allB=true;size_t last=0,mono=true;
  for(int i=0;i<400;i++){size_t n=revealBytes(vi,i*0.01);if(!boundary(vi,n))allB=false;if(n<last)mono=false;last=n;}
  CK(allB,"chữ chạy không bao giờ cắt giữa ký tự UTF-8");CK(mono,"chữ chạy chỉ tăng");
  CK(revealBytes(vi,60.0)==vi.size(),"đủ thời gian thì hiện hết");
  CK(revealBytes("abc",0.05,34.0)==1,"34 ký tự/giây: 0,05s = 1 ký tự");
  CK(clipChars("abcdef",3)=="abc...","clipChars cắt thêm ...");CK(clipChars("ab",5)=="ab","clipChars chuỗi ngắn giữ nguyên");
  CK(clipChars("ĐàLạt",2)=="Đà...","clipChars đếm ký tự, không đếm byte");
  // --- mô tả lỗi app
  ExitInfo e;
  e=describeExit("Game A",0,11,3);CK(e.alarming&&contains(e.text,"SIGSEGV")&&contains(e.text,"\"Game A\"")&&contains(e.text,"3 giây"),"tín hiệu 11 -> SIGSEGV có tên app và thời gian");
  e=describeExit("G",139,0,50);CK(e.alarming&&contains(e.text,"SIGSEGV"),"mã 139 = 128+11 được hiểu là SIGSEGV");
  e=describeExit("G",0,9,50);CK(e.alarming&&contains(e.text,"RAM"),"SIGKILL nhắc hết RAM");
  e=describeExit("G",137,0,50);CK(e.alarming&&contains(e.text,"SIGKILL"),"mã 137 = 128+9");
  e=describeExit("G",0,6,1);CK(e.alarming&&contains(e.text,"SIGABRT"),"SIGABRT");
  e=describeExit("G",0,15,9);CK(!e.alarming&&e.text.empty(),"SIGTERM: người dùng tắt, không báo");
  e=describeExit("G",143,0,9);CK(!e.alarming&&e.text.empty(),"mã 143 (SIGTERM qua sh): không báo");
  e=describeExit("G",130,0,9);CK(!e.alarming&&e.text.empty(),"mã 130 (SIGINT qua sh): không báo");
  e=describeExit("G",127,0,1);CK(e.alarming&&contains(e.text,"127"),"mã 127: thiếu lệnh/file");
  e=describeExit("G",126,0,1);CK(e.alarming&&contains(e.text,"126")&&contains(e.text,"quyền"),"mã 126: thiếu quyền");
  e=describeExit("G",1,0,2);CK(e.alarming&&contains(e.text,"khi mở"),"mã 1 sau 2 giây: lỗi lúc khởi động");
  e=describeExit("G",1,0,600);CK(!e.alarming&&contains(e.text,"mã lỗi 1"),"mã 1 sau 10 phút: chỉ báo chữ, chim không bay");
  e=describeExit("G",0,0,600);CK(!e.alarming&&e.text.empty(),"thoát bình thường: im lặng");
  e=describeExit("G",0,31,2);CK(e.alarming&&contains(e.text,"tín hiệu 31"),"tín hiệu lạ vẫn báo số");
  std::printf("bird_alert_test: %d đạt, %d lỗi (bước bay lớn nhất %.2f px/0,01s)\n",passes,fails,worstStep);
  return fails?1:0;
}
