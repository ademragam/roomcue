#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <cstdio>
#include <cstdlib>

#if __has_include("wifi_config.h")
#include "wifi_config.h"
#else
constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
constexpr char PI_ADDRESS[] = "";
constexpr unsigned UDP_PORT = 5005;
#endif
static_assert(UDP_PORT > 0 && UDP_PORT <= 65535, "UDP port must be in 1..65535");

uint8_t sensorAddress = 0;
constexpr float kGravity = 9.80665f;
constexpr uint32_t kWifiRetryMs = 10000;
uint32_t lastPollMs = 0;
uint32_t lastWifiAttemptMs = 0;
uint32_t lastUdpErrorMs = 0;
bool networkEnabled = false;
bool wifiWasConnected = false;
bool serialWasConnected = false;
IPAddress piAddress;
WiFiUDP udp;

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
static_assert(toMilligravity(0x00, 0x80) == -8192, "negative full-scale conversion");
static_assert(toMilligravity(0xF0, 0x7F) == 8188, "positive full-scale conversion");

void updateWifi() {
  if (!networkEnabled) return;
  const bool connected = WiFi.status() == WL_CONNECTED;
  if (connected != wifiWasConnected) {
    digitalWrite(LED_GREEN, connected ? LOW : HIGH); // Nano ESP32 RGB LEDs are active-low.
    if (connected) {
      if (Serial) Serial.printf("# WiFi connected; IP=%s; target=%s:%u\n",
                                WiFi.localIP().toString().c_str(), PI_ADDRESS, UDP_PORT);
    } else {
      udp.stop();
      if (Serial) Serial.println("# WiFi disconnected; USB sampling continues");
    }
    wifiWasConnected = connected;
  }
  const uint32_t now = millis();
  if (!connected && now - lastWifiAttemptMs >= kWifiRetryMs) {
    lastWifiAttemptMs = now;
    WiFi.reconnect();
    if (Serial) Serial.println("# WiFi reconnect requested");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_GREEN, OUTPUT);
  digitalWrite(LED_GREEN, HIGH);
  networkEnabled = WIFI_SSID[0] && piAddress.fromString(PI_ADDRESS) && piAddress != IPAddress(0, 0, 0, 0);
  if (networkEnabled) {
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD); // Association is asynchronous; never wait for it here.
    lastWifiAttemptMs = millis();
  }
  if (!Wire.begin(A4, A5, 100000)) {
    if (Serial) Serial.println("# ERROR: Could not start I2C on A4/A5");
    return;
  }

  for (uint8_t address = 0x18; address <= 0x19; ++address) {
    Wire.beginTransmission(address);
    uint8_t result = Wire.endTransmission();
    if (Serial) Serial.printf("# I2C 0x%02X: %s (status %u)\n", address,
                              result == 0 ? "ACK" : "no response", result);
    if (result != 0) continue;
    uint8_t identity = 0;
    if (!readRegisters(address, 0x0F, &identity, 1)) {
      if (Serial) Serial.println("# ERROR: WHO_AM_I read failed");
      continue;
    }
    if (Serial) Serial.printf("# WHO_AM_I 0x%02X: 0x%02X (expected 0x33)\n", address, identity);
    if (identity == 0x33 && sensorAddress == 0) sensorAddress = address;
  }
  if (sensorAddress == 0) {
    if (Serial) Serial.println("# ERROR: No LIS2DH found at 0x18 or 0x19; check wiring");
    return;
  }
  // CTRL_REG4: block data update, +/-8 g, high resolution; CTRL_REG1: 50 Hz, XYZ.
  if (!writeRegister(0x23, 0xA8) || !writeRegister(0x20, 0x47)) {
    if (Serial) Serial.println("# ERROR: LIS2DH configuration failed");
    sensorAddress = 0;
    return;
  }
  delay(100);
}

void loop() {
  delay(1);
  updateWifi();
  const bool serialConnected = bool(Serial);
  if (serialConnected && !serialWasConnected) {
    Serial.printf("# SEN0224 LIS2DH; sensor=0x%02X; range +/-8 g, 50 Hz\n", sensorAddress);
    Serial.printf("# WiFi %s; target=%s:%u\n", networkEnabled ? "configured" : "disabled (local config missing/invalid)",
                  networkEnabled ? PI_ADDRESS : "unset", UDP_PORT);
    if (wifiWasConnected) Serial.printf("# WiFi IP=%s\n", WiFi.localIP().toString().c_str());
    if (!sensorAddress) Serial.println("# ERROR: Sensor unavailable; check wiring");
    Serial.println("t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun");
  }
  serialWasConnected = serialConnected;
  if (sensorAddress == 0 || millis() - lastPollMs < 2) return;
  lastPollMs = millis();
  uint8_t status;
  if (!readRegisters(sensorAddress, 0x27, &status, 1)) {
    if (Serial) Serial.println("# ERROR: Status read failed");
    return;
  }
  if ((status & 0x08) == 0) return;
  uint8_t data[6];
  // OUT_X_L with auto-increment gives one complete XYZ sample.
  if (!readRegisters(sensorAddress, 0x28 | 0x80, data, sizeof(data))) {
    if (Serial) Serial.println("# ERROR: XYZ read failed");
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
  char line[96];
  const int length = snprintf(line, sizeof(line), "%lu,%.3f,%.3f,%.3f,%d,%d",
                              static_cast<unsigned long>(timeMs), axes[0], axes[1], axes[2], clipped, overrun);
  if (length <= 0 || static_cast<size_t>(length) >= sizeof(line)) {
    if (Serial) Serial.println("# ERROR: Sample formatting failed");
    return;
  }
  if (Serial) Serial.println(line);
  if (networkEnabled && WiFi.status() == WL_CONNECTED) {
    const bool sent = udp.beginPacket(piAddress, UDP_PORT) == 1 &&
                      udp.write(reinterpret_cast<const uint8_t *>(line), length) == static_cast<size_t>(length) &&
                      udp.endPacket() == 1;
    if (!sent) {
      udp.stop();
      if (Serial && millis() - lastUdpErrorMs >= 1000) {
        Serial.println("# UDP send failed; sample dropped");
        lastUdpErrorMs = millis();
      }
    }
  }
}
