// Native PC exercise for the same TU0 counter used by the Switch display callback.
#include "ghosts_frame_stats.h"
#include <cassert>
#include <cmath>

using namespace ghosts::perf;
int main() {
  Window w;
  assert(w.Read(0).fps == 0);
  w.Present(0);
  w.Present(0);
  w.Present(300000);
  w.Present(700000);
  w.Present(1100000);
  auto r = w.Read(1100000);
  assert(r.total == 4 && std::abs(r.fps - 30.0/11) < 1e-8);
  assert(std::abs(r.ms - 1100.0/3) < 1e-8);
  assert(w.Read(4100000).fps == 0);
  w.Present(4100000);
  assert(std::abs(w.Read(4100000).fps - 1.0/3) < 1e-8);
  for(unsigned i=1;i<=50;i++) w.Present(4100000 + i*20000);
  assert(w.Read(5100000).fps == 50 && w.Read(5100000).ms == 20);
  Timer t;
  assert(t.Take() < 0);
  t.AddMs(0.25);
  t.Add(1750);
  assert(t.Take() == 1 && t.Take() < 0);
  t.AddMs(-1);
  assert(t.Take() < 0);
}
