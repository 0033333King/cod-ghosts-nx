#include "renut_engine/ghosts_frame_cap.h"
#include <cassert>
#include <string>

int main() {
  using namespace ghosts;
  for (int fps = 30; fps <= 60; fps += 5) {
    assert(ParseCap(std::to_string(fps)) == fps);
    assert(EffectiveCap(fps, 2) == fps);
  }
  static_assert(EffectiveCap(ParseCap("Game"), 1) == 60);
  static_assert(EffectiveCap(ParseCap("Game"), 2) == 30);
  static_assert(EffectiveCap(ParseCap("Off"), 1) == 0);
  static_assert(EffectiveCap(kGameCap, 0x80000000u) == 0);
  static_assert(!MenuCap(-1) && !MenuCap(34) && !MenuCap(65));
  static_assert(ParseCap("3x") == kGameCap && ParseCap("61") == kGameCap);
}
