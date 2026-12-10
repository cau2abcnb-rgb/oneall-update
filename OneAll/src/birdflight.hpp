// Chim AThu báo lỗi (v1.8.1): phần LOGIC thuần (không phụ thuộc SDL) để kiểm thử được bằng g++.
//   birdPose()       đường bay của chim quanh ổ theo thời gian (cất cánh -> bay số 8 -> về đậu cạnh ổ)
//   revealBytes()    chữ chạy "chim đang nói": số byte đầu chuỗi (cắt đúng ranh giới UTF-8) đã hiện sau t giây
//   describeExit()   đổi mã thoát / tín hiệu của app thành câu tiếng Việt dễ hiểu và quyết định có báo bằng chim không
#pragma once
#include <cmath>
#include <string>
#include <algorithm>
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
