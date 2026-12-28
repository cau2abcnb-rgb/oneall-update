// Công cụ thử cho bộ giải PNG: png_cli <file.png> [maxBox]  -> in "w h" rồi RGBA thô ra stdout.
// Nếu có maxBox thì thu nhỏ bằng fitBox trước khi in.
#include "../src/pngdec.hpp"
#include <cstdio>
#include <cstdlib>
int main(int argc, char** argv) {
  if (argc < 2) return 2;
  oneall::Image im; std::string err;
  if (!oneall::loadPngFile(argv[1], im, err)) { std::fprintf(stderr, "ERR %s\n", err.c_str()); return 1; }
  if (argc > 2) im = oneall::fitBox(im, std::atoi(argv[2]), std::atoi(argv[2]));
  std::printf("%d %d\n", im.w, im.h);
  std::fwrite(im.rgba.data(), 1, im.rgba.size(), stdout);
  return 0;
}
