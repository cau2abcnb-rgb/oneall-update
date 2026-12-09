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
inline const SDL_Color kAccentRgb[7]={{54,184,166,255},{66,133,244,255},{76,175,80,255},{140,100,230,255},{245,158,11,255},{232,90,150,255},{229,72,77,255}};
// Màu vòng sáng: 0 = màu riêng của từng kiểu, 1 = theo màu nhấn của app, 2..10 = màu cố định.
inline const char* const kRingColorNames[11]={"Mặc định theo kiểu","Theo màu nhấn","Trắng","Đỏ","Cam","Vàng","Xanh lá","Xanh ngọc","Xanh dương","Tím","Hồng"};
inline const SDL_Color kRingColorRgb[11]={{255,255,255,255},{255,255,255,255},{255,255,255,255},{255,60,60,255},{255,150,30,255},{255,220,50,255},{70,225,90,255},{40,225,205,255},{60,140,255,255},{170,110,255,255},{255,100,180,255}};
inline const char* const kRadiusNames[3]={"Vuông","Vừa","Tròn"};
// Độ che ảnh nền (v1.3.0): độ mờ của lớp khung chính đè lên ảnh nền (0 = để ảnh lộ rõ nhất).
inline const char* const kBgDimNames[4]={"Nhẹ","Vừa","Đậm","Rất đậm"};
inline const int kBgWinAlpha[4]={140,185,220,246};
inline const int kRadiusPct[3]={0,100,170};
inline SDL_Color mixc(SDL_Color a,SDL_Color b,int pctB,int alpha=255){
  auto m=[&](Uint8 x,Uint8 y){return (Uint8)((x*(100-pctB)+y*pctB)/100);};
  return SDL_Color{m(a.r,b.r),m(a.g,b.g),m(a.b,b.b),(Uint8)alpha};
}
inline Theme buildTheme(int mode,int accent,int radius){
  mode=std::clamp(mode,0,2);accent=std::clamp(accent,0,6);radius=std::clamp(radius,0,2);
  Theme t;SDL_Color a=kAccentRgb[accent],W{255,255,255,255},K{0,0,0,255};
  bool light=mode==2;
  t.radiusPct=kRadiusPct[radius];
  if(!light){
    t.bg=mode==1?SDL_Color{0,0,0,255}:SDL_Color{8,12,22,255};
    t.win=mode==1?SDL_Color{12,14,18,255}:SDL_Color{24,32,48,255};
    t.card={255,255,255,10,};t.card2={255,255,255,12};t.track={255,255,255,16};t.key={255,255,255,22};
    t.text={231,237,246,255};t.textHi={242,246,251,255};t.text2={174,188,207,255};t.muted={140,155,176,255};
    t.modal=mode==1?SDL_Color{0,0,0,252}:SDL_Color{9,14,25,250};
    t.accent=mixc(a,W,35);t.sel=mixc(a,a,0,45);t.sel2=mixc(a,a,0,55);t.selStrong=mixc(a,a,0,120);t.tabOn=mixc(a,K,15,80);
    t.bar=mixc(a,W,15);t.info={105,169,240,255};t.good={110,226,185,255};t.warn={255,214,120,255};t.bad={255,111,102,255};
  }else{
    t.bg={226,232,241,255};t.win={247,249,252,255};
    t.card={0,0,0,10};t.card2={0,0,0,12};t.track={0,0,0,24};t.key={0,0,0,16};
    t.text={22,30,44,255};t.textHi={8,14,26,255};t.text2={66,80,102,255};t.muted={104,118,140,255};
    t.modal={255,255,255,250};
    t.accent=mixc(a,K,30);t.sel=mixc(a,a,0,40);t.sel2=mixc(a,a,0,50);t.selStrong=mixc(a,a,0,90);t.tabOn=mixc(a,a,0,60);
    t.bar=a;t.info={40,100,190,255};t.good={20,138,98,255};t.warn={176,110,6,255};t.bad={200,48,48,255};
  }
  t.toast={20,26,40,235};t.toastText={236,244,250,255};
  return t;
}
inline Theme& themeRef(){static Theme t=buildTheme(0,0,1);return t;}
inline const Theme& theme(){return themeRef();}
}
#define TH (::oneall::theme())
