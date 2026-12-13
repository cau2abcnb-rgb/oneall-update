// Đọc icon.png cho chimbay, dùng lại bộ giải PNG của One All (src/pngdec.cpp).
#include <cstdlib>
#include <cstring>
#include "../src/pngdec.hpp"
extern "C" int chim_load_png(const char *path, uint8_t **rgba, int *w, int *h) {
  oneall::Image im; std::string err;
  if (!oneall::loadPngFile(path, im, err) || im.w < 8 || im.h < 8) return 0;
  *rgba = static_cast<uint8_t *>(std::malloc(im.rgba.size()));
  if (!*rgba) return 0;
  std::memcpy(*rgba, im.rgba.data(), im.rgba.size()); *w = im.w; *h = im.h; return 1;
}
