#include "common.hpp"
#include "ui.hpp"
#include "wifi.hpp"
#include <cstdlib>
#include <cerrno>
#include <iostream>
#include <filesystem>
#include <sys/wait.h>
#include <unistd.h>
namespace oneall {
int verifyMain(const std::string&,const std::string&,const std::string&);
std::string appsRoot(){const char*p=std::getenv("ONEALL_APPS_ROOT");return p&&*p?p:"/mnt/SDCARD/Apps";}
std::string appHome(){const char*p=std::getenv("ONEALL_HOME");if(p&&*p)return p;return appsRoot()+"/ONE_ALL";}
std::string trim(std::string s){auto a=s.find_first_not_of(" \t\r\n");if(a==std::string::npos)return {};auto b=s.find_last_not_of(" \t\r\n");return s.substr(a,b-a+1);}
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
    pid_t child=ui.takeLaunchPid();
    if(child>0){
      // Thả framebuffer/font/renderer trong lúc app con chạy; One All không claim giải phóng toàn bộ RAM.
      ui.close();int status=0;while(waitpid(child,&status,0)<0&&errno==EINTR){}
      if(!ui.open())return 0;
    }
    SDL_Delay(30);
  }
  return 0;
}
