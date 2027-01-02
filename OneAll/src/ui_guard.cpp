// Tổng quản (quét lỗi nền) + chim AThu: tâm trạng ở header, thẻ Tổng quản trên Dashboard, cửa sổ chat với AI. (v1.8.0)
#include "facemood.hpp"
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
const char* const kBirdNames[6]={"happy","blink","sad","bored","think","talk"};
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
  mood=std::clamp(mood,0,5);if(birdTex_[mood])return birdTex_[mood];
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;if(birdTried_[mood]&&now-birdTried_[mood]<30000)return nullptr;
  birdTried_[mood]=now;Image img;std::string err;
  static const char* const kBirdPrefix[3]={"bird","phuong","rong"};const int sk=std::clamp(birdSkin_,0,2);
  const std::string dir=appHome()+"/assets/bird/";
  bool ok=loadPngFile(dir+kBirdPrefix[sk]+"_"+kBirdNames[mood]+".png",img,err);
  if(!ok&&sk!=0)ok=loadPngFile(dir+"bird_"+kBirdNames[mood]+".png",img,err);   // thiếu ảnh của skin: dùng ảnh chim cùng biểu cảm
  if(!ok)return nullptr;
  birdTex_[mood]=textureFromImage(img);birdW_[mood]=img.w;birdH_[mood]=img.h;return birdTex_[mood];
}
void UI::dropBird(){for(int i=0;i<6;i++){if(birdTex_[i]){SDL_DestroyTexture(birdTex_[i]);birdTex_[i]=nullptr;}birdTried_[i]=0;}}
void UI::drawBird(SDL_Rect box,int mood,double angle){
  if(!renderer_)return;SDL_Texture*t=birdTexFor(mood);
  if(!t){panel(box,box.h/2,TH.card);return;}                         // thiếu sprite: vẽ vòng tròn thay thế
  const int bw=birdW_[mood],bh=birdH_[mood];if(bw<=0||bh<=0)return;
  double s=std::min(double(box.w)/bw,double(box.h)/bh);int w=(int)std::lround(bw*s),h=(int)std::lround(bh*s);
  SDL_FRect d{box.x+(box.w-w)/2.0f,box.y+(box.h-h)/2.0f+dyOff_,(float)w,(float)h};SDL_RenderCopyExF(renderer_,t,nullptr,&d,angle,nullptr,SDL_FLIP_NONE);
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
  if(alertOn_){drawNest();return;}
  // v2.5.0: chim và ổ hiện ở MỌI tab (trước đây chỉ ở Dashboard)
  const int mood=birdMood();const Uint32 now=SDL_GetTicks();
  const double amp=0.0,per=mood==kSad?700.0:(mood==kThink?180.0:340.0);
  SDL_Rect r=birdRect_;r.y+=(int)std::lround(std::sin(now/per)*amp);
  {const int keepDy=dyOff_;dyOff_=0;drawNest();dyOff_=keepDy;}   // ổ luôn hiện, chim đậu trên ổ (bản vá: v1.8.1 thiếu ổ khi chim bình thường)
  if(birdFocus_)panel({birdRect_.x-8,birdRect_.y-4,birdRect_.w+16,birdRect_.h+8},16,TH.selStrong);
  if(huntStart_==0&&perchState_==0){                     // đang đi săn/đậu cài đặt thì chim không ở ổ (ổ vẫn hiện, trống)
    TrickPose tp;
    if(trickT0_!=0)tp=trickPose((double)(now-trickT0_),trickKind_);
    SDL_Rect rr=r;rr.x+=(int)std::lround(tp.dx);rr.y+=(int)std::lround(tp.dy);
    const int tm=trickT0_==0?mood:(trickKind_==0?kThink:(trickKind_==2?kBored:kHappy));
    drawBird(rr,tm,tp.angle);
  }
  if(guardE_>0&&!chatOn_)drawBadge(birdRect_.x+birdRect_.w-4,birdRect_.y+6,6);
  if(birdFocus_)text("A  Chat với AI",birdRect_.x+birdRect_.w+14,birdRect_.y+18,TH.muted,14);
}
bool UI::birdAtTop() const{
  switch(page_){
    case 0:return dashCur_<0&&dashScroll_<=0;
    case 1:return !selMode_&&cursor_<(grid_?gridCols():1);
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
// v1.9.4: kết quả lượt quét thật của chim ở menu máy: .guard/sweep.stat = epoch_xong|số_thẻ_đã_quét|số_thẻ_có_lỗi|lỗi|cảnh_báo
bool UI::readSweepStat(long long& when,int& cards,int& bad){
  const std::string l=readFirstLine(guardDir()+"/sweep.stat");if(l.empty())return false;
  std::vector<std::string> p;std::string cur;for(char c:l){if(c=='|'){p.push_back(cur);cur.clear();}else cur.push_back(c);}p.push_back(cur);
  if(p.size()<3)return false;
  for(int k=0;k<3;k++){if(p[k].empty())return false;for(char ch:p[k])if(ch<'0'||ch>'9')return false;}
  when=std::atoll(p[0].c_str());cards=std::atoi(p[1].c_str());bad=std::atoi(p[2].c_str());
  return when>0&&cards>=0;
}
// v1.8.8: lỗi thật của app/game để chim săn (.guard/prey.tsv: lvl<TAB>nguồn<TAB>mô tả<TAB>vị trí). Không có file = không có mồi.
void UI::readPrey(){
  preyLines_.clear();preyFolders_.clear();
  for(const char*name:{"/prey.tsv","/prey.away"}){   // prey.away: chim quest được lúc ở ngoài app
  std::ifstream f(guardDir()+name);std::string l;
  while(std::getline(f,l)&&preyLines_.size()<20){
    if(!l.empty()&&l.back()=='\r')l.pop_back();
    std::vector<std::string> c;std::string cur;for(char ch:l){if(ch=='\t'){c.push_back(cur);cur.clear();}else cur.push_back(ch);}c.push_back(cur);
    if(c.size()<3||c[2].empty())continue;
    const std::string line=clipChars(c[1]+": "+c[2],96);
    if(std::find(preyLines_.begin(),preyLines_.end(),line)==preyLines_.end())preyLines_.push_back(line);
    if(std::find(preyFolders_.begin(),preyFolders_.end(),c[1])==preyFolders_.end())preyFolders_.push_back(c[1]);
  }
  }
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
      guardPid_=-1;guardScanned_=true;readGuardSummary();readPrey();guardRead_=now;
      if(guardE_>0&&access((guardDir()+"/away").c_str(),F_OK)!=0)checkGuardAlert(); // v1.8.1: lỗi mới -> chim bay quanh ổ và nói; tắt chim thì dùng thông báo chữ như cũ
      guardPrevE_=guardE_;
      {   // v1.8.8: Tổng quản vừa TỰ SỬA lỗi đơn giản (scripts/guard.sh ghi .guard/fixed_new.txt) -> báo một lần rồi xóa
        const std::string fp=guardDir()+"/fixed_new.txt";int nfix=0;std::string what;
        {std::ifstream f(fp);std::string l;while(std::getline(f,l)){while(!l.empty()&&(l.back()=='\r'||l.back()==' '))l.pop_back();if(l.empty())continue;if(nfix<2){if(!what.empty())what+="; ";what+=l;}++nfix;}}
        if(nfix>0){std::remove(fp.c_str());setToast("Tổng quản đã tự sửa "+std::to_string(nfix)+" lỗi đơn giản: "+clipChars(what,130)+" (xem báo cáo)",10000);}
      }
    }
  }
  if(!guardHave_||now-guardRead_>2000){guardRead_=now;readGuardSummary();readPrey();}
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
// ------------------------------------------------------------------ chim báo lỗi (v1.8.1)
void UI::birdAlert(const std::string&title,const std::string&text,bool fromApp){
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;if(fromApp)lastAppAlertAt_=now;
  if(!birdAlertOn_){setToast(text,7000);return;}
  AlertMsg m{title,text,fromApp};
  if(alertOn_){if(alertText_==text)return;for(const auto&q:alertQ_)if(q.text==text)return;if(alertQ_.size()<3)alertQ_.push_back(m);return;}
  startAlert(m);
}
void UI::startAlert(const AlertMsg&m){
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;
  alertOn_=true;alertTitle_=m.title;alertText_=m.text;alertFromApp_=m.fromApp;alertAsk_=false;birdFocus_=false;
  alertStart_=now;alertSpeak_=now+600;alertEnd_=now+std::clamp<Uint32>(9000+60*(Uint32)m.text.size(),9000,20000);
}
void UI::alertDismiss(){
  alertOn_=false;alertAsk_=false;
  if(!alertQ_.empty()){AlertMsg m=alertQ_.front();alertQ_.erase(alertQ_.begin());startAlert(m);}
}
// A: xem báo cáo, X: hỏi AI giải thích, B: đóng. Phím khác đi qua bình thường.
bool UI::alertAction(int action){
  if(!alertOn_)return false;
  if(action==6){alertDismiss();return true;}
  if(action==5){const bool rep=!guardFile_.empty();alertDismiss();if(rep)openGuardReport();return true;}
  if(action==7){startAlertAsk();return true;}
  return false;
}
void UI::startAlertAsk(){
  if(chatPid_>0||alertAsk_){setToast("Chim đang nghĩ, đợi một chút nhé");return;}
  const std::string q="Máy chơi game TrimUI Brick vừa báo lỗi: "+alertTitle_+". "+alertText_+" Giải thích ngắn gọn (tối đa 3 câu) nguyên nhân có khả năng nhất và cách sửa.";
  alertAsk_=true;startChatJob(q);
  if(chatPid_<=0){alertAsk_=false;setToast("Thiếu scripts/guard.sh nên chưa hỏi được AI");}
}
// Tổng quản vừa quét xong có lỗi: đọc .guard/alert.tsv (E<TAB>nguồn<TAB>mô tả<TAB>vị trí) và cho chim báo lỗi đầu tiên.
void UI::checkGuardAlert(){
  std::vector<std::vector<std::string>> rows;{std::ifstream f(guardDir()+"/alert.tsv");std::string l;
    while(std::getline(f,l)&&rows.size()<3){if(!l.empty()&&l.back()=='\r')l.pop_back();std::vector<std::string> c;std::string cur;for(char ch:l){if(ch=='\t'){c.push_back(cur);cur.clear();}else cur.push_back(ch);}c.push_back(cur);if(c.size()>=3&&c[0]=="E")rows.push_back(c);}}
  const bool changed=guardE_!=guardPrevE_;
  if(rows.empty()){if(changed)setToast("Tổng quản: "+std::to_string(guardE_)+" lỗi — mở thẻ Tổng quản trên Dashboard ("+guardFile_+")",7000);return;}
  const std::string key=std::to_string(guardE_)+"|"+rows[0][1]+"|"+rows[0][2];
  if(key==alertKeySeen_)return;
  alertKeySeen_=key;
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;
  if(lastAppAlertAt_&&now-lastAppAlertAt_<30000)return;                  // app vừa thoát lỗi đã được chim báo rồi
  std::string txt=rows[0][2];
  if(rows[0].size()>=4&&!rows[0][3].empty()&&rows[0][3]!="-"){std::string loc=rows[0][3];for(auto&ch:loc)if(ch=='~')ch=' ';txt+="\nVị trí: "+clipChars(loc,110);}
  if(guardE_>1)txt+="\n(+"+std::to_string(guardE_-1)+" lỗi khác trong báo cáo)";
  birdAlert("Tổng quản báo lỗi: "+clipChars(rows[0][1],54),txt,false);
}
// Ổ chim (trống khi chim đang bay đi báo lỗi).
void UI::drawNest(){
  const SDL_Rect b=birdRect_;
  panel({b.x-2,b.y+30,b.w+4,24},12,C(150,104,60));
  panel({b.x+8,b.y+26,b.w-16,16},8,C(88,60,34));
  SDL_SetRenderDrawColor(renderer_,196,150,92,255);
  for(int i=0;i<6;i++){const int x0=b.x+6+i*11;SDL_RenderDrawLine(renderer_,x0,b.y+dyOff_+50,x0+9,b.y+dyOff_+36);}
  SDL_SetRenderDrawColor(renderer_,120,82,46,255);
  for(int i=0;i<5;i++){const int x0=b.x+10+i*12;SDL_RenderDrawLine(renderer_,x0+8,b.y+dyOff_+50,x0,b.y+dyOff_+38);}
}
void UI::drawBirdAlert(){
  if(!alertOn_||!renderer_)return;
  if(chatOn_){alertDismiss();return;}                                    // người dùng chủ động mở chat: thôi báo
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;
  if(alertAsk_&&chatPid_>0)alertEnd_=std::max(alertEnd_,now+8000);       // đang chờ AI: giữ bong bóng
  if(now>=alertEnd_){alertDismiss();return;}
  dyOff_=0;
  const double t=(now-alertStart_)/1000.0;
  const double nx=birdRect_.x+birdRect_.w/2.0,ny=birdRect_.y+birdRect_.h/2.0;
  const BirdPose p=birdPose(t,nx,ny);
  const bool thinking=alertAsk_&&chatPid_>0;
  const std::string body=thinking?std::string("Đang hỏi AI")+std::string((size_t)((now/400)%4),'.'):alertText_;
  const double st=now>alertSpeak_?(now-alertSpeak_)/1000.0:0.0;
  const size_t shown=thinking?body.size():revealBytes(body,st);
  const bool speaking=!thinking&&shown<body.size();
  const int mood=thinking?kThink:((speaking&&((now/130)%2==0))?kTalk:kSad);   // nhép miệng khi đang nói
  // chim: vỗ cánh (co giãn nhẹ), nghiêng theo hướng bay

  const int bw0=(int)std::lround(birdRect_.w*p.scale),bh0=(int)std::lround(birdRect_.h*p.scale);
  const SDL_Rect br{(int)std::lround(p.cx-bw0/2.0),(int)std::lround(p.cy-bh0/2.0),bw0,bh0};
  if(page_!=0){drawBubble(clipChars(alertText_.substr(0,alertText_.find('\n')),40),512,168);return;}   // tab khác: chỉ báo chữ, chim không bay sang
  drawBird(br,mood,p.angle);
  drawWingMarks(br);                                                       // v1.8.4: cánh đỏ khi báo lỗi
  if(!thinking){const int cx=br.x+br.w-4,cy=br.y+8;drawBadge(cx,cy,9);text("!",cx-3,cy-10,C(255,255,255),15);}
  if(t<0.45)return;                                                       // bong bóng hiện ra sau khi chim cất cánh
  const int a=(int)std::min(255.0,(t-0.45)*700.0);
  auto fade=[&](SDL_Color c){c.a=(Uint8)(c.a*a/255);return c;};
  const int bw=560,maxW=bw-40,lineH=24;
  int bx=(int)std::lround(nx)-bw/2;bx=std::clamp(bx,40,1024-40-bw);
  std::vector<std::string> lines=wrapText(body,17,maxW);
  if(lines.size()>6){lines.resize(6);lines.back()=clipChars(lines.back(),std::max<size_t>(8,lines.back().size()/2))+"...";}
  const int by=112,bh=14+34+(int)lines.size()*lineH+36;
  SDL_Color bo=TH.bad,bf=TH.modal;bubbleColors(bo,bf,TH.bad,TH.modal);   // v1.8.4: màu khung theo lựa chọn
  panel({bx+4,by+5,bw,bh},20,C(0,0,0,(Uint8)(110*a/255)));
  panel({bx-3,by-3,bw+6,bh+6},22,fade(bo));
  panel({bx,by,bw,bh},20,fade(bf));
  auto tri=[&](int cx,int tipY,int half,SDL_Color c){SDL_SetRenderDrawColor(renderer_,c.r,c.g,c.b,c.a);for(int i=0;i<=half;i++)SDL_RenderDrawLine(renderer_,cx-i,tipY+i,cx+i,tipY+i);};
  const int tailX=std::clamp((int)std::lround(nx),bx+40,bx+bw-40);
  tri(tailX,by-19,16,fade(bo));tri(tailX,by-15,16,fade(bf));   // đuôi bong bóng chỉ lên chim/ổ
  if(a<250)return;
  text(alertTitle_.empty()?birdTitle()+" báo lỗi":alertTitle_,bx+20,by+12,TH.bad,18);
  size_t left=shown;
  for(size_t k=0;k<lines.size();k++){
    const std::string&ln=lines[k];const size_t n=std::min(left,ln.size());size_t cut=n;
    while(cut>0&&cut<ln.size()&&(static_cast<unsigned char>(ln[cut])&0xC0)==0x80)--cut;
    if(cut>0)text(ln.substr(0,cut),bx+20,by+14+34+(int)k*lineH-8,TH.text,17);
    left-=std::min(left,ln.size()+1);
  }
  const int hy=by+bh-30;
  text(thinking?std::string("Đang chờ AI...     B Đóng"):std::string(guardFile_.empty()?"":"A Xem báo cáo     ")+"X Hỏi AI giải thích     B Đóng",bx+20,hy,TH.muted,14);
  const double total=std::max(1.0,(double)(alertEnd_-alertStart_)),remain=std::max(0.0,(double)(alertEnd_-now));
  panel({bx+20,by+bh-10,std::max(2,(int)((bw-40)*std::min(1.0,remain/total))),3},2,TH.bad);   // thanh đếm ngược tự đóng
}
// ------------------------------------------------------------------ chim săn sâu khi rảnh (v1.8.2)
// Rảnh tay >= 5 giây thì cứ 5-10 giây chim rời ổ, bắt một con sâu trong menu, rồi về ổ. Chỉ là hình vẽ: không chặn phím.
// v1.8.4: hai chấm đỏ hai bên cánh khi chim đang báo lỗi.
void UI::drawWingMarks(SDL_Rect br){
  const int y=br.y+br.h/2-3;
  panel({br.x+2,y,9,9},4,C(230,40,40,255));
  panel({br.x+br.w-11,y,9,9},4,C(230,40,40,255));
}
// v1.8.4: đang có bản OTA mới hoặc đang cập nhật -> chim bay đến tab Cài đặt và đậu; xong việc thì bay về ổ.
void UI::updatePerch(Uint32 now,bool alertBusy){
  const bool want=((otaModal_&&!otaDone_)||!otaAvail_.empty()||!appUpd_.empty())&&!alertBusy;
  perchApps_=!(otaModal_&&!otaDone_)&&otaAvail_.empty()&&!appUpd_.empty();   // chỉ app có bản mới: đậu ở tab Ứng dụng
  switch(perchState_){
    case 0: if(want){perchState_=1;perchT0_=now;} break;
    case 1: if(!want){perchState_=3;perchT0_=now;} else if(now-perchT0_>=1200){perchState_=2;} break;
    case 2: if(!want){perchState_=3;perchT0_=now;} break;
    case 3: if(want){perchState_=1;perchT0_=now;} else if(now-perchT0_>=1200){perchState_=0;} break;
  }
}
void UI::drawPerchBird(Uint32 now){
  double tx,ty;perchTarget(tx,ty,perchApps_);
  const double nx=birdRect_.x+birdRect_.w/2.0,ny=birdRect_.y+birdRect_.h/2.0;
  const double t=(double)(now-perchT0_);
  HuntPose p;
  if(perchState_==1)p=flyBetween(t,nx,ny,tx,ty,1200);
  else if(perchState_==3)p=flyBetween(t,tx,ty,nx,ny,1200);
  else{p.cx=tx;p.cy=ty;p.scale=1.1;p.angle=0;p.flying=false;}
  const bool updating=otaModal_&&!otaDone_;

  const int bw0=(int)std::lround(birdRect_.w*p.scale),bh0=(int)std::lround(birdRect_.h*p.scale);
  const SDL_Rect br{(int)std::lround(p.cx-bw0/2.0),(int)std::lround(p.cy-bh0/2.0),bw0,bh0};
  drawBird(br,updating?kThink:kHappy,p.angle);
  if(perchState_!=2)return;
  const std::string msg=updating?std::string("Đang cập nhật One All, chờ mình nhé!"):(perchApps_?std::to_string(appUpd_.size())+" app có bản mới rồi đó!":std::string("Có bản One All mới rồi đó!"));
  const int tw=textWidth(msg,16);
  const int w=std::min(440,tw+32),h=44;
  const int bx=std::clamp((int)std::lround(tx)-w/2,40,1024-40-w);
  const int by=168;
  bubbleFrame(bx,by,w,h,TH.selStrong,TH.modal);
  text(msg,bx+16,by+12,TH.text,16);
}
// v1.8.4: màu khung bong bóng theo lựa chọn (bubble_color); 0 = theo giao diện.
void UI::bubbleColors(SDL_Color& border,SDL_Color& fill,SDL_Color themeBorder,SDL_Color themeFill) const{
  if(bubbleColor_<=0||bubbleColor_>=kBubblePalCount){border=themeBorder;fill=themeFill;return;}
  const BubblePal& p=kBubblePals[bubbleColor_];
  border=C(p.br,p.bg,p.bb,255);fill=C(p.fr,p.fg,p.fb,255);
}
void UI::bubbleFrame(int x,int y,int w,int h,SDL_Color themeBorder,SDL_Color themeFill){
  SDL_Color bo,bf;bubbleColors(bo,bf,themeBorder,themeFill);
  panel({x-2,y-2,w+4,h+4},16,bo);
  panel({x,y,w,h},14,bf);
}
void UI::drawBubble(const std::string& msg,int cx,int by){
  const int tw=textWidth(msg,16);
  const int w=std::min(440,tw+32),h=44;
  const int bx=std::clamp(cx-w/2,40,1024-40-w);
  bubbleFrame(bx,by,w,h,TH.selStrong,TH.modal);
  text(msg,bx+16,by+12,TH.text,16);
}
void UI::drawHunt(){
  if(!renderer_)return;
  const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;
  updatePerch(now,alertOn_||chatOn_);   // v2.5.0: trước đây hàm này không được gọi nên chim không bao giờ đậu khi có bản mới
  if(perchState_!=0){huntStart_=0;huntNext_=0;trickT0_=0;drawPerchBird(now);return;}
  // v2.5.0: bay ở mọi tab
  const bool busy=alertOn_||chatOn_||confirm_||detail_||menu_||oskOn_;
  // v1.8.4: hành động đáng yêu: chỉ khi rảnh tay, không đi săn, không báo lỗi
  if(busy||huntStart_!=0){trickT0_=0;trickNext_=0;}
  else if(now-lastInputAt_>=5000){
    if(trickNext_==0)trickNext_=now+(Uint32)(trickDelaySec(trickSeed_)*1000.0);
    if(trickT0_!=0&&now-trickT0_>=(Uint32)trickDurMs(trickKind_)){trickT0_=0;trickNext_=now+(Uint32)(trickDelaySec(trickSeed_)*1000.0);}
    else if(trickT0_==0&&now>=trickNext_){trickKind_=(int)(huntMix(trickSeed_)%3);trickSeed_++;trickT0_=now;}
    if(trickT0_!=0&&huntStart_==0&&page_==0){drawBubble(std::string(trickLine(trickKind_)),birdRect_.x+birdRect_.w/2,168);}   // bong bóng chỉ ở Dashboard (ở tab khác sẽ đè lên nội dung)
  }
  if(busy){huntStart_=0;huntNext_=0;questReportEnd_=0;return;}
  if(huntStart_==0){
    if(now<questReportEnd_){trickNext_=0;trickT0_=0;drawQuestReport();return;}
    const std::string away=guardDir()+"/away";                      // chim vừa ở ngoài menu máy -> bay về tổ báo cáo
    if(guardScanned_&&!viewApps_.empty()&&access(away.c_str(),F_OK)==0){
      unlink(away.c_str());
      // v1.9.4: báo cáo CHỈ dựa trên lượt quét thật của chim ở menu máy (.guard/sweep.stat do guard.sh sweep ghi TRƯỚC khi bật cờ away).
      // Không có sweep.stat hợp lệ hoặc quá cũ (> 20 phút) thì im lặng, không báo số liệu không có thật.
      long long when=0;int cards=0,bad=0;
      if(readSweepStat(when,cards,bad)&&(long long)time(nullptr)-when<=1200&&(long long)time(nullptr)-when>=-300){
        questTotal_=questDone_=cards;questBad_.clear();
        for(const auto&f:preyFolders_)for(const auto&l:preyLines_)if(l.rfind(f+": ",0)==0){questBad_.push_back(l);break;}
        questFixN_=0;questFixTxt_.clear();   // v1.9.5: lỗi nhỏ chim vừa tự sửa lúc ở menu máy (.guard/fixed_away.txt), báo một lần rồi xóa
        {const std::string fp=guardDir()+"/fixed_away.txt";std::ifstream f(fp);std::string l;
         while(std::getline(f,l)){while(!l.empty()&&(l.back()=='\r'||l.back()==' '))l.pop_back();if(l.empty())continue;if(questFixN_<2){if(!questFixTxt_.empty())questFixTxt_+="; ";questFixTxt_+=l;}++questFixN_;}
         f.close();std::remove(fp.c_str());}
        {char hm[16]="";const time_t tt=(time_t)when;struct tm lt;if(localtime_r(&tt,&lt))std::strftime(hm,sizeof hm,"%H:%M",&lt);questWhen_=hm;}
        quest_.assign(1,{"","",-80,400});huntStart_=questBack_=now;questFx_=-80;questFy_=400;return;
      }
    }
    if(huntNext_==0)huntNext_=now+15000;                              // đậu 15 giây rồi bay lượn
    if(now>=huntNext_){huntStart_=now;trickT0_=0;}
    else if(page_==0&&huntNext_-now>9000&&trickT0_==0)drawBubble(huntLine(huntSeed_),birdRect_.x+birdRect_.w/2,168);
    return;
  }
  const double nx=birdRect_.x+birdRect_.w/2.0,ny=birdRect_.y+birdRect_.h/2.0;
  if(questBack_){                                                     // từ menu máy bay về tổ
    const HuntPose p=flyBetween(now-questBack_,questFx_,questFy_,nx,ny,1200);
    if(!p.flying){huntStart_=0;questBack_=0;huntNext_=now+30000;questReportEnd_=now+15000;return;}
    drawBird({(int)std::lround(p.cx)-37,(int)std::lround(p.cy)-30,74,60},kHappy,p.angle);return;
  }
  const double t=(now-huntStart_)/1000.0;                             // bay quanh app đúng 10 giây
  if(t>=10.0){huntStart_=0;huntNext_=now+20000;huntSeed_++;return;}
  auto ease=[](double u){u=std::clamp(u,0.0,1.0);return u*u*(3.0-2.0*u);};
  const int kind=(int)(huntSeed_%kFlightKinds);                         // v2.5.0: mỗi lượt một kiểu bay khác nhau
  const double k=ease(t/1.2)*ease((10.0-t)/1.2);
  double px,py;flightPath(kind,t,px,py);
  const double cx=nx+(px-nx)*k,cy=ny+(py-ny)*k;
  const int w=(int)std::lround(birdRect_.w*(1.0+0.15*k)),h=(int)std::lround(birdRect_.h*(1.0+0.15*k));
  dyOff_=0;
  if(SDL_Texture*tx=birdTexFor(kHappy)){SDL_FRect d{(float)(cx-w/2.0),(float)(cy-h/2.0),(float)w,(float)h};SDL_RenderCopyExF(renderer_,tx,nullptr,&d,flightAngle(kind,t)*k,nullptr,SDL_FLIP_NONE);}
}
void UI::startQuest(Uint32 now){
  quest_.clear();questBack_=0;questWhen_.clear();questFixN_=0;questFixTxt_.clear();questTotal_=(int)viewApps_.size();
  auto add=[&](const AppEntry&a,int x,int y){
    std::string f=a.path;while(!f.empty()&&f.back()=='/')f.pop_back();
    const size_t k=f.find_last_of('/');if(k!=std::string::npos)f=f.substr(k+1);
    quest_.push_back({a.name,f,x,y});};
  if(page_==1&&!cards_.empty()){                       // đậu ngay trên thẻ game đang hiện
    for(const auto&c:cards_)for(const auto&a:viewApps_)if(a.path==c.first){add(a,c.second.x+(grid_?c.second.w/2:c.second.w*3/4),c.second.y+8);break;}
  }else{                                               // tab khác: đậu trên thanh tab
    for(int k=0;k<(int)viewApps_.size()&&k<12;k++)add(viewApps_[k],48+(k%6)*155+73,104);
  }
  if(quest_.empty()){huntNext_=now+30000;return;}
  if(quest_.size()>3)quest_.resize(3);   // v1.8.9: tối đa 3 điểm đậu trong 10 giây
  huntStart_=now;trickT0_=0;
}
void UI::drawQuestReport(){
  std::vector<std::string> ln{"Chủ nhân ơi, mình về rồi!",
    questWhen_.empty()?"Đã soi "+std::to_string(questDone_)+"/"+std::to_string(questTotal_)+" game, "+std::to_string(questBad_.size())+" game có lỗi."
                      :"Lúc "+questWhen_+" mình đã quét "+std::to_string(questTotal_)+" thẻ game/app: "+(questBad_.empty()?std::string("không còn lỗi nào."):std::to_string(questBad_.size())+" thẻ lỗi khó, mình chưa tự sửa được nên báo chủ nhân.")};
  if(questFixN_>0)ln.insert(ln.begin()+2,"Mình đã tự sửa "+std::to_string(questFixN_)+" lỗi nhỏ: "+clipChars(questFixTxt_,150));
  for(size_t k=0;k<questBad_.size()&&k<4;k++)ln.push_back("• "+clipChars(questBad_[k],60));
  if(questBad_.size()>4)ln.push_back("... và "+std::to_string(questBad_.size()-4)+" game nữa (chấm đỏ)");
  const int w=700,h=24+(int)ln.size()*28,x=(1024-w)/2,y=168;
  bubbleFrame(x,y,w,h,TH.selStrong,TH.modal);
  for(size_t k=0;k<ln.size();k++)text(ln[k],x+18,y+12+(int)k*28,TH.text,17);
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
  if(alertAsk_){ // v1.8.1: câu hỏi "Hỏi AI giải thích lỗi" từ bong bóng: chim nói câu trả lời ngay trong bong bóng
    alertAsk_=false;std::string a;
    if(rc==0){a=trimNl(readAll(guardDir()+"/chat_out.txt",6000));if(a.empty())a="(AI không trả lời gì)";}
    else{std::string e=readFirstLine(guardDir()+"/ai_error");if(e.empty())e="Không gọi được AI";
      a="Không hỏi được AI: "+e+(rc==4?" Chép guard.conf.example thành guard.conf rồi điền GUARD_AI_KEY.":rc==5?" Kiểm tra Wi-Fi rồi hỏi lại.":"");}
    if(alertOn_){const Uint32 now=SDL_GetTicks()?SDL_GetTicks():1;alertText_=clipChars(a,420);alertSpeak_=now;alertEnd_=now+std::clamp<Uint32>(10000+60*(Uint32)alertText_.size(),12000,30000);}
    return;
  }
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
    "Sửa lỗi giúp tôi"};
  if(action==6){closeChat();return;}
  if(action==12){osk_.begin(birdName_);oskPurpose_=4;oskOn_=true;return;}   // START: đặt tên cho chim (lưu lại)
  if(action==1){chatScroll_+=72;return;}
  if(action==2){chatScroll_=std::max(0,chatScroll_-72);return;}
  if(action==3){chatFocus_=std::max(0,chatFocus_-1);return;}
  if(action==4){chatFocus_=std::min(6,chatFocus_+1);return;}
  if(action==8){chatReset();return;}
  if(action==7||(action==5&&chatFocus_==0)){osk_.begin("");oskPurpose_=3;oskOn_=true;return;}
  if(action==5){if(chatFocus_>=1&&chatFocus_<=4)sendChat(kQ[chatFocus_-1]);else if(chatFocus_==5)chatReset();else if(chatFocus_==6){bubbleColor_=bubbleCycle(bubbleColor_,1);saveSettings();setToast(std::string("Màu khung chat: ")+kBubblePals[bubbleColor_].name);}return;}
}
std::string UI::birdTitle() const{if(!birdName_.empty())return birdName_;return birdSkin_==1?std::string("Phượng AThu"):(birdSkin_==2?std::string("Rồng AThu"):std::string("Chim AThu"));}
void UI::drawChat(){
  if(!chatOn_||!renderer_)return;
  dyOff_=0;const Uint32 now=SDL_GetTicks();
  panel({0,100,1024,668},0,C(0,0,0,150));
  const SDL_Rect box{48,106,928,568};panel(box,22,TH.modal);
  const int mood=birdMood();
  drawBird({box.x+14,box.y+8,126,100},mood);
  text(birdTitle(),box.x+156,box.y+16,TH.accent,28);
  text(birdSays(mood),box.x+156,box.y+58,mood==kSad?TH.bad:TH.text2,17);
  text("Hỏi về lỗi, RAM, app... hoặc nói chuyện công việc",box.x+156,box.y+82,TH.muted,14);
  // vùng hội thoại
  const SDL_Rect area{box.x+14,box.y+118,box.w-28,300};panel(area,14,TH.card);
  const int maxW=area.w-150,lineH=24;
  struct Blk{bool user;std::vector<std::string> lines;int h;};
  std::vector<Blk> blks;
  if(chat_.empty())blks.push_back({false,wrapText(std::string("Chào bạn! Mình là ")+birdTitle()+". Hỏi mình về lỗi hệ thống, RAM, thẻ nhớ, app... hoặc bấm một câu hỏi nhanh bên dưới nhé. Gõ \"sửa lỗi\" để mình tự sửa lỗi đơn giản.",17,maxW),0});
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
      SDL_Rect br{b.user?area.x+area.w-58-w:area.x+58,y,w,b.h};
      std::string all;for(const auto&l:b.lines)all+=l+" ";
      drawFace(renderer_,b.user?area.x+area.w-30:area.x+30,y+18,16,b.user?0:faceMoodFor(all));
      if(b.user)panel(br,14,TH.sel);
      else if(bubbleColor_==0)panel(br,14,TH.card2);
      else{SDL_Color bo,bf;bubbleColors(bo,bf,TH.card2,TH.card2);panel({br.x-2,br.y-2,br.w+4,br.h+4},16,bo);panel(br,14,bf);}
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
  const char* labels[6]={"Tình trạng máy","Có lỗi nào?","Giải thích lỗi","Sửa lỗi giúp tôi","Xóa chat","Màu khung"};
  const int cw=(box.w-28-5*10)/6;
  for(int i=0;i<6;i++){
    SDL_Rect cr{box.x+14+i*(cw+10),box.y+488,cw,42};const bool f=chatFocus_==i+1;
    if(f)panel({cr.x-3,cr.y-3,cr.w+6,cr.h+6},14,TH.selStrong);
    panel(cr,11,f?TH.sel:TH.card2);int tw=textWidth(labels[i],16);text(labels[i],cr.x+std::max(6,(cr.w-tw)/2),cr.y+11,f?TH.textHi:TH.text,16);
  }
  text("Trái/Phải Chọn   A Gõ/Gửi   X Gõ câu hỏi   START Đổi tên chim   Y Xóa chat   Lên/Xuống Cuộn   B Đóng",box.x+20,box.y+box.h-26,TH.muted,14);
}
}
