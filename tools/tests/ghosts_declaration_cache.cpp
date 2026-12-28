#include "../../app/src/ghosts_declaration_cache.h"
#include <cassert>
#include <cstdint>

int main() {
  ghosts::ReadableDeclarations cache{};
  int heap = 1, other = 2, reads = 0;
  uint64_t generation = 1;
  bool mapped = true;
  auto epoch = [&] { return generation; };
  auto check = [&] { ++reads; return mapped; };
  auto probe = [&](const int* owner, uint32_t first, uint32_t last) {
    return cache.Contains(owner, first, last, epoch, check);
  };
  assert(!probe(nullptr, 0, 100) && !probe(&heap, 10, 9) && !reads);
  assert(probe(&heap, 4008, 4059) && probe(&heap, 4008, 4095) && reads == 2);
  for (int i = 0; i != 20000; ++i) {
    assert(probe(&heap, 4008, 4059) && probe(&heap, 4008, 4095));
  }
  assert(reads == 2);
  mapped = false;
  assert(!probe(&heap, 4008, 4096) && !probe(&other, 4008, 4095) && reads == 4);
  generation += 2;
  assert(!probe(&heap, 4008, 4059) && reads == 5);
  mapped = true;
  assert(probe(&heap, 4008, 4095) && reads == 6);
  assert(cache.Contains(&heap, 8200, 8400, epoch, [&] { ++generation; return true; }));
  mapped = false;
  assert(!probe(&heap, 8200, 8400) && !probe(&heap, 4008, 4095) && reads == 8);
}
