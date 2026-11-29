#include "system_monitor.hpp"
#include <filesystem>
#include <fstream>
#include <sstream>
#include <ctime>
#include <iomanip>
#include <sys/statvfs.h>
#include <ifaddrs.h>
#include <arpa/inet.h>
#include <net/if.h>
#include <cstring>
namespace fs=std::filesystem;
namespace oneall {
namespace {
std::string readLine(const fs::path& p){std::ifstream f(p);std::string s;std::getline(f,s);return trim(s);}
std::uint64_t number(const std::string& s){try{return std::stoull(s);}catch(...){return 0;}}
}
SystemSnapshot SystemMonitor::snapshot()const{
  SystemSnapshot s;
  {std::ifstream f("/proc/meminfo");std::string key,unit;std::uint64_t value;while(f>>key>>value>>unit){if(key=="MemTotal:")s.memTotalKb=value;else if(key=="MemAvailable:")s.memAvailableKb=value;}}
  if(!s.memAvailableKb){std::uint64_t free=0,cached=0,buffers=0;std::ifstream f("/proc/meminfo");std::string key,unit;std::uint64_t value;while(f>>key>>value>>unit){if(key=="MemFree:")free=value;else if(key=="Cached:")cached=value;else if(key=="Buffers:")buffers=value;}s.memAvailableKb=free+cached+buffers;}
  std::error_code ec;
  for(const auto& e:fs::directory_iterator("/sys/class/thermal",fs::directory_options::skip_permission_denied,ec)){
    std::string v=readLine(e.path()/"temp");if(v.empty())continue;try{double t=std::stod(v);if(t>1000)t/=1000.0;if(t>-20&&t<150){if(!s.temperatureAvailable||t>s.temperatureC){s.temperatureC=t;s.temperatureAvailable=true;}}}catch(...){}
  }
  if(!s.temperatureAvailable){ec.clear();for(const auto& e:fs::directory_iterator("/sys/class/hwmon",fs::directory_options::skip_permission_denied,ec)){for(const auto& f:fs::directory_iterator(e.path(),fs::directory_options::skip_permission_denied,ec)){auto n=f.path().filename().string();if(n.rfind("temp",0)!=0||n.find("_input")==std::string::npos)continue;try{double t=std::stod(readLine(f.path()))/1000.0;if(t>-20&&t<150){s.temperatureC=t;s.temperatureAvailable=true;break;}}catch(...){}}if(s.temperatureAvailable)break;}}
  struct statvfs st{};if(statvfs("/mnt/SDCARD",&st)==0){s.storageTotalBytes=(std::uint64_t)st.f_blocks*st.f_frsize;s.storageAvailableBytes=(std::uint64_t)st.f_bavail*st.f_frsize;s.storageAvailable=true;s.storagePath="/mnt/SDCARD";}else if(statvfs("/",&st)==0){s.storageTotalBytes=(std::uint64_t)st.f_blocks*st.f_frsize;s.storageAvailableBytes=(std::uint64_t)st.f_bavail*st.f_frsize;s.storageAvailable=true;s.storagePath="/ (fallback)";}
  fs::path z="/sys/block/zram0";if(fs::exists(z)){s.zramAvailable=true;s.zramDiskBytes=number(readLine(z/"disksize"));std::ifstream f(z/"mm_stat");f>>s.zramOriginalBytes>>s.zramCompressedBytes>>s.zramUsedBytes;}
  {std::ifstream f("/proc/swaps");std::string line;std::getline(f,line);while(std::getline(f,line)){if(trim(line).empty())continue;s.swapActive=true;std::istringstream is(line);std::string name,type;std::uint64_t sz=0,used=0;is>>name>>type>>sz>>used;s.swapTotalKb+=sz;s.swapUsedKb+=used;if(s.swapFile.empty()){s.swapFile=name;s.swapBackend=name.find("zram")!=std::string::npos?"ZRAM":(name.find("UDISK")!=std::string::npos?"eMMC":(name.find("SDCARD")!=std::string::npos?"Thẻ SD":"Khác"));}}}
  {std::error_code e2;for(const auto& e:fs::directory_iterator("/sys/class/power_supply",fs::directory_options::skip_permission_denied,e2)){
    std::string type=readLine(e.path()/"type"),name=e.path().filename().string();
    if(type!="Battery"&&name.find("bat")==std::string::npos&&name.find("BAT")==std::string::npos&&name.find("axp")==std::string::npos)continue;
    std::string cap=readLine(e.path()/"capacity");if(cap.empty())continue;try{int v=std::stoi(cap);if(v>=0&&v<=100){s.batteryPct=v;s.batteryStatus=readLine(e.path()/"status");break;}}catch(...){}}}
  {std::string iface;std::error_code e3;for(const auto& e:fs::directory_iterator("/sys/class/net",fs::directory_options::skip_permission_denied,e3)){std::string n=e.path().filename().string();if(fs::exists(e.path()/"wireless",e3)||n.rfind("wlan",0)==0){iface=n;break;}}
    if(!iface.empty()){s.wifiIface=iface;s.wifiUp=readLine(fs::path("/sys/class/net")/iface/"operstate")=="up";
      struct ifaddrs*ifa=nullptr;if(getifaddrs(&ifa)==0){for(auto*p=ifa;p;p=p->ifa_next){if(!p->ifa_addr||p->ifa_addr->sa_family!=AF_INET||iface!=p->ifa_name)continue;char buf[INET_ADDRSTRLEN]{};inet_ntop(AF_INET,&((sockaddr_in*)p->ifa_addr)->sin_addr,buf,sizeof(buf));s.wifiIp=buf;break;}freeifaddrs(ifa);}
      std::ifstream w("/proc/net/wireless");std::string line;while(std::getline(w,line)){auto c=line.find(iface+":");if(c==std::string::npos)continue;std::istringstream is(line.substr(c+iface.size()+1));std::string st;double link=0,lvl=0;is>>st>>link>>lvl;s.wifiDbm=(int)lvl;if(s.wifiDbm>0)s.wifiDbm-=256;break;}}}
  s.governor=readLine("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor");
  std::time_t now=std::time(nullptr);std::tm tm{};localtime_r(&now,&tm);char buf[16]{};std::strftime(buf,sizeof(buf),"%H:%M",&tm);s.timeText=buf;
  return s;
}
std::string SystemMonitor::formatBytes(std::uint64_t b){std::ostringstream o;double n=(double)b;const char*u[]={"B","KiB","MiB","GiB","TiB"};int i=0;while(n>=1024&&i<4){n/=1024;++i;}o<<std::fixed<<std::setprecision(i?1:0)<<n<<" "<<u[i];return o.str();}
std::string SystemMonitor::formatMiB(std::uint64_t b){std::ostringstream o;o<<std::fixed<<std::setprecision(0)<<(double)b/(1024.0*1024.0)<<" MiB";return o.str();}
}
