#include "app_manager.hpp"
#include <filesystem>
#include <fstream>
#include <regex>
#include <algorithm>
#include <set>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include <cstring>
#include <sstream>
#include <cctype>
#include <cstdlib>
namespace fs=std::filesystem;
namespace oneall {
namespace {
void putUtf8(std::string& o,unsigned cp){
  if(cp<0x80){o+=(char)cp;return;}
  if(cp<0x800){o+=(char)(0xC0|(cp>>6));o+=(char)(0x80|(cp&0x3F));return;}
  if(cp<0x10000){o+=(char)(0xE0|(cp>>12));o+=(char)(0x80|((cp>>6)&0x3F));o+=(char)(0x80|(cp&0x3F));return;}
  o+=(char)(0xF0|(cp>>18));o+=(char)(0x80|((cp>>12)&0x3F));o+=(char)(0x80|((cp>>6)&0x3F));o+=(char)(0x80|(cp&0x3F));
}
bool hex4(const std::string& s,size_t at,unsigned& v){
  if(at+4>s.size()){return false;}
  v=0;
  for(size_t k=0;k<4;k++){char h=s[at+k];v<<=4;if(h>='0'&&h<='9')v|=(unsigned)(h-'0');else if(h>='a'&&h<='f')v|=(unsigned)(h-'a'+10);else if(h>='A'&&h<='F')v|=(unsigned)(h-'A'+10);else return false;}
  return true;
}
// Giải mã chuỗi JSON: \n \t \r, \uXXXX (kể cả cặp surrogate) -> UTF-8; các escape khác bỏ dấu \ giữ ký tự.
std::string jsonUnescape(const std::string& s){
  std::string o;
  for(size_t i=0;i<s.size();i++){
    char c=s[i];if(c!='\\'||i+1>=s.size()){o+=c;continue;}
    char e=s[++i];
    switch(e){
      case 'n':o+='\n';break;case 't':o+='\t';break;case 'r':o+='\r';break;case 'b':case 'f':o+=' ';break;
      case 'u':{unsigned cp;if(!hex4(s,i+1,cp)){o+='u';break;}i+=4;
        if(cp>=0xD800&&cp<0xDC00&&i+6<s.size()&&s[i+1]=='\\'&&s[i+2]=='u'){unsigned lo;if(hex4(s,i+3,lo)&&lo>=0xDC00&&lo<0xE000){cp=0x10000+((cp-0xD800)<<10)+(lo-0xDC00);i+=6;}}
        putUtf8(o,cp);break;}
      default:o+=e;
    }
  }
  return o;
}
std::string readField(const std::string& j,const std::string& k){std::regex r("\\\""+k+"\\\"\\s*:\\s*\\\"((?:\\\\.|[^\\\"\\\\])*)\\\"");std::smatch m;if(!std::regex_search(j,m,r))return {};return jsonUnescape(m[1].str());}
bool inside(const fs::path& root,const fs::path& p){auto r=root.native(),v=p.native();return v==r||(v.size()>r.size()&&v.compare(0,r.size(),r)==0&&v[r.size()]=='/');}
bool isProtectedApp(const fs::path& d){return d.filename()=="ONE_ALL_RESTORE";}
std::string lowerAscii(std::string s){for(auto&c:s)c=(char)std::tolower((unsigned char)c);return s;}
std::string cleanField(std::string s){for(auto&c:s)if(c=='\t'||c=='\n'||c=='\r')c=' ';return s;}
// NextUI/MinUI: app là Tools/<máy>/X.pak (ONEALL_PAK_ROOT do launch.sh đặt). Rỗng nếu không phải NextUI/MinUI.
std::string pakRoot(){const char*p=std::getenv("ONEALL_PAK_ROOT");return p&&*p?std::string(p):std::string();}
// Thư mục app hợp lệ: nằm trong Apps/ (Stock, SpruceOS) hoặc trong Tools/<máy>/ (NextUI/MinUI).
bool insideAnyRoot(const fs::path& dir){std::error_code ec;if(inside(fs::weakly_canonical(appsRoot(),ec),dir))return true;std::string pr=pakRoot();if(!pr.empty()&&inside(fs::weakly_canonical(pr,ec),dir))return true;return false;}
bool isAarch64Elf(const fs::path& p){std::ifstream f(p,std::ios::binary);unsigned char b[20]{};f.read((char*)b,sizeof(b));if(f.gcount()<20||b[0]!=0x7f||b[1]!='E'||b[2]!='L'||b[3]!='F')return false;return b[18]==0xb7&&b[19]==0;}
}
// Danh sach app da an (ten thu muc), luu o One All/hidden_apps.txt.
// App tu cap nhat se ghi lai config.json; khi quet lai, One All an lai nhung app co trong danh sach nay.
std::string hiddenRegistryPath(){return appHome()+"/hidden_apps.txt";}
std::set<std::string> loadHiddenRegistry(){
  std::set<std::string> out;std::ifstream f(hiddenRegistryPath());std::string line;
  while(std::getline(f,line)){while(!line.empty()&&(line.back()=='\r'||line.back()==' '))line.pop_back();if(!line.empty())out.insert(line);}
  return out;
}
void saveHiddenRegistry(const std::set<std::string>&names){
  std::string tmp=hiddenRegistryPath()+".tmp";
  {std::ofstream f(tmp);for(const auto&n:names)f<<n<<"\n";}
  std::error_code ec;fs::rename(tmp,hiddenRegistryPath(),ec);
}
// An lai app trong danh sach neu app da duoc cap nhat va config.json xuat hien lai. Khong an app duoc bao ve.
void enforceHiddenRegistry(const fs::path& root,const std::map<std::string,Meta>&meta){
  for(const auto&name:loadHiddenRegistry()){
    fs::path dir=root/name;std::error_code ec;
    if(!fs::is_directory(dir,ec))continue;
    auto mi=meta.find(name);if(mi!=meta.end()&&mi->second.prot)continue;
    fs::path visible=dir/"config.json",hidden=dir/"config.json.oneall_hidden";
    if(!fs::exists(visible,ec))continue;
    if(fs::exists(hidden,ec)){
      fs::path bak=hidden;bak+=".bak";int k=1;
      while(fs::exists(bak,ec)){bak=hidden;bak+=".bak"+std::to_string(++k);}
      fs::rename(hidden,bak,ec);if(ec)continue;
    }
    fs::rename(visible,hidden,ec);
  }
}

std::vector<AppEntry> AppManager::scan()const{
  std::vector<AppEntry> out;auto meta=loadMeta();std::error_code ec;fs::path root=fs::weakly_canonical(appsRoot(),ec);if(ec||!fs::is_directory(root,ec))return out;fs::path self=fs::weakly_canonical(appHome(),ec);
  enforceHiddenRegistry(root,meta);   // app vua cap nhat xong thi an lai (giu trang thai an)
  for(const auto& e:fs::directory_iterator(root,fs::directory_options::skip_permission_denied,ec)){
    if(ec){ec.clear();continue;}if(!e.is_directory(ec))continue;fs::path dir=e.path();if(dir.filename().string().rfind(".",0)==0||isProtectedApp(dir))continue;
    fs::path c=dir/"config.json",h=dir/"config.json.oneall_hidden";bool hidden=false;if(!fs::exists(c)&&fs::exists(h)){c=h;hidden=true;}else if(!fs::exists(c))continue;
    fs::path canon=fs::weakly_canonical(dir,ec);if(ec||!inside(root,canon)||canon==self)continue;
    if(fs::file_size(c,ec)>1024*1024){ec.clear();continue;}ec.clear();std::ifstream f(c);std::string json((std::istreambuf_iterator<char>(f)),{});AppEntry a;a.id=dir.filename().string();a.name=readField(json,"label");if(a.name.empty())a.name=readField(json,"name");if(a.name.empty())a.name=readField(json,"title");if(a.name.empty())a.name=a.id;a.path=canon.string();a.configPath=c.string();a.hidden=hidden;a.iconPath=readField(json,"icon");a.iconSelPath=readField(json,"iconsel");std::string lp=readField(json,"launch");if(lp.empty())lp="launch.sh";a.launchPath=lp;a.origName=a.name;{auto mi=meta.find(a.id);if(mi!=meta.end()){a.fav=mi->second.fav;a.prot=mi->second.prot;a.group=mi->second.group;a.order=mi->second.order;if(!mi->second.alias.empty())a.name=mi->second.alias;}}out.push_back(std::move(a));
  }
  // NextUI/MinUI: app .pak có launch.sh (không có config.json) nằm trong Tools/<máy>/. Bỏ qua chính One All và thư mục ẩn.
  {std::string pr=pakRoot();std::error_code pe;
   if(!pr.empty()){fs::path proot=fs::weakly_canonical(pr,pe);
    if(!pe&&fs::is_directory(proot,pe)){
      for(const auto& e:fs::directory_iterator(proot,fs::directory_options::skip_permission_denied,pe)){
        if(pe){pe.clear();continue;}
        std::error_code de;if(!e.is_directory(de))continue;
        fs::path dir=e.path();std::string fn=dir.filename().string();
        if(fn.rfind(".",0)==0||fn.size()<=4||fn.compare(fn.size()-4,4,".pak")!=0)continue;
        if(fn=="OneAll.pak")continue;
        std::error_code le;if(!fs::is_regular_file(dir/"launch.sh",le))continue;
        std::error_code ce;fs::path canon=fs::weakly_canonical(dir,ce);if(ce||canon==self)continue;
        AppEntry a;a.id=fn;a.name=fn.substr(0,fn.size()-4);a.path=canon.string();a.configPath=std::string();a.launchPath="launch.sh";a.origName=a.name;
        std::error_code ie;if(fs::is_regular_file(dir/"icon.png",ie))a.iconPath="icon.png";
        {auto mi=meta.find(a.id);if(mi!=meta.end()){a.fav=mi->second.fav;a.prot=mi->second.prot;a.group=mi->second.group;a.order=mi->second.order;if(!mi->second.alias.empty())a.name=mi->second.alias;}}
        bool dup=false;for(const auto&x:out)if(x.id==a.id){dup=true;break;}
        if(!dup)out.push_back(std::move(a));
      }
    }}}
  std::sort(out.begin(),out.end(),[](const AppEntry&a,const AppEntry&b){if(a.fav!=b.fav)return a.fav;int oa=a.order>=0?a.order:1000000,ob=b.order>=0?b.order:1000000;if(oa!=ob)return oa<ob;std::string la=lowerAscii(a.name),lb=lowerAscii(b.name);if(la!=lb)return la<lb;return a.id<b.id;});return out;
}
bool AppManager::toggleHidden(const AppEntry&a,std::string&msg)const{
  std::error_code ec;fs::path root=fs::weakly_canonical(appsRoot(),ec),dir=fs::weakly_canonical(a.path,ec);if(ec||(!inside(root,dir)&&!insideAnyRoot(dir))||dir==fs::weakly_canonical(appHome(),ec)){msg="Từ chối: đường dẫn ngoài thư mục Apps hoặc là chính One All";return false;}
  fs::path visible=dir/"config.json",hidden=dir/"config.json.oneall_hidden";
  if(a.hidden){if(fs::exists(visible)){msg="Không khôi phục: config.json đã tồn tại, giữ nguyên cả hai file";return false;}fs::rename(hidden,visible,ec);if(ec){msg="Khôi phục thất bại: "+ec.message();return false;}
    {auto reg=loadHiddenRegistry();reg.erase(dir.filename().string());saveHiddenRegistry(reg);}
    msg="Đã khôi phục "+a.name;return true;}
  if(a.prot){msg="App được bảo vệ (menu X > Bảo vệ) nên không bị ẩn: "+a.name;return false;}
  if(!fs::exists(visible)){msg="Không tìm thấy config.json";return false;}
  // Con file ẩn cũ (còn sót lại khi app được cài/cập nhật lại) không được xóa: đổi tên thành .bak.N rồi mới ẩn.
  if(fs::exists(hidden)){
    fs::path bak=hidden;bak+=".bak";int k=1;
    while(fs::exists(bak)){bak=hidden;bak+=".bak"+std::to_string(++k);}
    fs::rename(hidden,bak,ec);if(ec){msg="Không dọn được file ẩn cũ: "+ec.message();return false;}
  }
  fs::rename(visible,hidden,ec);if(ec){msg="Ẩn thất bại: "+ec.message();return false;}
  {auto reg=loadHiddenRegistry();reg.insert(dir.filename().string());saveHiddenRegistry(reg);}
  msg="Đã ẩn khỏi launcher gốc: "+a.name;return true;
}
std::pair<int,int> AppManager::hideAll(){int changed=0,skipped=0;for(const auto&a:scan()){if(a.hidden)continue;std::string m;if(toggleHidden(a,m))++changed;else ++skipped;}return {changed,skipped};}
std::pair<int,int> AppManager::restoreAll(){int changed=0,skipped=0;for(const auto&a:scan()){if(!a.hidden)continue;std::string m;if(toggleHidden(a,m))++changed;else ++skipped;}return {changed,skipped};}
namespace { LastLaunch g_last; }
void setLastLaunch(const AppEntry& a){ g_last.id=a.id; g_last.name=a.alias.empty()?a.name:a.alias; g_last.path=a.path; }
const LastLaunch& lastLaunch(){ return g_last; }
pid_t AppManager::launch(const AppEntry&a,std::string&msg)const{
  std::error_code ec;fs::path root=fs::weakly_canonical(appsRoot(),ec),dir=fs::weakly_canonical(a.path,ec);if(ec||(!inside(root,dir)&&!insideAnyRoot(dir))||dir==fs::weakly_canonical(appHome(),ec)){msg="Đường dẫn ứng dụng không hợp lệ";return -1;}
  fs::path rel=a.launchPath;if(rel.empty()||rel.is_absolute()) {msg="Đường dẫn launch không hợp lệ";return -1;}for(const auto& part:rel)if(part=="..") {msg="Từ chối đường dẫn launch có ..";return -1;}
  fs::path script=fs::weakly_canonical(dir/rel,ec);if(ec||!inside(dir,script)||!fs::is_regular_file(script)){msg="Không tìm thấy launch script trong thư mục ứng dụng";return -1;}
  pid_t p=fork();if(p<0){msg="Không tạo được tiến trình ứng dụng";return -1;}if(p==0){setsid();if(chdir(dir.c_str())!=0)_exit(126);execl("/bin/sh","sh",script.c_str(),(char*)nullptr);_exit(127);}setLastLaunch(a);msg="Đã khởi chạy "+a.name;return p;
}
pid_t AppManager::launchBuiltin(const AppEntry&a,std::string&msg)const{
  std::error_code ec;fs::path root=fs::weakly_canonical(fs::path(appHome())/"Relax",ec),dir=fs::weakly_canonical(a.path,ec);if(ec||!inside(root,dir)||dir==root){msg="Đường dẫn ứng dụng không hợp lệ";return -1;}
  fs::path script=fs::weakly_canonical(dir/"launch.sh",ec);if(ec||!inside(dir,script)||!fs::is_regular_file(script)){msg="Không tìm thấy launch.sh trong thư mục Relax";return -1;}
  pid_t p=fork();if(p<0){msg="Không tạo được tiến trình ứng dụng";return -1;}if(p==0){setsid();if(chdir(dir.c_str())!=0)_exit(126);execl("/bin/sh","sh",script.c_str(),(char*)nullptr);_exit(127);}setLastLaunch(a);msg="Đã khởi chạy "+a.name;return p;
}
std::map<std::string,Meta> AppManager::loadMeta()const{
  std::map<std::string,Meta> m;std::ifstream f(appHome()+"/meta.tsv");std::string line;
  while(std::getline(f,line)){if(line.empty()||line[0]=='#')continue;std::vector<std::string> c;std::string cur;for(char ch:line){if(ch=='\t'){c.push_back(cur);cur.clear();}else cur.push_back(ch);}c.push_back(cur);if(c.size()<5||c[0].empty())continue;
    Meta x;x.fav=c[1]=="1";x.prot=c[2]=="1";x.group=c[3];try{x.order=c[4].empty()?-1:std::stoi(c[4]);}catch(...){x.order=-1;}if(c.size()>5)x.alias=c[5];m[c[0]]=x;}
  return m;
}
bool AppManager::updateMeta(const std::string&id,const std::function<void(Meta&)>&fn)const{
  if(id.empty()||id.find('\t')!=std::string::npos){return false;}
  auto m=loadMeta();
  Meta&x=m[id];
  fn(x);
  x.group=cleanField(x.group);
  x.alias=cleanField(x.alias);
  if(!x.fav&&!x.prot&&x.group.empty()&&x.alias.empty()&&x.order<0){
    m.erase(id);
  }
  std::string path=appHome()+"/meta.tsv",tmp=path+".tmp";{std::ofstream o(tmp,std::ios::trunc);if(!o)return false;o<<"# One All: id\tyêu thích\tbảo vệ\tnhóm\tthứ tự\ttên hiển thị\n";for(const auto&kv:m)o<<kv.first<<'\t'<<(kv.second.fav?1:0)<<'\t'<<(kv.second.prot?1:0)<<'\t'<<kv.second.group<<'\t'<<(kv.second.order>=0?std::to_string(kv.second.order):std::string())<<'\t'<<kv.second.alias<<'\n';o.close();if(!o)return false;}
  std::error_code ec;fs::rename(tmp,path,ec);return !ec;
}
bool AppManager::moveApp(const std::vector<AppEntry>&all,const std::string&id,int delta)const{
  int idx=-1;for(size_t i=0;i<all.size();++i)if(all[i].id==id)idx=(int)i;if(idx<0)return false;int j=idx+delta;if(j<0||j>=(int)all.size())return false;if(all[idx].fav!=all[j].fav)return false;
  std::vector<std::string> ids;for(const auto&a:all)ids.push_back(a.id);std::swap(ids[idx],ids[j]);
  auto m=loadMeta();for(size_t i=0;i<ids.size();++i)m[ids[i]].order=(int)i;
  std::string path=appHome()+"/meta.tsv",tmp=path+".tmp";{std::ofstream o(tmp,std::ios::trunc);if(!o)return false;o<<"# One All: id\tyêu thích\tbảo vệ\tnhóm\tthứ tự\ttên hiển thị\n";for(const auto&kv:m)o<<kv.first<<'\t'<<(kv.second.fav?1:0)<<'\t'<<(kv.second.prot?1:0)<<'\t'<<kv.second.group<<'\t'<<(kv.second.order>=0?std::to_string(kv.second.order):std::string())<<'\t'<<kv.second.alias<<'\n';o.close();if(!o)return false;}
  std::error_code ec;fs::rename(tmp,path,ec);return !ec;
}
std::vector<std::string> AppManager::diagnose(const AppEntry&a)const{
  std::vector<std::string> out;out.push_back("Kiểm tra tĩnh — không chạy thử app và không xác nhận được lỗi runtime.");std::error_code ec;fs::path dir=fs::weakly_canonical(a.path,ec);if(ec||!insideAnyRoot(dir)){out.push_back("LỖI: đường dẫn app ngoài Apps hoặc không truy cập được.");out.push_back("Sửa được tự động: KHÔNG; cần kiểm tra đường dẫn/quyền.");return out;}
  out.push_back("App: "+a.name);out.push_back(std::string("Launcher config: ")+(fs::exists(dir/"config.json")?"config.json":(fs::exists(dir/"config.json.oneall_hidden")?"config.json.oneall_hidden":"không có (app .pak của NextUI/MinUI)")));fs::path rel=a.launchPath;fs::path launch=fs::weakly_canonical(dir/rel,ec);
  if(ec||rel.empty()||rel.is_absolute()||!inside(dir,launch)){out.push_back("LỖI: launch path rỗng, symlink hoặc nằm ngoài app; đã từ chối đọc.");out.push_back("Sửa tự động: KHÔNG; cần kiểm tra cấu hình thủ công.");return out;}
  if(!fs::exists(launch)){out.push_back("LỖI: thiếu file "+a.launchPath);out.push_back("Sửa được tự động: KHÔNG thể tạo launcher đúng nếu không biết lệnh/core cần chạy.");return out;}
  if(!fs::is_regular_file(launch)){out.push_back("LỖI: launch path không phải file thường.");out.push_back("Sửa được tự động: KHÔNG; không thay thế file app.");return out;}auto size=fs::file_size(launch,ec);if(ec||size>2*1024*1024){out.push_back("Không phân tích launcher: file lớn hơn 2 MiB hoặc không đọc được.");out.push_back("Tự sửa: KHÔNG thực hiện.");return out;}
  std::ifstream f(launch,std::ios::binary);std::string content((std::istreambuf_iterator<char>(f)),{});bool crlf=content.find("\r\n")!=std::string::npos;struct stat st{};bool executable=stat(launch.c_str(),&st)==0&&(st.st_mode&0111);bool elf=content.size()>=20&&content[0]==0x7f&&content[1]=='E'&&content[2]=='L'&&content[3]=='F';
  out.push_back(std::string("Launcher: ")+(elf?"ELF binary":"text/script")+", "+std::to_string(content.size())+" bytes");
  if(elf)out.push_back(std::string("Kiến trúc ELF: ")+(isAarch64Elf(launch)?"AArch64":"không nhận dạng là AArch64 (cần kiểm tra trên thiết bị)"));
  if(crlf)out.push_back("CẢNH BÁO: phát hiện CRLF; có thể làm hỏng shebang hoặc lệnh shell.");else out.push_back("Dòng CRLF: không phát hiện trong launcher.");
  out.push_back(std::string("Quyền thực thi: ")+(executable?"có":"thiếu (app MainUI có thể không gọi được trực tiếp)"));
  if(crlf||!executable)out.push_back("Sửa được một phần: CÓ — có thể chuẩn hóa CRLF và thêm bit execute sau khi sao lưu.");else out.push_back("Sửa tự động: chưa thấy lỗi tĩnh trong các mục đã kiểm tra; không đồng nghĩa app chắc chắn chạy đúng.");
  out.push_back("Không kiểm tra/tải BIOS, thư viện .so, ROM, mạng hoặc tương thích core.");return out;
}
bool AppManager::repairSafe(const AppEntry&a,std::string&msg)const{
  std::error_code ec;fs::path root=fs::weakly_canonical(appsRoot(),ec),dir=fs::weakly_canonical(a.path,ec),launch=fs::weakly_canonical(dir/a.launchPath,ec);
  if(ec||(!inside(root,dir)&&!insideAnyRoot(dir))||!inside(dir,launch)||!fs::is_regular_file(launch)||launch.extension()!=".sh"){msg="Chỉ tự sửa file .sh thường nằm trong thư mục app; trường hợp này không đủ điều kiện.";return false;}auto size=fs::file_size(launch,ec);if(ec||size>2*1024*1024){msg="Launcher không đọc được hoặc lớn hơn 2 MiB; không sửa.";return false;}
  fs::path backup=launch;backup+=".oneall.bak";if(fs::exists(backup)){msg="Đã có backup .oneall.bak; không ghi đè. Hãy kiểm tra backup trước.";return false;}
  fs::copy_file(launch,backup,fs::copy_options::none,ec);if(ec){msg="Không tạo được backup: "+ec.message();return false;}
  std::ifstream f(launch,std::ios::binary);std::string data((std::istreambuf_iterator<char>(f)),{});if(!f.eof()&&f.fail()){msg="Không đọc được launcher; backup đã giữ tại "+backup.string();return false;}
  std::string fixed;fixed.reserve(data.size());for(size_t i=0;i<data.size();++i){if(data[i]=='\r'&&i+1<data.size()&&data[i+1]=='\n')continue;fixed.push_back(data[i]);}
  fs::path tmp=launch;tmp+=".oneall.tmp";{std::ofstream o(tmp,std::ios::binary|std::ios::trunc);o.write(fixed.data(),(std::streamsize)fixed.size());o.close();if(!o){fs::remove(tmp,ec);msg="Không ghi được bản tạm; backup đã giữ.";return false;}}
  struct stat st{};mode_t mode=0755;if(stat(launch.c_str(),&st)==0)mode=st.st_mode|0111;if(chmod(tmp.c_str(),mode)!=0){fs::remove(tmp,ec);msg="Không cấp được quyền thực thi; bản gốc chưa bị thay, backup vẫn được giữ.";return false;}fs::rename(tmp,launch,ec);if(ec){fs::remove(tmp);msg="Không thay được launcher: "+ec.message()+"; backup đã giữ.";return false;}
  msg="Đã chuẩn hóa CRLF/cấp quyền cho launcher. Backup: "+backup.string()+". Cần thử app để xác nhận runtime.";return true;
}
}
