#include "motion_features.h"
#include <cassert>
#include <cstdio>

bool close(float actual, float expected, float tolerance = 0.02f) {
  return std::fabs(actual - expected) < tolerance;
}

int main() {
  MotionFeatures motion;
  MotionSample sample;
  for (uint32_t t = 0; t <= 1000; t += 20) {
    sample = motion.update(t, 0, 0, kGravity);
  }
  assert(close(sample.magnitude, kGravity));
  assert(close(sample.normDeviation, 0));
  assert(close(sample.changeRate, 0));
  assert(close(sample.windowPeak, kGravity));
  assert(close(sample.windowRms, 0));
  assert(sample.windowValid && sample.still && !sample.impactCandidate);

  motion.reset();
  for (uint32_t t = 0; t <= 1000; t += 20) sample = motion.update(t, 0, 0, 0);
  assert(sample.windowValid && !sample.still); // Free fall is not rest.

  motion.reset();
  for (uint32_t t = 0; t <= 1000; t += 20) {
    sample = motion.update(t, (t / 20) % 2 ? kGravity : -kGravity, 0, 0);
  }
  assert(close(sample.normDeviation, 0));
  assert(sample.windowRms > 9 && !sample.still);
  assert(sample.changeRate > 900); // Rotation changes sensor axes even at constant norm.

  motion.reset();
  for (uint32_t t = 0; t <= 1000; t += 20) {
    sample = motion.update(t, 0, 0, t == 500 ? 4 * kGravity : kGravity);
    if (t == 500) assert(sample.impactCandidate);
  }
  assert(close(sample.windowPeak, 4 * kGravity));
  assert(!sample.still && !sample.impactCandidate);
  assert(!motion.update(1020, 0, 0, 2 * kGravity).impactCandidate);

  sample = motion.update(1300, 0, 0, kGravity);
  assert(!sample.windowValid && !sample.still && sample.changeRate == 0);
  motion.reset();
  for (uint32_t t = 0; t <= 1000; t += 100) sample = motion.update(t, 0, 0, kGravity);
  assert(!sample.windowValid && !sample.still); // Too few samples for a rest decision.

  motion.reset();
  motion.update(UINT32_MAX - 10, kGravity, 0, 0);
  sample = motion.update(9, 0, kGravity, 0);
  assert(close(sample.changeRate, std::sqrt(2.0f) * kGravity / 0.020f));
  sample = motion.update(9, 0, kGravity, 0);
  assert(sample.changeRate == 0); // No division by zero at a duplicate timestamp.
  std::puts("motion features: all checks passed");
}
