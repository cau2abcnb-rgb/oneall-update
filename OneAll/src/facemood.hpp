#pragma once
// Mặt cảm xúc tự vẽ cạnh tin nhắn: 0 vui, 1 buồn, 2 đang nghĩ
#include <SDL.h>
#include <cmath>
#include <string>
inline int faceMoodFor(const std::string& s){
  for(const char* k:{"Đang nghĩ","đang nghĩ"}) if(s.find(k)!=std::string::npos) return 2;
  for(const char* k:{"lỗi","Lỗi","CHƯA","chưa","không được","Không "}) if(s.find(k)!=std::string::npos) return 1;
  return 0;
}
inline void drawFace(SDL_Renderer* r,int cx,int cy,int rad,int mood){
  auto disc=[&](int x,int y,int a){for(int j=-a;j<=a;j++){int w=(int)std::sqrt((double)(a*a-j*j));SDL_RenderDrawLine(r,x-w,y+j,x+w,y+j);}};
  SDL_SetRenderDrawColor(r,255,204,51,255);disc(cx,cy,rad);
  SDL_SetRenderDrawColor(r,70,45,20,255);
  disc(cx-rad/3,cy-rad/4,rad/8+1);disc(cx+rad/3,cy-rad/4,rad/8+1);
  for(int x=-rad/2;x<=rad/2;x++){
    const double u=(double)x/(rad/2.0);
    int y=mood==0?cy+rad/5+(int)((1-u*u)*rad/3):mood==1?cy+rad/2-(int)((1-u*u)*rad/4):cy+rad*2/5;
    SDL_RenderDrawLine(r,cx+x,y,cx+x,y+1);
  }
}
