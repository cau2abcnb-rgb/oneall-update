#pragma once
// Bàn phím ảo điều khiển bằng D-pad (dùng chung logic cho One All; hiển thị do UI vẽ).
#include <string>
#include <vector>
namespace oneall {
class Osk {
 public:
  std::string text; int r{0}, c{0}; bool shift{false}, sym{false};
  void begin(const std::string& initial){text=initial;r=0;c=0;shift=false;sym=false;}
  // trả: 0 tiếp tục, 1 xong (text hợp lệ), 2 hủy
  int handle(int action){
    int rows=5;
    if(action==1){r=(r+rows-1)%rows;clampCol();return 0;}
    if(action==2){r=(r+1)%rows;clampCol();return 0;}
    if(action==3){int n=cols();c=(c+n-1)%n;return 0;}
    if(action==4){int n=cols();c=(c+1)%n;return 0;}
    if(action==6){if(text.empty())return 2;popChar();return 0;}
    if(action==7){shift=!shift;return 0;}
    if(action==8){text.push_back(' ');return 0;}
    if(action==12)return 1;
    if(action==13){sym=!sym;return 0;}
    if(action==5)return press();
    return 0;
  }
  const std::vector<std::string>& specials() const { static const std::vector<std::string> s={"Shift","Dấu cách","www.",".com","https://","Xóa","Xong","Hủy"}; return s; }
  std::vector<std::string> row(int i) const {
    static const char* nor[4]={"1234567890","qwertyuiop","asdfghjkl.","zxcvbnm-_/"};
    static const char* syb[4]={":/?=&%#@+~","_-.,;!*()'","[]{}<>|\\^$","\"`!?~:;,.@"};
    std::vector<std::string> out;
    if(i==4){return specials();}
    std::string src=sym?syb[i]:nor[i];
    for(char ch:src){std::string s(1,ch);if(!sym&&shift&&ch>='a'&&ch<='z')s[0]=(char)(ch-32);out.push_back(s);}
    return out;
  }
 private:
  int cols() const { return r==4?8:10; }
  void clampCol(){int n=cols();if(c>=n)c=n-1;}
  void popChar(){while(!text.empty()){unsigned char ch=(unsigned char)text.back();text.pop_back();if((ch&0xC0)!=0x80)break;}}
  int press(){
    auto k=row(r);if(c>=(int)k.size())return 0;const std::string&s=k[c];
    if(r<4){text+=s;return 0;}
    if(s=="Shift"){shift=!shift;return 0;}
    if(s=="Dấu cách"){text.push_back(' ');return 0;}
    if(s=="Xóa"){popChar();return 0;}
    if(s=="Xong")return 1;
    if(s=="Hủy")return 2;
    text+=s;return 0;
  }
};
}
