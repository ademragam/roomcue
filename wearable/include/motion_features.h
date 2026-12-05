#pragma once

#include <cmath>
#include <cstdint>

constexpr float kGravity = 9.80665f;
// shortcut: thresholds are provisional for wrist data, tune against labelled recordings.
constexpr float kImpactThreshold = 3.0f * kGravity;
constexpr float kStillnessRmsThreshold = 0.15f;
constexpr float kRestGravityTolerance = 0.1f * kGravity;

struct MotionSample {
  float magnitude = 0;
  float normDeviation = 0;
  float changeRate = 0;
  float windowPeak = 0;
  float windowRms = 0;
  bool windowValid = false;
  bool still = false;
  bool impactCandidate = false;
};

class MotionFeatures {
 public:
  void reset() { *this = MotionFeatures(); }

  MotionSample update(uint32_t timeMs, float x, float y, float z) {
    const uint32_t elapsed = timeMs - previousTime_;
    if (havePrevious_ && elapsed > 100) reset();
    MotionSample sample;
    sample.magnitude = std::sqrt(x * x + y * y + z * z);
    sample.normDeviation = std::fabs(sample.magnitude - kGravity);
    sample.impactCandidate = sample.magnitude >= kImpactThreshold;
    if (havePrevious_ && elapsed != 0) {
      const float dx = x - previous_[0];
      const float dy = y - previous_[1];
      const float dz = z - previous_[2];
      sample.changeRate = std::sqrt(dx * dx + dy * dy + dz * dz) * 1000.0f / elapsed;
    }
    previous_[0] = x;
    previous_[1] = y;
    previous_[2] = z;
    previousTime_ = timeMs;
    havePrevious_ = true;

    if (count_ == 0) windowStart_ = timeMs;
    ++count_;
    const float axes[] = {x, y, z};
    for (unsigned i = 0; i < 3; ++i) {
      sum_[i] += axes[i];
      sumSquares_[i] += axes[i] * axes[i];
    }
    magnitudeSum_ += sample.magnitude;
    if (sample.magnitude > peak_) peak_ = sample.magnitude;

    if (timeMs - windowStart_ >= 1000) {
      float variance = 0;
      for (unsigned i = 0; i < 3; ++i) {
        const float mean = sum_[i] / count_;
        const float axisVariance = sumSquares_[i] / count_ - mean * mean;
        if (axisVariance > 0) variance += axisVariance;
        sum_[i] = sumSquares_[i] = 0;
      }
      windowRms_ = std::sqrt(variance);
      windowPeak_ = peak_;
      windowValid_ = count_ >= 40;
      still_ = windowValid_ && windowRms_ < kStillnessRmsThreshold &&
               std::fabs(magnitudeSum_ / count_ - kGravity) < kRestGravityTolerance;
      count_ = 0;
      magnitudeSum_ = peak_ = 0;
    }
    sample.windowPeak = windowPeak_;
    sample.windowRms = windowRms_;
    sample.windowValid = windowValid_;
    sample.still = still_;
    return sample;
  }

 private:
  bool havePrevious_ = false;
  uint32_t previousTime_ = 0;
  float previous_[3] = {};
  uint32_t windowStart_ = 0;
  unsigned count_ = 0;
  float sum_[3] = {};
  float sumSquares_[3] = {};
  float magnitudeSum_ = 0;
  float peak_ = 0;
  float windowPeak_ = 0;
  float windowRms_ = 0;
  bool windowValid_ = false;
  bool still_ = false;
};
