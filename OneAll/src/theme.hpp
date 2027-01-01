#pragma once
// Hệ thống giao diện (theme) dùng chung cho TOÀN BỘ One All.
// Màu = Chế độ nền (Tối / Siêu tối / Sáng) x Màu nhấn (7 màu) + độ bo góc.
#include <SDL.h>
#include <algorithm>
namespace oneall {
struct Theme {
  SDL_Color bg,win,card,card2,track,key,text,textHi,text2,muted,modal,toast,toastText;
  SDL_Color accent,sel,sel2,selStrong,tabOn,bar,info,good,warn,bad;
  int radiusPct{100};
};
inline const char* const kModeNames[3]={"Tối","Siêu tối (AMOLED)","Sáng"};
inline const char* const kAccentNames[7]={"Xanh ngọc","Xanh dương","Xanh lá","Tím","Cam","Hồng","Đỏ"};
inline const SDL_Color kAccentRgb[7]={{64,200,224,255},{10,132,255,255},{48,209,88,255},{191,90,242,255},{255,159,10,255},{255,55,95,255},{255,69,58,255}};
// Màu vòng sáng: 0 = màu riêng của từng kiểu, 1 = theo màu nhấn của app, 2..10 = màu cố định.
inline const char* const kRingColorNames[11]={"Mặc định theo kiểu","Theo màu nhấn","Trắng","Đỏ","Cam","Vàng","Xanh lá","Xanh ngọc","Xanh dương","Tím","Hồng"};
inline const SDL_Color kRingColorRgb[11]={{255,255,255,255},{255,255,255,255},{255,255,255,255},{255,60,60,255},{255,150,30,255},{255,220,50,255},{70,225,90,255},{40,225,205,255},{60,140,255,255},{170,110,255,255},{255,100,180,255}};
inline const char* const kRadiusNames[3]={"Vuông","Vừa","Tròn"};
// Độ che ảnh nền (v1.3.0): độ mờ của lớp khung chính đè lên ảnh nền (0 = để ảnh lộ rõ nhất).
inline const char* const kBgDimNames[4]={"Nhẹ","Vừa","Đậm","Rất đậm"};
inline const int kBgWinAlpha[4]={140,185,220,246};
inline const int kRadiusPct[3]={60,170,230};
inline SDL_Color mixc(SDL_Color a,SDL_Color b,int pctB,int alpha=255){
  auto m=[&](Uint8 x,Uint8 y){return (Uint8)((x*(100-pctB)+y*pctB)/100);};
  return SDL_Color{m(a.r,b.r),m(a.g,b.g),m(a.b,b.b),(Uint8)alpha};
}
inline Theme buildTheme(int mode,int accent,int radius){
  mode=std::clamp(mode,0,2);accent=std::clamp(accent,0,6);radius=std::clamp(radius,0,2);
  Theme t;SDL_Color a=kAccentRgb[accent],W{255,255,255,255},K{0,0,0,255};
  bool light=mode==2;
  t.radiusPct=kRadiusPct[radius];
  // iOS 26: nền đen, khối kính mờ, màu hệ thống
  if(!light){
    t.bg={0,0,0,255};t.win=mode==1?SDL_Color{10,10,12,255}:SDL_Color{22,22,26,255};
    t.card={255,255,255,22};t.card2={255,255,255,18};t.track={255,255,255,34};t.key={255,255,255,40};
    t.text={245,245,247,255};t.textHi={255,255,255,255};t.text2={180,180,187,255};t.muted={142,142,147,255};
    t.modal={36,36,40,250};
    t.accent=mixc(a,W,10);t.sel=mixc(a,a,0,60);t.sel2=mixc(a,a,0,70);t.selStrong=mixc(a,a,0,140);t.tabOn={255,255,255,52};
    t.bar=a;t.info={10,132,255,255};t.good={48,209,88,255};t.warn={255,214,10,255};t.bad={255,69,58,255};
  }else{
    t.bg={229,229,234,255};t.win={242,242,247,255};
    t.card={255,255,255,235};t.card2={255,255,255,220};t.track={0,0,0,26};t.key={0,0,0,18};
    t.text={28,28,30,255};t.textHi={0,0,0,255};t.text2={72,72,78,255};t.muted={120,120,128,255};
    t.modal={255,255,255,250};
    t.accent=mixc(a,K,18);t.sel=mixc(a,a,0,40);t.sel2=mixc(a,a,0,50);t.selStrong=mixc(a,a,0,90);t.tabOn={255,255,255,255};
    t.bar=a;t.info={0,122,255,255};t.good={36,138,61,255};t.warn={178,110,0,255};t.bad={215,0,21,255};
  }
  t.toast={20,26,40,235};t.toastText={236,244,250,255};
  return t;
}
inline Theme& themeRef(){static Theme t=buildTheme(0,0,1);return t;}
inline const Theme& theme(){return themeRef();}
}
#define TH (::oneall::theme())
