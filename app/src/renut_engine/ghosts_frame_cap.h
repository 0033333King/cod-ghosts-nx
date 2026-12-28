#pragma once
#include <cstdint>
#include <string_view>

namespace ghosts {
constexpr int kGameCap = -2;
constexpr bool MenuCap(int value) {
  return value == kGameCap || value == 0 || (value >= 30 && value <= 60 && value % 5 == 0);
}
constexpr int ParseCap(std::string_view text) {
  if (text == "Off") return 0;
  if (text.size() == 2 && text[0] >= '3' && text[0] <= '6' && text[1] >= '0' && text[1] <= '9') {
    const int value = (text[0]-'0')*10 + text[1]-'0';
    if (MenuCap(value)) return value;
  }
  return kGameCap;
}
constexpr int EffectiveCap(int selected, uint32_t interval) {
  if (selected != kGameCap) return selected;
  // TU0 at 82529194/825291C8 selects one refresh. The Switch grid is 60 Hz.
  switch (interval) {
    case 0x80000000u: return 0;
    case 2: return 30;
    case 4: return 20;
    case 8: return 15;
    default: return 60;
  }
}
} // namespace ghosts
