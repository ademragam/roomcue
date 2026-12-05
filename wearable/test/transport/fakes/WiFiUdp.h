#pragma once
#include "Arduino.h"
struct WiFiUDP {
  std::string pending, destination;
  std::vector<std::string> packets;
  unsigned port = 0, stops = 0;
  bool failSend = false, partialWrite = false;
  int beginPacket(IPAddress ip, unsigned value) { pending.clear(); destination = ip.toString(); port = value; return 1; }
  size_t write(const uint8_t* data, size_t length) {
    const size_t count = partialWrite ? length - 1 : length;
    pending.assign(reinterpret_cast<const char*>(data), count); return count;
  }
  int endPacket() { if (failSend) return 0; packets.push_back(pending); return 1; }
  void stop() { pending.clear(); ++stops; }
};
