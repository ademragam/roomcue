#include <algorithm>
#include "../../src/main.cpp"

int main() {
  setup();
  assert(fakeMillis == 100 && Wire.initialized && sensorAddress == 0x18);
  assert(Serial.writes == 0); // No serial host is required for startup.
  for (int i = 0; i < 40; ++i) loop();
  assert(Wire.samples >= 2 && Serial.writes == 0);
#ifdef TEST_DISABLE_WIFI
  assert(!networkEnabled && WiFi.beginCalls == 0);
  Serial.connected = true;
  for (int i = 0; i < 40; ++i) loop();
  assert(Serial.output.find("t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun") != std::string::npos);
  assert(udp.packets.empty());
#else
  assert(networkEnabled && WiFi.beginCalls == 1 && WiFi.autoReconnect);
  WiFi.connected = true;
  for (int i = 0; i < 40; ++i) loop();
  assert(green == LOW && !udp.packets.empty() && Serial.writes == 0);
  Serial.connected = true;
  for (int i = 0; i < 40; ++i) loop();
  const std::string packet = udp.packets.back();
  assert(std::count(packet.begin(), packet.end(), ',') == 5);
  assert(packet.find('#') == std::string::npos && packet.find('\n') == std::string::npos);
  assert(packet.find(",0.000,0.000,9.807,0,0") != std::string::npos);
  assert(Serial.output.find(packet + '\n') != std::string::npos);
  assert(udp.destination == "192.168.4.1" && udp.port == 5005);

  Wire.flags = 0x80;
  Wire.rawZ = 0x8000;
  for (int i = 0; i < 20; ++i) loop();
  assert(udp.packets.back().substr(udp.packets.back().size() - 4) == ",1,1");
  assert(Serial.output.find(udp.packets.back()) != std::string::npos);
  Wire.flags = 0;
  Wire.rawZ = 0x0FA0;

  const auto beforeFailure = udp.packets.size();
  udp.partialWrite = true;
  for (int i = 0; i < 20; ++i) loop();
  assert(udp.packets.size() == beforeFailure); // Do not transmit a truncated CSV packet.
  udp.partialWrite = false;
  udp.failSend = true;
  for (int i = 0; i < 20; ++i) loop();
  assert(udp.packets.size() == beforeFailure);
  udp.failSend = false;

  WiFi.connected = false;
  loop();
  const auto samplesAtLoss = Wire.samples;
  const auto packetsAtLoss = udp.packets.size();
  for (int i = 0; i < 40; ++i) loop();
  assert(green == HIGH && Wire.samples > samplesAtLoss && udp.packets.size() == packetsAtLoss);
  fakeMillis = lastWifiAttemptMs + kWifiRetryMs - 2;
  loop();
  assert(WiFi.reconnectCalls == 0);
  loop();
  assert(WiFi.reconnectCalls == 1);
  for (int i = 0; i < 40; ++i) loop();
  assert(WiFi.reconnectCalls == 1);
  assert(Serial.output.find("# WiFi disconnected") != std::string::npos);

  Serial.connected = false;
  const auto serialWrites = Serial.writes;
  WiFi.connected = true;
  for (int i = 0; i < 40; ++i) loop();
  assert(udp.packets.size() > packetsAtLoss && Serial.writes == serialWrites && green == LOW);
  Wire.failRead = true;
  const auto beforeSensorError = udp.packets.size();
  for (int i = 0; i < 20; ++i) loop();
  assert(udp.packets.size() == beforeSensorError);
#endif
  puts("Firmware transport checks passed");
}
