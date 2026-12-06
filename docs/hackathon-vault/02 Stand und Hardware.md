---
title: Stand und Hardware
erstellt: 2026-12-04 21:05 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 19:04
tags: [hardware, stand]
---

# Stand und Hardware (Freitag, 04.12.2026, 21:56)

## Update Samstag, 05.12.2026

- Pi 5 bootet bis zum Desktop. Waveshare zeigt den Plot an und reagiert auf Touch. SSH vom ThinkPad und RPLIDAR C1 am USB-Port `/dev/ttyUSB0` sind bestätigt. Details in [06-LiDAR-Stand](06-LiDAR-Stand.md).
- Der BNO055 ist ausgefallen. Ersatz ist der vorhandene DFRobot LIS2DH (SEN0224), ein 3-Achsen-Beschleunigungssensor über I²C. Der LIS2DH liefert über den Nano ESP32 und USB echte Beschleunigungsdaten am Pi. Einzeltest und Parallelaufnahme sind in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md) dokumentiert.
- DFRobot-Kit geholt. Taster zur Alarmquittierung und Vibrationsmotor sind mögliche Demo-Erweiterungen.

## Haben wir
**Rechner und Sensoren**
- Raspberry Pi 5 Starter Kit, 8 GB (Pi, microSD mit OS, Gehäuse, Lüfter, Netzteil, HDMI-Kabel)
- Slamtec RPLIDAR C1 mit funktionsfähigem USB-Adapter
- Arduino Nano ESP32, **1 Stück** (keine Reserve, Ersatz wäre Pico 2 W)
- DFRobot LIS2DH (SEN0224) als Ersatz für den ausgefallenen Boardoza BNO055
- Raythink EX100 Pro Wärmekamera (nur Bonus, 160×120 hochgerechnet auf 320×240, UVC, 25 Hz; Handgerät, bräuchte Halterung; evtl. zurückgeben)

**Anzeige**
- Waveshare-Touchdisplay am Pi im Einsatz

**Strom**
- Sandberg-Powerbank 20.000 mAh

**Kabel und Aufbau**
- LogiLink USB-C-Kabel 1 m (1 Stück)
- Cat6-Kabel 5 m (Laptop ↔ Pi, nur fürs Einrichten)
- 2× Renkforce-Jumperkabel 40-polig
- MB-102 Breadboard

Wer womit verbunden ist: [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md).

## Noch zu holen (laut aktueller Liste)
- 2× USB-C-Kabel 1 m
- 1× Micro-HDMI-auf-HDMI-Kabel (falls im Pi-Kit keins ist)
- Router Cudy WR3000: optional, nur noch 1; Alternative ist Pi-Hotspot (so geplant)

## Selbst besorgen
- Armband oder Klettband für die IMU
- Weiche Matte für Teststürze (Mentoren fragen)
- Lidar-Halter (3D-Druck im Makerspace)

## Nicht mehr verfügbar
Pi 5, Powerbanks, Displays, Lautsprecher, MEMS-Mikrofone, Roboterarme, BNO055 (weitere), Wärmekamera MLX90640.

## Noch verfügbar (Stand 21:00, falls Fallback nötig)
- Nano ESP32 (8), Pico 2 W / WH (5 / 9), Nano-Carrier (9)
- RPLIDAR C1 (2)
- Feetech-Servos STS3215 plus Waveshare-Treiberboards (für Vibrationsquelle im Fallback)
- USB-C-Kabel (6), Micro-HDMI (5), Cat6 (4), microSD 64 GB (11)

## Zu prüfen
- USB und Powerbank/WLAN sind mit dem LIS2DH bestätigt. Beide WLAN-Parallelaufnahmen wurden gespeichert. Der Sitztest erfasste 1.770 gültige Wearable-Samples. Die Paketverlustrate wurde nicht separat bestimmt. Siehe [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).
- Pi-Kit: RAM-Angabe auf Karton und Etikett bei Bedarf mit `free -h` abgleichen.

## Demo-Stand

- Der Pi empfing nach einer Hotspot-Unterbrechung drei gültige UDP-Pakete vom Wearable. Der Live-Liegelauf und der Sitzkontrolllauf sind dokumentiert in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).
- Für die Generalprobe denselben mechanischen Aufbau und die gespeicherte Testfläche verwenden. Start und Diagnose stehen in [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md).
