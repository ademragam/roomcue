#pragma once
// Synthetic test values, never used to connect to a real network.
#ifdef TEST_DISABLE_WIFI
constexpr char WIFI_SSID[] = "";
#else
constexpr char WIFI_SSID[] = "test-network";
#endif
constexpr char WIFI_PASSWORD[] = "test-password";
constexpr char PI_ADDRESS[] = "192.168.4.1";
constexpr unsigned UDP_PORT = 5005;
