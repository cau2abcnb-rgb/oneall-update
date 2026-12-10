#pragma once
// Bàn phím ảo điều khiển bằng D-pad (dùng chung logic cho One All; hiển thị do UI vẽ).
// v1.8.5: gõ Telex để có dấu tiếng Việt (L1 bật/tắt; mặc định bật). Chỉ dùng phím a-z nên không đổi bố cục.
#include <string>
#include <vector>
#include "telex.hpp"
namespace oneall {
class Osk {
 public:
  std::string text;                    // chuỗi đang hiển thị (đã ghép dấu nếu Telex bật)
  int r{0}, c{0}; bool shift{false}, sym{false}; bool telex{true};
  void begin(const std::string& initial){base_=initial;raw_.clear();text=initial;literal_=false;r=0;c=0;shift=false;sym=false;}
  // trả: 0 tiếp tục, 1 xong (text hợp lệ), 2 hủy
  int handle(int action){
    int rows=5;
    if(action==1){r=(r+rows-1)%rows;clampCol();return 0;}
    if(action==2){r=(r+1)%rows;clampCol();return 0;}
    if(action==3){int n=cols();c=(c+n-1)%n;return 0;}
    if(action==4){int n=cols();c=(c+1)%n;return 0;}
    if(action==6){if(text.empty())return 2;backspace();return 0;}
    if(action==7){shift=!shift;return 0;}
    if(action==8){addSpace();return 0;}
    if(action==10){toggleTelex();return 0;}        // L1: bật/tắt Telex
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
  std::string base_;          // phần đã chốt (không còn ghép dấu)
  std::u32string raw_;        // các phím a-z của từ đang gõ (Telex)
  bool literal_{false};       // vừa chèn www./.com/https:// -> chữ gõ tiếp giữ nguyên đến khi cách
  int cols() const { return r==4?8:10; }
  void clampCol(){int n=cols();if(c>=n)c=n-1;}
  void refresh(){ text=base_+telex::toUtf8(telex::compose(raw_)); }
  // Chốt từ đang gõ vào base_ (trước khi thêm ký tự không phải chữ Telex).
  void commit(){ base_=text; raw_.clear(); }
  void popChar(std::string& s){while(!s.empty()){unsigned char ch=(unsigned char)s.back();s.pop_back();if((ch&0xC0)!=0x80)break;}}
  void backspace(){
    if(!raw_.empty()){ raw_.pop_back(); refresh(); return; }
    popChar(base_); text=base_;
  }
  void addSpace(){ commit(); base_+=' '; text=base_; literal_=false; }
  void typeKey(const std::string& s){
    // Chữ cái a-z khi Telex bật: đưa vào từ đang gõ để ghép dấu. Mọi thứ khác: chốt rồi thêm nguyên văn.
    if(telex && !literal_ && s.size()==1 && ((s[0]>='a'&&s[0]<='z')||(s[0]>='A'&&s[0]<='Z'))){
      raw_.push_back((char32_t)(unsigned char)s[0]); refresh(); return;
    }
    commit(); base_+=s; text=base_;
  }
  void toggleTelex(){ commit(); telex=!telex; text=base_; literal_=false; }
  int press(){
    auto k=row(r);if(c>=(int)k.size())return 0;const std::string&s=k[c];
    if(r<4){typeKey(s);return 0;}
    if(s=="Shift"){shift=!shift;return 0;}
    if(s=="Dấu cách"){addSpace();return 0;}
    if(s=="Xóa"){backspace();return 0;}
    if(s=="Xong")return 1;
    if(s=="Hủy")return 2;
    commit(); base_+=s; text=base_; literal_=true;   // www. .com https:// : nguyên văn, và chữ gõ tiếp cũng không ghép dấu
    return 0;
  }
};
}
