#pragma once
#include <atomic>
#include <chrono>
#include <cstdint>
#include <mutex>

// RU TU0. Count successful guest scan-outs, never applet/menu refreshes,
// generated frames, failed acquisitions or simple acknowledgements.
namespace ghosts::perf {
using Clock = std::chrono::steady_clock;
inline uint64_t NowUs() {
  return uint64_t(std::chrono::duration_cast<std::chrono::microseconds>(
      Clock::now().time_since_epoch()).count());
}

struct Rate {
  uint64_t total = 0;
  double fps = 0, ms = 0;
};
struct Window {
  uint64_t first = 0, last = 0, period = 0, count = 0;
  Rate result{};
  void Present(uint64_t now) {
    if (result.total && now <= last) return;
    if (!result.total++) {
      first = last = now;
      return;
    }
    period = now - last;
    last = now;
    ++count;
    if (now - first >= 1000000) {
      result.ms = double(now - first) / (1000.0 * count);
      result.fps = 1000.0 / result.ms;
      count = 0;
      first = now;
    }
  }
  Rate Read(uint64_t now) const {
    // Mark an inactive window as stale. Do not retain an old menu rate at a stall.
    if (!result.total || now < last || (now - last > 2000000 && now - last > 2 * period))
      return {result.total, 0, 0};
    return result;
  }
};

inline Window window;
inline std::mutex lock;
inline void Presented() {
  std::lock_guard guard(lock);
  window.Present(NowUs());
}
inline Rate Read() {
  std::lock_guard guard(lock);
  return window.Read(NowUs());
}

// Intervals may overlap across threads. Never add these to obtain wall time.
struct Timer {
  // One exchange captures a consistent sample count and sum across threads.
  static constexpr uint64_t unit = uint64_t(1) << 40;
  std::atomic<uint64_t> packed{0};
  void Add(uint64_t value) {
    if (value < 60000000) packed.fetch_add(unit + value, std::memory_order_relaxed);
  }
  void AddMs(double ms) {
    if (ms >= 0.0 && ms < 60000.0) Add(uint64_t(ms * 1000.0 + 0.5));
  }
  double Take() {
    const uint64_t value = packed.exchange(0, std::memory_order_relaxed);
    const uint64_t n = value / unit;
    return n ? double(value % unit) / (1000.0 * n) : -1;
  }
};
inline Timer render_busy, gpu_elapsed, acquire, present_wait, queue_drain;
}  // namespace ghosts::perf
