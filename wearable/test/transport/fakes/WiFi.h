#pragma once
#include "Arduino.h"
constexpr int WIFI_STA = 1, WL_CONNECTED = 3;
struct FakeWiFi {
  bool connected = false, autoReconnect = false;
  unsigned beginCalls = 0, reconnectCalls = 0;
  void mode(int value) { assert(value == WIFI_STA); }
  void setAutoReconnect(bool value) { autoReconnect = value; }
  void begin(const char*, const char*) { ++beginCalls; }
  int status() const { return connected ? WL_CONNECTED : 0; }
  void reconnect() { ++reconnectCalls; }
  IPAddress localIP() const { return IPAddress(192,168,4,2); }
};
inline FakeWiFi WiFi;
