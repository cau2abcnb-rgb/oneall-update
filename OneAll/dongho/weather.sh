#!/bin/sh
# Lấy dự báo từ Open-Meteo mỗi 30 phút -> weather.json. Đổi địa điểm: tạo ../weather.conf (LAT=, LON=, NAME=).
cd "$(dirname "$0")" || exit 0
p=/tmp/oneall_weather.pid
[ -f $p ] && kill -0 "$(cat $p)" 2>/dev/null && exit 0
echo $$ > $p
while [ ! -f off ]; do
  LAT=21.03; LON=105.85; NAME="Hà Nội"; c=../weather.conf
  sum=$(cksum $c 2>/dev/null); rm -f weather.now
  if grep -q '^AUTO=1' $c 2>/dev/null; then       # đoán vị trí theo địa chỉ mạng (cấp thành phố)
    g=https://ipwho.is/
    r=$(curl -fsS --max-time 20 $g 2>/dev/null || curl -fsS --max-time 20 --cacert ../assets/cacert.pem $g 2>/dev/null)
    a=$(echo "$r" | sed -n 's/.*"latitude": *\([0-9.-]*\).*/\1/p'); b=$(echo "$r" | sed -n 's/.*"longitude": *\([0-9.-]*\).*/\1/p')
    n=$(echo "$r" | sed -n 's/.*"city": *"\([^"]*\)".*/\1/p')
    if [ -z "$a" ] || [ -z "$b" ]; then sleep 60; continue; fi
    LAT=$a; LON=$b; NAME="${n:-Vị trí} (theo mạng)"
  elif [ -f $c ]; then
    a=$(sed -n 's/^LAT=//p' $c | tr -cd '0-9.-'); b=$(sed -n 's/^LON=//p' $c | tr -cd '0-9.-'); n=$(sed -n 's/^NAME=//p' $c | tr -d '\r')
    [ -n "$a" ] && [ -n "$b" ] && LAT=$a && LON=$b && NAME=${n:-$NAME}
  fi
  u="https://api.open-meteo.com/v1/forecast?latitude=$LAT&longitude=$LON&current=temperature_2m,weather_code,relative_humidity_2m,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset&timezone=auto&forecast_days=3"
  if curl -fsS --max-time 30 -o weather.tmp "$u" 2>weather.log || curl -fsS --max-time 30 --cacert ../assets/cacert.pem -o weather.tmp "$u" 2>>weather.log || wget -q -T 30 -O weather.tmp "$u" 2>>weather.log; then
    echo "$NAME" > weather.place; mv -f weather.tmp weather.json; wait=1800
  else wait=120; fi
  # chờ 30 phút (lỗi: 2 phút), đổi khu vực trong Cài đặt thì tải lại ngay
  # tính theo đồng hồ thật: máy ngủ dậy quá hạn thì tải lại trong khoảng 10 giây
  t0=$(date +%s); while [ $(($(date +%s) - t0)) -lt $wait ] && [ "$(cksum $c 2>/dev/null)" = "$sum" ] && [ ! -f weather.now ]; do sleep 10; done
done
