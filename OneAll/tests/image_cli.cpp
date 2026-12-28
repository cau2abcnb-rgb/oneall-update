// Công cụ thử cho ảnh nền và icon (v1.3.0). Dùng bởi tests/image_test.py.
//   image_cli jpeg  <file.jpg> <W> <H>      -> giải JPEG rồi phủ kín W x H (in "w h" + RGBA thô)
//   image_cli bg    <file>     <W> <H>      -> loadBackgroundFile (JPG hoặc PNG), như lúc đặt ảnh nền
//   image_cli icon  <file.png> <style> <box> -> makeIconImage (như lúc vẽ icon), in "w h" + RGBA thô
// Lỗi: in thông báo ra stderr và thoát mã 1.
#include "../src/iconstyle.hpp"
#include "../src/imagefile.hpp"
#include "../src/jpegdec.hpp"
#include "../src/pngdec.hpp"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
using namespace oneall;
static int emit(const Image& im) {
  std::printf("%d %d\n", im.w, im.h);
  std::fwrite(im.rgba.data(), 1, im.rgba.size(), stdout);
  return 0;
}
int main(int argc, char** argv) {
  if (argc < 4) { std::fprintf(stderr, "cách dùng: image_cli jpeg|bg|icon ...\n"); return 2; }
  std::string mode = argv[1];
  if (mode == "jpeg" || mode == "bg") {
    if (argc < 5) return 2;
    int W = std::atoi(argv[3]), H = std::atoi(argv[4]);
    Image out; std::string err;
    if (mode == "jpeg") {
      std::ifstream f(argv[2], std::ios::binary);
      std::vector<std::uint8_t> data((std::istreambuf_iterator<char>(f)), {});
      if (!decodeJpegCover(data, W, H, out, err)) { std::fprintf(stderr, "ERR %s\n", err.c_str()); return 1; }
    } else {
      if (!loadBackgroundFile(argv[2], W, H, out, err)) { std::fprintf(stderr, "ERR %s\n", err.c_str()); return 1; }
    }
    return emit(out);
  }
  if (mode == "icon") {
    if (argc < 5) return 2;
    Image raw; std::string err;
    if (!loadPngFile(argv[2], raw, err)) { std::fprintf(stderr, "ERR %s\n", err.c_str()); return 1; }
    return emit(makeIconImage(raw, std::atoi(argv[3]), std::atoi(argv[4])));
  }
  return 2;
}
