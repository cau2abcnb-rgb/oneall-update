#include "common.hpp"
#include "ui.hpp"
#include "wifi.hpp"
#include <cstdlib>
#include <cerrno>
#include <iostream>
#include <fstream>
#include <ctime>
#include <sys/stat.h>
#include <filesystem>
#include <sys/wait.h>
#include <unistd.h>
namespace oneall {
int verifyMain(const std::string&,const std::string&,const std::string&);
std::string appsRoot(){const char*p=std::getenv("ONEALL_APPS_ROOT");return p&&*p?p:"/mnt/SDCARD/Apps";}
std::string appHome(){const char*p=std::getenv("ONEALL_HOME");if(p&&*p)return p;return appsRoot()+"/ONE_ALL";}
std::string trim(std::string s){auto a=s.find_first_not_of(" \t\r\n");if(a==std::string::npos)return {};auto b=s.find_last_not_of(" \t\r\n");return s.substr(a,b-a+1);}
}
namespace {
// Tổng quản: ghi lại mỗi lần app thoát (mã thoát hoặc tín hiệu) vào .guard/events.log để guard.sh phát hiện app lỗi/crash.
void recordAppExit(const oneall::LastLaunch& L,int status,long secs){
  if(L.id.empty())return;
  int code=0,sig=0;if(WIFEXITED(status))code=WEXITSTATUS(status);else if(WIFSIGNALED(status))sig=WTERMSIG(status);
  auto clean=[](std::string s){for(auto&c:s)if(c=='|'||c=='\n'||c=='\r'||c=='\t')c=' ';return s;};
  std::string dir=oneall::appHome()+"/.guard";mkdir(dir.c_str(),0755);
  std::ofstream f(dir+"/events.log",std::ios::app);if(!f)return;
  f<<std::time(nullptr)<<'|'<<clean(L.id)<<'|'<<clean(L.name)<<'|'<<code<<'|'<<sig<<'|'<<(secs<0?0:secs)<<'|'<<clean(L.path)<<'\n';
}
// Gọi scripts/power.sh (lệnh tắt/khởi động của máy). Trả về 0 nếu lệnh được chấp nhận.
int runPower(const char* mode){
  std::string script=oneall::appHome()+"/scripts/power.sh";
  pid_t pid=fork();if(pid<0)return 1;
  if(pid==0){execl("/bin/sh","sh",script.c_str(),mode,(char*)nullptr);_exit(127);}
  int st=0;while(waitpid(pid,&st,0)<0&&errno==EINTR){}
  return WIFEXITED(st)?WEXITSTATUS(st):1;
}
}
int main(int argc,char**argv){
  if(argc>1&&std::string(argv[1])=="--version"){std::cout<<"AThu - One All - v"<<ONEALL_VERSION<<"\n";return 0;}
  if(argc>1&&std::string(argv[1])=="--wifi-status")return oneall::wifiStatusMain();
  if(argc>4&&std::string(argv[1])=="--verify")return oneall::verifyMain(argv[2],argv[3],argv[4]);
  if(argc>1&&std::string(argv[1])=="--restore-all"){oneall::AppManager m;auto r=m.restoreAll();std::cout<<"Da khoi phuc "<<r.first<<" app; bo qua "<<r.second<<"\n";return r.second?3:0;}
  oneall::AppManager apps;oneall::SystemMonitor monitor;oneall::UI ui;
  if(!ui.open()){std::cerr<<"Không tạo được cửa sổ SDL2. Kiểm tra quyền truy cập màn hình và thư viện SDL2.\n";return 2;}
  while(ui.isOpen()){
    ui.draw(apps,monitor);
    if(ui.exitDue()){ui.close();break;}
    int power=ui.takePowerAction();
    if(power){
      ui.close();
      if(runPower(power==2?"reboot":"shutdown")==0)return 0;
      if(!ui.open())return 1;
      ui.showToast("Không tắt/khởi động được máy. Xem power.log",6000);
      continue;
    }
    pid_t child=ui.takeLaunchPid();
    if(child>0){
      // Thả framebuffer/font/renderer trong lúc app con chạy; One All không claim giải phóng toàn bộ RAM.
      const oneall::LastLaunch launched=oneall::lastLaunch();const std::time_t t0=std::time(nullptr);
      ui.close();int status=0;while(waitpid(child,&status,0)<0&&errno==EINTR){}
      recordAppExit(launched,status,(long)(std::time(nullptr)-t0));
      if(!ui.open())return 0;
      ui.guardRescanSoon();   // quét lại ngay: app vừa thoát có thể đã lỗi
      {   // v1.8.1: app lỗi -> chim AThu bay quanh ổ và nói lỗi (birdflight.hpp); thoát mã lỗi thường thì chỉ báo chữ như cũ
        const int code=WIFEXITED(status)?WEXITSTATUS(status):0,sig=WIFSIGNALED(status)?WTERMSIG(status):0;
        const long secs=(long)(std::time(nullptr)-t0);
        const oneall::ExitInfo ex=oneall::describeExit(launched.name,code,sig,secs);
        if(ex.alarming)ui.birdAlert("App lỗi: "+launched.name,ex.text+"\nTổng quản đang ghi báo cáo.",true);
        else if(!ex.text.empty())ui.showToast(ex.text+" Tổng quản đang ghi báo cáo.",6000);
      }
    }
    SDL_Delay(30);
  }
  return 0;
}
