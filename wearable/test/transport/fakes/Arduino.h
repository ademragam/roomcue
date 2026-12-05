#pragma once
#include <array>
#include <cassert>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

inline uint32_t fakeMillis = 0;
constexpr int A4 = 21, A5 = 22, LED_GREEN = 15, OUTPUT = 1, HIGH = 1, LOW = 0;
inline int green = HIGH;
inline uint32_t millis() { return fakeMillis; }
inline void delay(uint32_t value) { fakeMillis += value; }
inline void pinMode(int, int) {}
inline void digitalWrite(int pin, int value) { assert(pin == LED_GREEN); green = value; }

struct FakeSerial {
  bool connected = false;
  unsigned writes = 0;
  std::string output;
  void begin(unsigned baud) { assert(baud == 115200); }
  explicit operator bool() const { return connected; }
  void println(const char* text) { assert(connected); ++writes; output += std::string(text) + '\n'; }
  void printf(const char* format, ...) {
    assert(connected); ++writes;
    char buffer[512];
    va_list args; va_start(args, format);
    vsnprintf(buffer, sizeof(buffer), format, args);
    va_end(args); output += buffer;
  }
};
inline FakeSerial Serial;

class IPAddress {
  std::array<unsigned, 4> values = {};
 public:
  IPAddress() = default;
  IPAddress(unsigned a, unsigned b, unsigned c, unsigned d) : values{a,b,c,d} {}
  bool fromString(const char* text) {
    unsigned a,b,c,d; char tail;
    if (sscanf(text, "%u.%u.%u.%u%c", &a,&b,&c,&d,&tail) != 4 || a>255 || b>255 || c>255 || d>255) return false;
    values = {a,b,c,d}; return true;
  }
  bool operator!=(const IPAddress& other) const { return values != other.values; }
  std::string toString() const {
    char text[32]; snprintf(text, sizeof(text), "%u.%u.%u.%u", values[0],values[1],values[2],values[3]); return text;
  }
};
