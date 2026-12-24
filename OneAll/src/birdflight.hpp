// Chim AThu báo lỗi (v1.8.1): phần LOGIC thuần (không phụ thuộc SDL) để kiểm thử được bằng g++.
//   birdPose()       đường bay của chim quanh ổ theo thời gian (cất cánh -> bay số 8 -> về đậu cạnh ổ)
//   revealBytes()    chữ chạy "chim đang nói": số byte đầu chuỗi (cắt đúng ranh giới UTF-8) đã hiện sau t giây
//   describeExit()   đổi mã thoát / tín hiệu của app thành câu tiếng Việt dễ hiểu và quyết định có báo bằng chim không
#pragma once
#include <cmath>
#include <string>
#include <algorithm>
#include <cstdint>
namespace oneall {

struct BirdPose{double cx{0}, cy{0}, scale{1}, angle{0}; bool flying{false};};

namespace bf {
constexpr double kPi=3.14159265358979323846;
constexpr double kTake=0.6;    // giây: cất cánh khỏi ổ
constexpr double kFly=4.6;     // giây: hết bay số 8
constexpr double kBack=5.2;    // giây: về đậu cạnh ổ
constexpr double kRx=170.0;    // nửa chiều rộng đường bay (px)
constexpr double kRy=20.0;     // nửa chiều cao đường bay (px)
inline double ease(double u){u=std::clamp(u,0.0,1.0);return u*u*(3.0-2.0*u);}
}

// t = số giây kể từ lúc bắt đầu báo; (nx,ny) = tâm cái ổ. Quỹ đạo liên tục (không nhảy vị trí/góc/cỡ giữa các pha).
inline BirdPose birdPose(double t,double nx,double ny){
  using namespace bf;
  BirdPose p;p.cx=nx;p.cy=ny;p.scale=1.0;p.angle=0.0;
  if(t<=0)return p;
  const double big=1.25,rest=1.15;
  if(t<kTake){const double u=ease(t/kTake);p.cx=nx;p.cy=ny-4.0*u;p.scale=1.0+(big-1.0)*u;p.angle=0;p.flying=true;return p;}
  if(t<kFly){
    const double th=kPi*(t-kTake);                       // một vòng số 8 mỗi 2 giây
    const double ramp=std::min(1.0,(t-kTake)/0.3);
    const double settle=std::min(1.0,(kFly-t)/0.3);     // cuối pha bay: góc nghiêng về 0 để nối với pha về ổ
    p.cx=nx+kRx*std::sin(th);p.cy=ny-4.0+kRy*std::sin(2.0*th);
    p.scale=big;p.angle=14.0*std::cos(th)*ramp*settle;p.flying=true;return p;
  }
  if(t<kBack){const double u=ease((t-kFly)/(kBack-kFly));p.cx=nx;p.cy=ny-4.0+4.0*u;p.scale=big+(rest-big)*u;p.angle=0;p.flying=true;return p;}
  p.cx=nx;p.cy=ny+3.0*(std::sin(t*4.0)-std::sin(kBack*4.0));p.scale=rest;p.angle=0;p.flying=false;return p;   // trừ pha đầu để nối liền với pha về ổ
}

// Số byte của đầu chuỗi s ứng với floor(secs*cps) ký tự UTF-8 (không bao giờ cắt giữa một ký tự).
inline size_t revealBytes(const std::string&s,double secs,double cps=34.0){
  if(secs<=0)return 0;
  size_t want=(size_t)std::floor(secs*cps),seen=0,i=0;
  while(i<s.size()){
    if(seen>=want)break;
    unsigned char c=(unsigned char)s[i];size_t n=c<0x80?1:(c>>5)==6?2:(c>>4)==14?3:(c>>3)==30?4:1;
    i=std::min(s.size(),i+n);++seen;
  }
  return i;
}

// Cắt chuỗi tối đa maxChars ký tự UTF-8, thêm "..." nếu bị cắt.
inline std::string clipChars(const std::string&s,size_t maxChars){
  size_t seen=0,i=0;
  while(i<s.size()&&seen<maxChars){unsigned char c=(unsigned char)s[i];size_t n=c<0x80?1:(c>>5)==6?2:(c>>4)==14?3:(c>>3)==30?4:1;i=std::min(s.size(),i+n);++seen;}
  if(i>=s.size())return s;
  return s.substr(0,i)+"...";
}

// ---------------------------------------------------------------- săn sâu khi rảnh (v1.8.2)
// Chim rời ổ, lượn vòng qua vùng menu, lao xuống bắt một con sâu (= một lỗi nhỏ), rồi về ổ.
namespace bf {
constexpr double kHuntRoamStart=0.6;   // giây: hết cất cánh, bắt đầu lượn
constexpr double kHuntSwoop=3.0;       // giây: bắt đầu lao xuống sâu
constexpr double kHuntCatch=4.2;       // giây: bắt được sâu
constexpr double kHuntBack=4.8;        // giây: hết giữ sâu, bắt đầu về ổ
constexpr double kHuntEnd=6.0;         // giây: về đậu xong
constexpr double kHuntRoamPeriod=2.5;  // giây: một vòng lượn
}
struct HuntPose{double cx{0}, cy{0}, scale{1}, angle{0}; bool flying{false}, caught{false};};

// 64-bit -> 32-bit trộn bit (splitmix kiểu đơn giản), để chọn ngẫu nhiên có thể kiểm thử.
inline uint32_t huntMix(uint32_t x){x+=0x9E3779B9u;x=(x^(x>>16))*0x85EBCA6Bu;x=(x^(x>>13))*0xC2B2AE35u;return x^(x>>16);}
inline double huntUnit(uint32_t seed){return (huntMix(seed)>>8)/16777216.0;}   // [0,1)
// Khoảng cách giữa hai lượt bay ra kiểm tra: khoảng 30 giây (30-33 giây, ngẫu nhiên nhẹ).
inline double huntDelaySec(uint32_t seed){return 30.0+3.0*huntUnit(seed);}
// Vị trí con sâu: trong vùng menu, tránh mép và header.
inline void huntTarget(uint32_t seed,double&bx,double&by){bx=120.0+780.0*huntUnit(seed*7u+1u);by=230.0+410.0*huntUnit(seed*13u+5u);}

inline HuntPose huntPose(double t,double nx,double ny,double bx,double by){
  using namespace bf;
  auto ease=[](double u){u=std::clamp(u,0.0,1.0);return u*u*(3.0-2.0*u);};
  auto roam=[&](double tau,double&x,double&y){
    const double w=2.0*kPi/kHuntRoamPeriod;
    x=512.0+300.0*std::sin(w*tau);
    y=380.0+110.0*std::sin(2.0*w*tau+0.5);
  };
  HuntPose p;p.cx=nx;p.cy=ny;p.scale=1.15;
  if(t<=0)return p;
  double rx0,ry0;roam(0.0,rx0,ry0);
  if(t<kHuntRoamStart){                       // cất cánh: từ ổ đến điểm bắt đầu lượn
    const double u=ease(t/kHuntRoamStart);
    p.cx=nx+(rx0-nx)*u;p.cy=ny+(ry0-ny)*u;p.scale=1.15-0.05*u;p.angle=0;p.flying=true;return p;
  }
  if(t<kHuntSwoop){                           // lượn vòng số 8 quanh vùng menu
    const double tau=t-kHuntRoamStart;
    roam(tau,p.cx,p.cy);
    const double ramp=std::min(1.0,tau/0.4),settle=std::min(1.0,(kHuntSwoop-t)/0.4);   // nghiêng vào/ra êm, nối với cất cánh và lao xuống
    p.scale=1.1;p.angle=10.0*std::cos(2.0*kPi*tau/kHuntRoamPeriod)*ramp*settle;p.flying=true;return p;
  }
  double sx,sy;roam(kHuntSwoop-kHuntRoamStart,sx,sy);   // điểm rời vòng lượn
  if(t<kHuntCatch){                           // lao xuống con sâu
    const double u=ease((t-kHuntSwoop)/(kHuntCatch-kHuntSwoop));
    p.cx=sx+(bx-sx)*u;p.cy=sy+(by-sy)*u;p.scale=1.1-0.05*u;p.angle=-8.0*u;p.flying=true;return p;
  }
  if(t<kHuntBack){                            // ngoạm con sâu, lơ lửng tại chỗ
    p.cx=bx;p.cy=by+2.0*std::sin((t-kHuntCatch)*8.0);p.scale=1.05;p.angle=-8.0;p.flying=true;p.caught=true;return p;
  }
  if(t<kHuntEnd){                             // về ổ
    const double u=ease((t-kHuntBack)/(kHuntEnd-kHuntBack));
    p.cx=bx+(nx-bx)*u;p.cy=by+(ny-by)*u;p.scale=1.05+0.1*u;p.angle=-8.0*(1.0-u);p.flying=true;p.caught=true;return p;
  }
  p.cx=nx;p.cy=ny;p.scale=1.15;p.flying=false;p.caught=true;return p;
}

// Câu nói "nhân sinh" khi bay; câu cuối khi bắt được sâu.
inline const char* huntLine(uint32_t seed){
  static const char* const kLines[]={
    "Nhân sinh là gì nhỉ?",
    "Nhớ chủ nhân quá...",
    "Chủ nhân đi đâu rồi nhỉ?",
    "Ở một mình chán ghê, tự nói cho vui.",
    "Chủ nhân ơi, khi nào về chơi với mình?",
    "Chán quá, ai chơi với mình không?",
    "Bay một vòng cho khỏe người.",
    "Hôm nay menu yên ghê...",
    "Mình có nên nghỉ hưu không ta?",
    "Sống, bay, bắt sâu, rồi về tổ.",
    "Ai để sâu ở menu thế này?",
    "Đời chim mà, tìm sâu là vui."};
  return kLines[huntMix(seed*3u+11u)%12u];
}
inline const char* huntCatchLine(){return "Bắt được con sâu! À, đây là một lỗi nhỏ.";}

// Tên chim do người dùng đặt: bỏ khoảng trắng và ký tự điều khiển 2 đầu, tối đa 20 ký tự UTF-8. Rỗng = dùng tên gốc.
inline std::string cleanBirdName(const std::string& in){
  std::string s;
  for(unsigned char c:in)s.push_back(c<32||c==127?' ':(char)c);
  const size_t a=s.find_first_not_of(' ');
  if(a==std::string::npos)return std::string();
  s=s.substr(a,s.find_last_not_of(' ')-a+1);
  size_t seen=0,i=0;
  while(i<s.size()&&seen<20){unsigned char c=(unsigned char)s[i];size_t n=c<0x80?1:(c>>5)==6?2:(c>>4)==14?3:(c>>3)==30?4:1;i=std::min(s.size(),i+n);++seen;}
  s=s.substr(0,i);
  while(!s.empty()&&s.back()==' ')s.pop_back();
  return s;
}

// Bay thẳng từ (ax,ay) đến (bx,by) trong dur mili-giây, ease vào/ra; sau đó đậu (flying=false). Nghiêng theo hướng bay.
inline HuntPose flyBetween(double tMs,double ax,double ay,double bx,double by,double durMs){
  HuntPose p;
  const double u=std::clamp(tMs/durMs,0.0,1.0);
  const double e=u*u*(3.0-2.0*u);
  p.cx=ax+(bx-ax)*e; p.cy=ay+(by-ay)*e; p.scale=1.1;
  p.angle=8.0*std::sin(u*3.14159265358979323846)*(bx<ax?-1.0:1.0);
  p.flying=tMs<durMs;
  return p;
}
// Chỗ đậu khi có bản cập nhật: tab "Cài đặt" (One All có bản mới / đang cập nhật) hoặc tab "Ứng dụng" (app có bản mới).
// Tab thứ k nằm ở x = 48 + k*155, rộng 147, y = 112.
inline void perchTarget(double& tx,double& ty,bool apps=false){tx=48.0+(apps?1:3)*155+147/2.0; ty=86.0;}

// v2.5.0: các kiểu bay lượn quanh app (10 giây mỗi lượt). kind: 0 vòng elip, 1 số 8 lớn, 2 quỹ đạo tròn, 3 lượn sóng ngang, 4 lao xuống - vút lên.
constexpr int kFlightKinds=5;
inline void flightPath(int kind,double t,double& x,double& y){
  const double pi=3.14159265358979323846;
  switch(((kind%kFlightKinds)+kFlightKinds)%kFlightKinds){
    case 0:{const double a=2.0*pi*t/5.0;x=512.0+400.0*std::sin(a);y=390.0-270.0*std::cos(a);break;}
    case 1:{const double a=2.0*pi*t/5.0;x=512.0+420.0*std::sin(a);y=370.0+170.0*std::sin(2.0*a);break;}
    case 2:{const double a=2.0*pi*t/6.0;x=512.0+360.0*std::cos(a);y=380.0+230.0*std::sin(a);break;}
    case 3:{const double u=std::fmod(t/5.0,2.0);const double tri=u<1.0?u:2.0-u;x=100.0+824.0*tri;y=370.0+150.0*std::sin(2.0*pi*t/2.5);break;}
    default:{const double u=std::fmod(t/5.0,2.0);const double tri=u<1.0?u:2.0-u;x=100.0+824.0*tri;y=240.0+220.0*std::fabs(std::sin(pi*t/2.5));break;}
  }
}
// Nghiêng người theo hướng bay (độ): ngả theo vận tốc ngang.
inline double flightAngle(int kind,double t){
  double x0,y0,x1,y1;flightPath(kind,t-0.03,x0,y0);flightPath(kind,t+0.03,x1,y1);
  return std::clamp((x1-x0)/0.06/500.0,-1.0,1.0)*12.0;
}

// v1.8.4: hành động đáng yêu khi chim đậu ở ổ và rảnh tay. kind: 0 nghiêng đầu, 1 nhảy chào, 2 ngáp.
struct TrickPose{double dx{0}, dy{0}, angle{0};};
inline double trickDurMs(int kind){return kind==0?1600.0:(kind==1?1400.0:2000.0);}
inline TrickPose trickPose(double tMs,int kind){
  TrickPose p;
  const double dur=trickDurMs(kind);
  const double u=std::clamp(tMs/dur,0.0,1.0);
  if(kind==0){                      // nghiêng đầu tò mò
    p.angle=14.0*std::sin(u*3.14159265358979323846);
  }else if(kind==1){                // nhảy chào 3 cái, cái sau nhẹ hơn
    p.dy=-12.0*std::fabs(std::sin(3.0*u*3.14159265358979323846))*(1.0-0.5*u);
  }else{                            // ngáp, ngửa đầu nhẹ
    p.angle=-6.0*std::sin(u*3.14159265358979323846);
  }
  return p;
}
inline const char* trickLine(int kind){
  static const char* const kTalk[]={
    "Hử? Có gì lạ không nhỉ?",
    "Chào bạn! Hôm nay bạn khỏe không?",
    "Ngáp... buồn ngủ quá đi.",
  };
  return kTalk[kind%3];
}
// Sau 25-45 giây rảnh tay mới làm một hành động.
inline double trickDelaySec(uint32_t seed){return 25.0+20.0*huntUnit(seed);}

// v1.8.4: bảng màu khung bong bóng của chim (và tin nhắn chim trong chat). Mục 0 = theo giao diện.
struct BubblePal{const char* name; unsigned char br,bg,bb, fr,fg,fb;};   // viền (br,bg,bb), nền (fr,fg,fb)
inline const BubblePal kBubblePals[]={
  {"Theo giao diện",0,0,0,0,0,0},
  {"Hồng",         255,120,170, 58,22,40},
  {"Vàng",         255,205, 70, 52,42,12},
  {"Xanh lá",      110,220,140, 16,44,26},
  {"Xanh dương",   100,170,255, 14,30,62},
  {"Tím",          185,130,255, 42,22,62},
  {"Đỏ",           255, 95, 95, 60,16,16},
  {"Trắng",        235,235,240, 34,34,40},
};
inline const int kBubblePalCount=(int)(sizeof(kBubblePals)/sizeof(kBubblePals[0]));
inline int bubbleCycle(int i,int d){return ((i+d)%kBubblePalCount+kBubblePalCount)%kBubblePalCount;}

struct ExitInfo{bool alarming{false}; std::string text;};

// code/sig: mã thoát và tín hiệu của app; secs: app chạy bao lâu. Quy ước giống scripts/guard.sh:
// sh trả 128+N khi app con chết vì tín hiệu N. SIGTERM(15)/SIGINT(2) là chủ động tắt: không báo.
inline ExitInfo describeExit(const std::string&name,int code,int sig,long secs){
  ExitInfo r;
  if(sig==0&&code>128&&code<160){sig=code-128;code=0;}
  if(sig==15||sig==2)return r;
  const std::string q="\""+name+"\"";
  const std::string after=" sau "+std::to_string(secs<0?0:secs)+" giây";
  if(sig>0){
    r.alarming=true;
    switch(sig){
      case 11:r.text=q+" bị lỗi truy cập bộ nhớ (SIGSEGV) nên tắt đột ngột"+after+".";break;
      case 9: r.text=q+" bị hệ thống tắt (SIGKILL), thường do HẾT RAM. Thử bật RAM ảo hoặc đóng bớt app.";break;
      case 6: r.text=q+" tự hủy vì lỗi nghiêm trọng (SIGABRT)"+after+".";break;
      case 7: r.text=q+" gặp lỗi bộ nhớ hoặc thẻ nhớ (SIGBUS)"+after+".";break;
      case 4: r.text=q+" chạy lệnh không hợp lệ (SIGILL), có thể sai kiến trúc ARM.";break;
      case 8: r.text=q+" lỗi tính toán (SIGFPE)"+after+".";break;
      default:r.text=q+" bị tắt đột ngột (tín hiệu "+std::to_string(sig)+")"+after+".";break;
    }
    return r;
  }
  if(code==127){r.alarming=true;r.text=q+" không mở được: launch script gọi lệnh hoặc file không tồn tại (mã 127).";return r;}
  if(code==126){r.alarming=true;r.text=q+" không mở được: thiếu quyền chạy hoặc sai thư mục (mã 126).";return r;}
  if(code!=0&&secs<5){r.alarming=true;r.text=q+" thoát lỗi ngay khi mở (mã "+std::to_string(code)+")"+after+": thường là lỗi lúc khởi động.";return r;}
  if(code!=0){r.text=q+" thoát với mã lỗi "+std::to_string(code)+after+".";}
  return r;
}

}
