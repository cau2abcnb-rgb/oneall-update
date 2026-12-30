// Kiểm thử tên chim do người dùng đặt (v1.8.3): cleanBirdName trong src/birdflight.hpp.
// Chạy: g++ -std=c++17 -Isrc tests/bird_name_test.cpp -o /tmp/bird_name && /tmp/bird_name
#include "birdflight.hpp"
#include <cstdio>
using namespace oneall;
static int fails=0,passes=0;
#define CK(c,msg) do{ if(c)++passes; else {++fails;std::printf("FAIL: %s\n",msg);} }while(0)
int main(){
  CK(cleanBirdName("")=="", "rỗng -> rỗng (dùng tên mặc định)");
  CK(cleanBirdName("   ")=="", "toàn khoảng trắng -> rỗng");
  CK(cleanBirdName("  Ánh Dương  ")=="Ánh Dương", "cắt khoảng trắng 2 đầu, giữ dấu tiếng Việt");
  CK(cleanBirdName("Bé\tBông\r\n")=="Bé Bông", "tab/xuống dòng/CR thành khoảng trắng, rồi cắt");
  CK(cleanBirdName("a=b")=="a=b", "dấu = vẫn giữ (settings đọc theo dấu = đầu tiên)");
  // dài hơn 20 ký tự UTF-8 -> cắt đúng 20 ký tự, không cắt giữa ký tự nhiều byte
  const std::string longName="ĐạiTướngChimÁnhDươngThiếuNiên";   // > 20 ký tự
  std::string c=cleanBirdName(longName);
  size_t chars=0; for(unsigned char ch:c) if((ch&0xC0)!=0x80) ++chars;
  CK(chars==20, "tối đa 20 ký tự");
  CK(c==longName.substr(0,c.size()), "phần đầu giữ nguyên");
  bool utf8ok=true; for(size_t i=0;i<c.size();){unsigned char ch=(unsigned char)c[i]; size_t n=ch<0x80?1:(ch>>5)==6?2:(ch>>4)==14?3:(ch>>3)==30?4:1; if(i+n>c.size())utf8ok=false; i+=n;}
  CK(utf8ok, "không cắt giữa ký tự UTF-8");
  CK(cleanBirdName("\x01\x02")=="", "ký tự điều khiển thuần -> rỗng");
  CK(cleanBirdName("Tí")=="Tí", "tên ngắn giữ nguyên");
  std::printf("%d passed, %d failed\n",passes,fails);
  return fails?1:0;
}
