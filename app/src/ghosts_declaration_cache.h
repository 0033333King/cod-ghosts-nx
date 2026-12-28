#pragma once
#include <cstdint>

namespace ghosts {
// Only a positive answer for the requested interval can be reused. Do not
// remember bytes, element counts or failed lookups. The heap raises the
// generation before and after a protection change (rex/system/xmemory.h).
struct ReadableDeclarations {
  struct Entry {
    const void* owner;
    uint64_t generation;
    uint32_t first;
    uint32_t last;
  };
  Entry entries[32]{};

  template<class Epoch, class Check>
  bool Contains(const void* owner, uint32_t first, uint32_t last, Epoch epoch, Check check) {
    if (!owner || last < first) return false;
    const auto version = epoch();
    auto& e = entries[((first >> 4) ^ (first >> 12)) & 31];
    if (e.owner == owner && e.first == first && e.last >= last && e.generation == version)
      return true;
    if (!check()) return false;
    if (epoch() == version) e = {owner, version, first, last};
    return true;
  }
};
}  // namespace ghosts
