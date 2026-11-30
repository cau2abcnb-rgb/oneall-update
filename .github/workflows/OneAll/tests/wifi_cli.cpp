// Bản CLI tối giản để kiểm thử readWifi() mà không cần SDL: g++ -Isrc tests/wifi_cli.cpp src/wifi.cpp
#include "wifi.hpp"
int main() { return oneall::wifiStatusMain(); }
