// Tổng quản (quét lỗi nền) + chim AThu: tâm trạng ở header, thẻ Tổng quản trên Dashboard, cửa sổ chat với AI. (v1.8.0)
#include "ui.hpp"
#include "theme.hpp"
#include <algorithm>
#include <cmath>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <sstream>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/wait.h>
namespace oneall {
namespace {
SDL_Color C(Uint8 r,Uint8 g,Uint8 b,Uint8 a=255){return SDL_Color{r,g,b,a};}
const char* const kBirdNames[5]={"happy","blink","sad","bored","think"};
std::string guardDir(){return appHome()+"/.guard";}
std::string guardScript(){return appHome()+"/scripts/guard.sh";}
// Chạy guard.sh nền (stdin/out/err -> /dev/null). Trả pid hoặc -1.
pid_t spawnGuard(const char* a1,const char* a2=nullptr){
  std::string script=guardScript();if(access(script.c_str(),R_OK)!=0)return -1;
  mkdir(guardDir().c_str(),0755);
  pid_t pid=fork();
  if(pid==0){int nul=::open("/dev/null",O_RDWR);if(nul>=0){dup2(nul,0);dup2(nul,1);dup2(nul,2);}
    if(a2)execl("/bin/sh","sh",script.c_str(),a1,a2,(char*)nullptr);else execl("/bin/sh","sh",script.c_str(),a1,(char*)nullptr);_exit(127);}
  return pid;
}
std::string readFirstLine(const std::string& path){std::ifstream f(path);std::string l;std::getline(f,l);while(!l.empty()&&(l.back()=='\r'||l.back()==' '))l.pop_back();return l;}
std::string readAll(const std::string& path,size_t cap=20000){std::ifstream f(path,std::ios::binary);std::string s((std::istreambuf_iterator<char>(f)),{});if(s.size()>cap)s.resize(cap);return s;}
std::string trimNl(std::string s){while(!s.empty()&&(s.back()=='\n'||s.back()=='\r'||s.back()==' '))s.pop_back();size_t a=0;while(a<s.size()&&(s[a]=='\n'||s[a]=='\r'||s[a]==' '))++a;return s.substr(a);}
// Giải mã chuỗi JSON đã escape (do guard.sh ghi trong chat.tsv): \\ \" \n \t
std::string jsonUnesc(const std::string& s){std::string o;for(size_t i=0;i<s.size();++i){if(s[i]=='\\'&&i+1<s.size()){char c=s[++i];if(c=='n')o+='\n';else if(c=='t')o+=' ';else o+=c;}else o+=s[i];}return o;}
size_t u8len(unsigned char c){return c<0x80?1:(c>>5)==6?2:(c>>4)==14?3:4;}
}
// ------------------------------------------------------------------ chim
SDL_Texture* UI::birdTexFor(int mood){
  mood=std::clamp(mood,0,4);if(birdTex_[mood])return birdTex_[mood];
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;if(birdTried_[mood]&&now-birdTried_[mood]<30000)return nullptr;
  birdTried_[mood]=now;Image img;std::string err;
  if(!loadPngFile(appHome()+"/assets/bird/bird_"+kBirdNames[mood]+".png",img,err))return nullptr;
  birdTex_[mood]=textureFromImage(img);birdW_[mood]=img.w;birdH_[mood]=img.h;return birdTex_[mood];
}
void UI::dropBird(){for(int i=0;i<5;i++){if(birdTex_[i]){SDL_DestroyTexture(birdTex_[i]);birdTex_[i]=nullptr;}birdTried_[i]=0;}}
void UI::drawBird(SDL_Rect box,int mood){
  if(!renderer_)return;SDL_Texture*t=birdTexFor(mood);
  if(!t){panel(box,box.h/2,TH.card);return;}                         // thiếu sprite: vẽ vòng tròn thay thế
  const int bw=birdW_[mood],bh=birdH_[mood];if(bw<=0||bh<=0)return;
  double s=std::min(double(box.w)/bw,double(box.h)/bh);int w=(int)std::lround(bw*s),h=(int)std::lround(bh*s);
  SDL_Rect d{box.x+(box.w-w)/2,box.y+(box.h-h)/2+dyOff_,w,h};SDL_RenderCopy(renderer_,t,nullptr,&d);
}
// Tâm trạng: đang nghĩ (chờ AI) > buồn (có lỗi) > chán (lâu không bấm gì) > vui (thỉnh thoảng nháy mắt)
int UI::birdMood(){
  const Uint32 now=SDL_GetTicks();
  if(chatPid_>0||askPid_>0)return kThink;
  if(guardE_>0)return kSad;
  if(now-lastInputAt_>90000)return kBored;
  if(now%4300<160)return kBlink;
  return kHappy;
}
std::string UI::birdSays(int mood){
  if(mood==kThink)return "Đang nghĩ... chờ mình một chút nhé";
  if(mood==kSad)return "Mình buồn: có "+std::to_string(guardE_)+" lỗi cần xem (thẻ Tổng quản trên Dashboard)";
  if(mood==kBored)return "Chán quá... trò chuyện với mình đi!";
  if(guardW_>0)return "Mình vui, nhưng có "+std::to_string(guardW_)+" cảnh báo nhỏ";
  return "Mình đang vui! Hỏi gì cũng được.";
}
void UI::drawBirdHeader(){
  const int mood=birdMood();const Uint32 now=SDL_GetTicks();
  const double amp=mood==kBored?0.0:(mood==kSad?1.0:2.0),per=mood==kSad?700.0:(mood==kThink?180.0:340.0);
  SDL_Rect r=birdRect_;r.y+=(int)std::lround(std::sin(now/per)*amp);
  if(birdFocus_)panel({birdRect_.x-8,birdRect_.y-4,birdRect_.w+16,birdRect_.h+8},16,TH.selStrong);
  drawBird(r,mood);
  if(guardE_>0&&!chatOn_)drawBadge(birdRect_.x+birdRect_.w-4,birdRect_.y+6,6);
  if(birdFocus_)text("A  Chat với AI",birdRect_.x+birdRect_.w+14,birdRect_.y+18,TH.muted,14);
}
bool UI::birdAtTop() const{
  switch(page_){
    case 0:return dashCur_<0&&dashScroll_<=0;
    case 1:return !selMode_&&cursor_<(grid_?(zoom_>=2?2:(zoom_<=-1?4:3)):1);
    case 2:case 4:return cursor_==0;
    case 5:return cursor_<3;
    default:return false;
  }
}
// ------------------------------------------------------------------ Tổng quản
void UI::readGuardSummary(){
  std::string l=readFirstLine(guardDir()+"/summary");if(l.empty())return;
  std::vector<std::string> p;std::string cur;for(char c:l){if(c=='|'){p.push_back(cur);cur.clear();}else cur.push_back(c);}p.push_back(cur);
  if(p.size()<3)return;
  guardE_=std::max(0,std::atoi(p[0].c_str()));guardW_=std::max(0,std::atoi(p[1].c_str()));guardFile_=p[2];guardHave_=true;
}
void UI::startGuardJob(){
  const Uint32 now=SDL_GetTicks();nextGuard_=now+600000;                 // quét lại sau 10 phút (hoặc sớm hơn nếu guardRescanSoon)
  if(guardPid_>0)return;
  pid_t p=spawnGuard("scan");if(p<0){nextGuard_=now+3600000;return;}guardPid_=p;
}
void UI::pollGuard(){
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;if(!lastInputAt_)lastInputAt_=now;
  if(guardPid_>0){
    int st=0;pid_t r=waitpid(guardPid_,&st,WNOHANG);
    if(r==guardPid_||r<0){
      guardPid_=-1;readGuardSummary();guardRead_=now;
      if(guardE_>0&&guardE_!=guardPrevE_)setToast("Tổng quản: "+std::to_string(guardE_)+" lỗi — mở thẻ Tổng quản trên Dashboard ("+guardFile_+")",7000);
      guardPrevE_=guardE_;
    }
  }
  if(!guardHave_||now-guardRead_>2000){guardRead_=now;readGuardSummary();}
  if(guardPid_<=0){
    if(nextGuard_==0)nextGuard_=now+10000;                                // lần đầu: 10 giây sau khi mở
    if(now>=nextGuard_)startGuardJob();
  }
  pollAsk();pollChat();
}
void UI::openGuardReport(){
  if(guardFile_.empty()){setToast(guardPid_>0?"Tổng quản đang quét, đợi vài giây...":"Chưa có báo cáo. Tổng quản sẽ quét ngay.");nextGuard_=1;return;}
  guardRep_=guardDir()+"/"+guardFile_;
  showFile("TỔNG QUẢN  ·  "+guardFile_,guardRep_,400,false);detailKind_=2;
}
void UI::guardAck(){
  pid_t p=spawnGuard("ack");if(p>0){int st=0;while(waitpid(p,&st,0)<0&&errno==EINTR){}}
  readGuardSummary();guardPrevE_=guardE_;detail_=false;detailKind_=0;reportScroll_=0;
  setToast("Đã đánh dấu đã xem. Tổng quản chỉ báo lỗi MỚI từ bây giờ.",5000);
}
void UI::startAskJob(){
  if(askPid_>0){setToast("Đang hỏi AI, đợi xong đã");return;}
  if(guardRep_.empty()){return;}
  pid_t p=spawnGuard("ask",guardRep_.c_str());if(p<0){setToast("Thiếu scripts/guard.sh");return;}
  askPid_=p;setToast("Đang hỏi AI giải thích lỗi... (cần Wi-Fi, tối đa ~90 giây)",6000);
}
void UI::pollAsk(){
  if(askPid_<=0)return;
  int st=0;pid_t r=waitpid(askPid_,&st,WNOHANG);if(r!=askPid_&&r>=0)return;
  askPid_=-1;int rc=(r>0&&WIFEXITED(st))?WEXITSTATUS(st):1;
  if(rc==0){showFile("AI GIẢI THÍCH  ·  "+guardFile_,guardRep_+".ai.txt",400,false);detailKind_=2;setToast("AI đã trả lời (chỉ là gợi ý, hãy kiểm tra trước khi làm theo)",5000);}
  else{std::string e=readFirstLine(guardDir()+"/ai_error");setToast(e.empty()?"Không hỏi được AI":e,7000);}
}
void UI::drawGuardTile(SDL_Rect r,bool cur){
  const bool scanning=guardPid_>0;
  const int mood=birdMood();
  drawBird({r.x+8,r.y+6,72,58},mood==kThink?kThink:(guardE_>0?kSad:(mood==kBored?kBored:kHappy)));
  const int tx=r.x+90,mw=r.w-90-12,fw=r.w-28;
  auto fit=[&](std::string s,int size,int maxW)->std::string{
    if(textWidth(s,size)<=maxW)return s;
    while(!s.empty()){size_t k=s.size()-1;while(k>0&&(static_cast<unsigned char>(s[k])&0xC0)==0x80)--k;s.resize(k);if(textWidth(s+"...",size)<=maxW)return s+"...";}
    return s;};
  text("Tổng quản",tx,r.y+10,TH.textHi,20);
  std::string st;SDL_Color sc=TH.good;
  if(!guardHave_){st=scanning?"Đang quét...":"Chưa quét";sc=TH.text2;}
  else if(guardE_>0){st=std::to_string(guardE_)+" lỗi"+(guardW_>0?" · "+std::to_string(guardW_)+" cảnh báo":"");sc=TH.bad;}
  else if(guardW_>0){st=std::to_string(guardW_)+" cảnh báo";sc=TH.warn;}
  else{st="Không có lỗi";}
  text(fit(scanning&&guardHave_?st+" · đang quét":st,16,mw),tx,r.y+38,sc,16);
  text(cur?"A  Mở báo cáo":"Báo cáo lỗi",tx,r.y+62,cur?TH.textHi:TH.muted,14);
  // tên file báo cáo: dòng riêng, rộng hết thẻ để hiện đủ
  text(fit(guardFile_.empty()?std::string("Chưa có file báo cáo"):guardFile_,14,fw),r.x+14,r.y+86,TH.text2,14);
}
// ------------------------------------------------------------------ chat
std::vector<std::string> UI::wrapText(const std::string& s,int size,int maxW){
  std::vector<std::string> out;std::istringstream in(s);std::string para;
  while(std::getline(in,para)){
    if(!para.empty()&&para.back()=='\r')para.pop_back();
    if(para.empty()){out.push_back("");continue;}
    std::string line;size_t i=0;
    while(i<para.size()){
      size_t j=para.find(' ',i);if(j==std::string::npos)j=para.size();
      std::string w=para.substr(i,j-i);i=j+1;
      std::string cand=line.empty()?w:line+" "+w;
      if(textWidth(cand,size)<=maxW){line=cand;continue;}
      if(!line.empty()){out.push_back(line);line.clear();}
      // từ dài hơn cả dòng: cắt theo ký tự UTF-8
      while(textWidth(w,size)>maxW&&!w.empty()){size_t k=0,last=0;while(k<w.size()){size_t nk=std::min(w.size(),k+u8len((unsigned char)w[k]));if(textWidth(w.substr(0,nk),size)>maxW)break;last=nk;k=nk;}
        if(!last)last=std::min(w.size(),u8len((unsigned char)w[0]));out.push_back(w.substr(0,last));w=w.substr(last);}
      line=w;
    }
    out.push_back(line);
  }
  if(out.empty())out.push_back("");
  return out;
}
void UI::loadChatHistory(){
  chatLoaded_=true;std::ifstream f(guardDir()+"/chat.tsv");std::string l;
  while(std::getline(f,l)){size_t t=l.find('\t');if(t==std::string::npos||t<1)continue;ChatMsg m;m.user=l[0]=='u';m.text=jsonUnesc(l.substr(t+1));if(!m.text.empty())chat_.push_back(m);}
  while(chat_.size()>40)chat_.erase(chat_.begin());
}
void UI::openChat(){chatOn_=true;chatFocus_=0;chatScroll_=0;birdFocus_=false;lastInputAt_=SDL_GetTicks();if(!chatLoaded_)loadChatHistory();}
void UI::closeChat(){chatOn_=false;}
void UI::chatReset(){
  pid_t p=spawnGuard("chatreset");if(p>0){int st=0;while(waitpid(p,&st,0)<0&&errno==EINTR){}}
  chat_.clear();chatScroll_=0;setToast("Đã xóa cuộc trò chuyện");
}
void UI::sendChat(const std::string& q){
  if(chatPid_>0){setToast("Chim đang nghĩ, đợi một chút nhé");return;}
  chat_.push_back(ChatMsg{true,q});chatScroll_=0;startChatJob(q);
}
void UI::startChatJob(const std::string& q){
  mkdir(guardDir().c_str(),0755);
  {std::ofstream f(guardDir()+"/chat_in.txt",std::ios::trunc);f<<q;}
  pid_t p=spawnGuard("chat");
  if(p<0){chat_.push_back(ChatMsg{false,"Thiếu scripts/guard.sh nên mình chưa trả lời được."});return;}
  chatPid_=p;chatStart_=SDL_GetTicks();
}
void UI::pollChat(){
  if(chatPid_<=0)return;
  int st=0;pid_t r=waitpid(chatPid_,&st,WNOHANG);if(r!=chatPid_&&r>=0)return;
  chatPid_=-1;int rc=(r>0&&WIFEXITED(st))?WEXITSTATUS(st):1;chatScroll_=0;
  if(rc==0){std::string a=trimNl(readAll(guardDir()+"/chat_out.txt",6000));if(a.empty())a="(AI không trả lời gì)";chat_.push_back(ChatMsg{false,a});}
  else{std::string e=readFirstLine(guardDir()+"/ai_error");if(e.empty())e="Không gọi được AI";
    chat_.push_back(ChatMsg{false,"⚠ "+e+(rc==4?"\nCách bật: chép guard.conf.example thành guard.conf rồi điền GUARD_AI_KEY (xem README)."
      :rc==5?"\nKiểm tra Wi-Fi rồi hỏi lại.":"")});}
}
void UI::chatAction(int action){
  static const char* const kQ[4]={
    "Tình trạng máy hiện tại thế nào? Tóm tắt RAM, thẻ nhớ và nêu cảnh báo nếu có.",
    "Hiện có lỗi nào của hệ thống hoặc của các app/game không? Nếu có thì nói rõ lỗi gì, ở file nào.",
    "Giải thích báo cáo lỗi mới nhất của Tổng quản và cách sửa từng bước.",
    "Cho mình vài mẹo tiết kiệm pin khi chơi game trên máy này."};
  if(action==6){closeChat();return;}
  if(action==1){chatScroll_+=72;return;}
  if(action==2){chatScroll_=std::max(0,chatScroll_-72);return;}
  if(action==3){chatFocus_=std::max(0,chatFocus_-1);return;}
  if(action==4){chatFocus_=std::min(5,chatFocus_+1);return;}
  if(action==8){chatReset();return;}
  if(action==7||(action==5&&chatFocus_==0)){osk_.begin("");oskPurpose_=3;oskOn_=true;return;}
  if(action==5){if(chatFocus_>=1&&chatFocus_<=4)sendChat(kQ[chatFocus_-1]);else if(chatFocus_==5)chatReset();return;}
}
void UI::drawChat(){
  if(!chatOn_||!renderer_)return;
  dyOff_=0;const Uint32 now=SDL_GetTicks();
  panel({0,100,1024,668},0,C(0,0,0,150));
  const SDL_Rect box{48,106,928,568};panel(box,22,TH.modal);
  const int mood=birdMood();
  drawBird({box.x+14,box.y+8,126,100},mood);
  text("Chim AThu",box.x+156,box.y+16,TH.accent,28);
  text(birdSays(mood),box.x+156,box.y+58,mood==kSad?TH.bad:TH.text2,17);
  text("Hỏi về lỗi, RAM, app... hoặc nói chuyện công việc",box.x+156,box.y+82,TH.muted,14);
  // vùng hội thoại
  const SDL_Rect area{box.x+14,box.y+118,box.w-28,300};panel(area,14,TH.card);
  const int maxW=area.w-150,lineH=24;
  struct Blk{bool user;std::vector<std::string> lines;int h;};
  std::vector<Blk> blks;
  if(chat_.empty())blks.push_back({false,wrapText("Chào bạn! Mình là Chim AThu. Hỏi mình về lỗi hệ thống, RAM, thẻ nhớ, app... hoặc bấm một câu hỏi nhanh bên dưới nhé. (Gõ không dấu cũng được.)",17,maxW),0});
  for(const auto&m:chat_)blks.push_back({m.user,wrapText(m.text,17,maxW),0});
  if(chatPid_>0){int dots=(int)((now/400)%4);blks.push_back({false,{std::string("Đang nghĩ")+std::string(dots,'.')},0});}
  int total=0;for(auto&b:blks){b.h=(int)b.lines.size()*lineH+16;total+=b.h+10;}
  const int maxScroll=std::max(0,total-area.h+10);chatScroll_=std::clamp(chatScroll_,0,maxScroll);
  SDL_Rect clip{area.x,area.y+2,area.w,area.h-4};SDL_RenderSetClipRect(renderer_,&clip);
  int y=area.y+area.h-8+chatScroll_;
  for(int i=(int)blks.size()-1;i>=0;--i){
    const Blk&b=blks[i];y-=b.h;
    if(y+b.h>=area.y&&y<=area.y+area.h){
      int w=0;for(const auto&l:b.lines)w=std::max(w,textWidth(l,17));w+=28;
      SDL_Rect br{b.user?area.x+area.w-12-w:area.x+12,y,w,b.h};
      panel(br,14,b.user?TH.sel:TH.card2);
      for(size_t k=0;k<b.lines.size();k++)text(b.lines[k],br.x+14,br.y+8+(int)k*lineH,b.user?TH.textHi:TH.text,17);
    }
    y-=10;
  }
  SDL_RenderSetClipRect(renderer_,nullptr);
  if(maxScroll>0){text(chatScroll_<maxScroll?"▲ Lên: xem tin cũ":"",area.x+area.w-170,area.y+6,TH.muted,14);}
  // ô nhập + câu hỏi nhanh
  const SDL_Rect in{box.x+14,box.y+430,box.w-28,46};
  panel(in,12,chatFocus_==0?TH.sel:TH.key);if(chatFocus_==0)panel({in.x-3,in.y-3,in.w+6,in.h+6},15,TH.selStrong),panel(in,12,TH.sel);
  text("A / X  Gõ câu hỏi bằng bàn phím ảo...",in.x+16,in.y+13,chatFocus_==0?TH.textHi:TH.text2,18);
  const char* labels[5]={"Tình trạng máy","Có lỗi nào?","Giải thích lỗi","Mẹo tiết kiệm pin","Xóa chat"};
  const int cw=(box.w-28-4*10)/5;
  for(int i=0;i<5;i++){
    SDL_Rect cr{box.x+14+i*(cw+10),box.y+488,cw,42};const bool f=chatFocus_==i+1;
    if(f)panel({cr.x-3,cr.y-3,cr.w+6,cr.h+6},14,TH.selStrong);
    panel(cr,11,f?TH.sel:TH.card2);int tw=textWidth(labels[i],16);text(labels[i],cr.x+std::max(6,(cr.w-tw)/2),cr.y+11,f?TH.textHi:TH.text,16);
  }
  text("Trái/Phải Chọn     A Gõ / Gửi     X Gõ câu hỏi     Y Xóa chat     Lên/Xuống Cuộn     B Đóng chat",box.x+20,box.y+box.h-26,TH.muted,14);
}
}
