#pragma once
#include "Arduino.h"
struct FakeWire {
  uint8_t address = 0, reg = 0, writeCount = 0;
  std::array<uint8_t, 6> data = {};
  unsigned index = 0, samples = 0;
  uint32_t lastSample = 0;
  bool initialized = false, failRead = false;
  uint8_t flags = 0;
  uint16_t rawZ = 0x0FA0;
  bool begin(int sda, int scl, unsigned rate) { assert(sda == A4 && scl == A5 && rate == 100000); initialized = true; return true; }
  void beginTransmission(uint8_t target) { address = target; writeCount = 0; }
  void write(uint8_t value) { if (!writeCount++) reg = value; }
  uint8_t endTransmission(bool = true) { return address == 0x18 ? 0 : 2; }
  uint8_t requestFrom(uint8_t target, uint8_t count) {
    if (failRead || target != 0x18) return 0;
    index = 0; data = {};
    if (reg == 0x0F) data[0] = 0x33;
    if (reg == 0x27 && fakeMillis - lastSample >= 20) data[0] = 0x08 | flags;
    if (reg == 0xA8) { data[4] = rawZ & 0xFF; data[5] = rawZ >> 8; lastSample = fakeMillis; ++samples; }
    return count;
  }
  uint8_t read() { return data[index++]; }
};
inline FakeWire Wire;
