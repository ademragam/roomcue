---
title: Idee SilentGuard
erstellt: 2026-12-04 21:05 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 19:04
tags: [idee, edge-ai, sturzerkennung]
---

# SilentGuard: Sturzerkennung ohne Kamera

**Track:** 02 Edge AI

**Aktuelle Umsetzung:** LiDAR + LIS2DH als regelbasierter Hackathon-Prototyp. Code und Demo-Stand: [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md).

## Pitch in einem Satz
Ein lokales System erkennt Stürze älterer Menschen, ohne sie zu filmen, und alarmiert nur im Ernstfall. Es läuft ohne Internet, und es verlassen keine Daten die Wohnung.

## Problem
Stürze sind ein ernstes Risiko für ältere Menschen, aber Kameras lehnen viele aus Datenschutzgründen ab, und Cloud-Lösungen schicken Daten aus der Wohnung.

## Lösung
- **2D-Lidar (RPLIDAR C1)** in niedriger Höhe (ca. 30–40 cm) sieht nur Formen und Positionen, keine Gesichter.
- **Handgelenk-Wearable (LIS2DH + Nano ESP32)** misst Beschleunigung auf drei Achsen und sendet per WLAN zum Pi.
- **Raspberry Pi 5** kombiniert für die Demo eine Wearable-Beschleunigungsspitze mit einem späteren LiDAR-Hinweis auf einen länglichen, ruhigen Cluster. Der Pi hat im kontrollierten Demoablauf live `Sturzverdacht` im Terminal ausgegeben. Die Ergebnisse stehen in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).
- Optional: Raythink-Wärmekamera als dritter Kanal (Bonus, nicht Kern; Handgerät, bräuchte eine Halterung).

## Einrichtungsphase (Raum-Scan)
Beim Einrichten wird der **leere Raum** einmal gescannt (Raumkarte als Hintergrund). Dann werden Zonen definiert: Boden = Liegen ist verdächtig, Bett/Sofa = normal. Im Betrieb wird die Raumkarte von neuen Scans abgezogen, übrig bleibt nur die Person. Details: [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md).

## Warum Edge
Datenschutz, keine Cloud, auch ohne Internet funktionsfähig. Das Datenschutz-Argument ("niemand will gefilmt werden") ist der Kern der Edge-Story.
- "Ohne Internet" heißt nicht "ohne WLAN": der Pi macht ein eigenes lokales Hotspot-Netz.
- Benachrichtigung bleibt lokal (Display, Ton, Handy im Pi-Hotspot). Im echten Einsatz würde nur der Alarm, nie Sensordaten, die Wohnung verlassen.

## Demo
- Kontrollierter Sturz auf einer Matte löst live einen Alarm aus.
- Gegenprobe: Hinsetzen und Bücken lösen keinen Alarm aus.
- Vergleich in Zahlen: nur Lidar, nur IMU, beides.

## Prioritäten bis Sonntag
1. Lidar-Erkennung läuft (Muss)
2. Auswertung mit Erkennungsrate und Fehlalarmen (Muss)
3. Wearable und Fusion (Soll)
4. Zweiter Raum oder Dashboard (Kann)

## Fallback
Wenn der Lidar-Test am Samstagmittag nichts Brauchbares liefert: **Predictive Maintenance mit Vibration** (BNO055 an einer Vibrationsquelle, z. B. Feetech-Servo mit Gewicht). Dieselbe Architektur, anderes Problem. Kleinster Rückfall: nur Wearable (IMU-Sturzerkennung).

## Bewertung der Ideen (Einschätzung, keine Messung)
| Idee | Summe von 80 |
|---|---|
| Sturz (Lidar + IMU) | 61 |
| Industrie (Vibration) | 60 |
| Robotics (Ei-Greifer) | 50 |
| Waldbrand-Mesh | 47 |

## Verworfene Ideen
- **HIVE / Waldbrand-Mesh:** zu wenige Sensorkanäle (nur Temperatur), kaum echte Daten.
- **Schwarm-Roboter:** passt in keinen Track, bleibt ein späteres Portfolio-Projekt (Interesse an Schwarmtechnologie).
- **Robotics (Arm):** nur wenige Arme, hängt an Mechanik und Armzugang.

## Offene Fragen
- Kleinen Akku fürs Handgelenk? Sonst Sandberg-Powerbank in der Tasche.
- Matte für Teststürze?
- Wärmekamera behalten oder zurückgeben?

## Arbeitsteilung (Sa 05.12., 09:17)
- **Berkan (links):** Umgebungssensorik: Lidar, Wärmebild, räumliche Verarbeitung (Position und Haltung).
- **Teampartner (rechts):** Wearable: BNO055, Nano ESP32 mit 3D-Gehäuse, Bewegungsmerkmale.
- **Gemeinsam:** Fusion auf dem Pi (Zeitstempel-Abgleich), ML/Anomalie-Erkennung, Dashboard, Alarm, Notification.
- Noch festzulegen: Schnittstelle zwischen den Hälften (Paketformat, Fensterformat), siehe [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md).
