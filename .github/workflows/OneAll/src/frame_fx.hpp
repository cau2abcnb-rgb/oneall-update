#pragma once
// One All - Hiệu ứng viền sáng quanh khung giao diện (v1.2.7).
// Vẽ ra NGOÀI khung chính, nên không đè lên nội dung.
#include <SDL.h>
#include <cstdint>

// Tên các chế độ. Chỉ số 0 là tắt.
inline const char* const kFrameFxNames[9] = {"Tắt", "Vòng sáng", "Lửa cháy", "Băng", "Nước", "Nhấp nháy", "Đuổi theo", "Thở", "Tia điện"};
constexpr int kFrameFxCount = 9;

namespace oneall::fx {
// mode: 0 tắt, 1 vòng sáng, 2 lửa, 3 băng, 4 nước, 5 nhấp nháy, 6 đuổi theo, 7 thở, 8 tia điện. t: SDL_GetTicks(). frame: khung chính.
void drawFrameFx(SDL_Renderer* r, SDL_Rect frame, int mode, uint32_t ticks, SDL_Color accent);
}
