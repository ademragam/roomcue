#include <Arduino.h>
#include <Wire.h>
#include "motion_features.h"

uint8_t sensorAddress = 0;
MotionFeatures motion;
uint32_t lastPollMs = 0;

bool readRegisters(uint8_t address, uint8_t reg, uint8_t *data, uint8_t count) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0 ||
      Wire.requestFrom(address, count) != count) return false;
  for (uint8_t i = 0; i < count; ++i) data[i] = Wire.read();
  return true;
}

bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(sensorAddress);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

// In high-resolution +/-8 g mode, each 12-bit count represents 4 mg.
constexpr int16_t toMilligravity(uint8_t low, uint8_t high) {
  return static_cast<int16_t>((uint16_t(high) << 8) | low) / 16 * 4;
}
static_assert(toMilligravity(0xA0, 0x0F) == 1000, "+1 g conversion");
static_assert(toMilligravity(0x60, 0xF0) == -1000, "-1 g conversion");

void setup() {
  Serial.begin(115200);
  while (!Serial) delay(10);
  Serial.println("# SEN0224 LIS2DH motion features; provisional wrist thresholds");
  if (!Wire.begin(A4, A5, 100000)) {
    Serial.println("# ERROR: Could not start I2C on A4/A5");
    return;
  }

  for (uint8_t address = 0x18; address <= 0x19; ++address) {
    Wire.beginTransmission(address);
    uint8_t result = Wire.endTransmission();
    Serial.printf("# I2C 0x%02X: %s (status %u)\n", address,
                  result == 0 ? "ACK" : "no response", result);
    if (result != 0) continue;
    uint8_t identity = 0;
    if (!readRegisters(address, 0x0F, &identity, 1)) {
      Serial.println("# ERROR: WHO_AM_I read failed");
      continue;
    }
    Serial.printf("# WHO_AM_I 0x%02X: 0x%02X (expected 0x33)\n", address, identity);
    if (identity == 0x33 && sensorAddress == 0) sensorAddress = address;
  }
  if (sensorAddress == 0) {
    Serial.println("# ERROR: No LIS2DH found at 0x18 or 0x19; check wiring");
    return;
  }
  // CTRL_REG4: block data update, +/-8 g, high resolution; CTRL_REG1: 50 Hz, XYZ.
  if (!writeRegister(0x23, 0xA8) || !writeRegister(0x20, 0x47)) {
    Serial.println("# ERROR: LIS2DH configuration failed");
    sensorAddress = 0;
    return;
  }
  Serial.printf("# LIS2DH ready at 0x%02X; range +/-8 g, 50 Hz\n", sensorAddress);
  Serial.println("t_ms,ax_m_s2,ay_m_s2,az_m_s2,norm_m_s2,norm_deviation_m_s2,change_m_s3,peak_m_s2,rms_m_s2,window_valid,still,impact_candidate,clipped,overrun");
  delay(100);
}

void loop() {
  delay(1);
  if (sensorAddress == 0 || millis() - lastPollMs < 20) return;
  lastPollMs = millis();
  uint8_t status;
  if (!readRegisters(sensorAddress, 0x27, &status, 1)) {
    motion.reset();
    Serial.println("# ERROR: Status read failed; motion window reset");
    return;
  }
  if ((status & 0x08) == 0) return;
  uint8_t data[6];
  // OUT_X_L with auto-increment gives one complete XYZ sample.
  if (!readRegisters(sensorAddress, 0x28 | 0x80, data, sizeof(data))) {
    motion.reset();
    Serial.println("# ERROR: XYZ read failed; motion window reset");
    return;
  }
  const uint32_t timeMs = millis();
  float axes[3];
  bool clipped = false;
  for (unsigned i = 0; i < 3; ++i) {
    const int16_t mg = toMilligravity(data[i * 2], data[i * 2 + 1]);
    axes[i] = mg * (kGravity / 1000.0f);
    if (std::abs(mg) >= 8160) clipped = true;
  }
  const bool overrun = (status & 0x80) != 0;
  if (clipped || overrun) motion.reset();
  const MotionSample sample = motion.update(timeMs, axes[0], axes[1], axes[2]);
  Serial.printf("%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%.3f,%.3f,%d,%d,%d,%d,%d\n",
                static_cast<unsigned long>(timeMs), axes[0], axes[1], axes[2],
                sample.magnitude, sample.normDeviation, sample.changeRate,
                sample.windowPeak, sample.windowRms, sample.windowValid,
                sample.still, sample.impactCandidate, clipped, overrun);
}
