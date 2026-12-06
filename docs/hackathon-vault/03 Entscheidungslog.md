---
title: Entscheidungslog
erstellt: 2026-12-04 21:05 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 23:45
tags: [log, entscheidungen]
---

# Entscheidungslog (alle Zeiten Europe/Berlin, 04.12.2026)

| Zeit | Entscheidung / Ereignis |
|---|---|
| ca. 11:56 | Teilnahme am KA:IGNITE geplant; Interesse an Robotics oder Edge AI, Wunsch nach Schwarm-Roboter |
| ca. 17:45 | Challenge-Folien gesehen (Robotics, Edge AI, Companion); Schwarm passt in keinen Track |
| ca. 18:59 | Hardware-Liste ausgewertet; Edge AI empfohlen, da nur wenige Roboterarme verfügbar |
| ca. 19:06 | Anwendungsrichtung diskutiert: Waldbrand, Health, Industrie |
| ca. 19:11 | Waldbrand verworfen (nur Temperatur als Kanal) |
| ca. 19:13 | **Idee gewählt: SilentGuard (kameralose Sturzerkennung, Lidar + Handgelenk-IMU)** |
| ca. 19:14 | Ranking der Ideen: Sturz 61, Industrie 60, Robotics 50, Waldbrand 47 (von 80) |
| ca. 19:25 | Fallback festgelegt: Predictive Maintenance mit Vibration; Entscheidungspunkt Samstag ca. Mittag |
| ca. 19:27 | Router nicht fest eingeplant, stattdessen Pi-Hotspot |
| ca. 19:45 | Nur 1 Nano ESP32 möglich (Formular erlaubt nur 1 Haken) |
| ca. 20:58 | Fehlende Teile (Lidar, ESP32) nachbestellt |
| ca. 21:03 | Entscheidung: keine Reserve-ESP32; Ersatz wäre Pico 2 W |
| ca. 21:05 | Wärmekamera nur Bonus, evtl. zurückgeben; dieser Vault angelegt |
| ca. 21:20 | Idee erweitert: Einrichtungsphase mit Scan des leeren Raums (Raumkarte), danach Personenerkennung als Abweichung |
| ca. 21:30 | Klargestellt: "ohne Internet" ≠ "ohne WLAN". Pi macht eigenen Hotspot, ESP32 sendet per UDP (ESP-NOW erreicht den Pi nicht). Benachrichtigung bleibt lokal |
| ca. 21:40 | Architektur festgelegt (Whiteboard): Lidar/IMU/ggf. Wärmebild → Pi → Fenster → Anomalie (ML/DL) → Display, Alarm, Benachrichtigung. Details in [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md) |
| ca. 21:45 | ESP32 streamt zunächst Rohdaten der IMU (50–100 Hz); Zeitstempel setzt der Pi beim Empfang; Features und Modell auf dem Pi |
| ca. 21:50 | ML: Anomalie-Score plus Klassifikator (reine Anomalieerkennung gäbe zu viele Fehlalarme) |
| ca. 21:55 | Gesamtbewertung: Idee mit dem vorhandenen Material umsetzbar |

| Sa 05.12. ca. 09:17 | Aufgabenteilung: Berkan links (Umgebungssensorik: Lidar, Wärmebild), Teampartner rechts (Wearable: BNO055, ESP32, Gehäuse). Whiteboard zeigt zusätzlich Dashboard als Ausgabe und 3D-gedrucktes Gehäuse für den ESP32 |

## Entscheidungspunkte
- **Samstag ca. Mittag:** erster Lidar-Test. Zeigt der Lidar eine Person als Abweichung von der Raumkarte? Ja → SilentGuard weiter. Nein → Fallback Vibration.
- **Sonntag ca. Mittag:** Modell einfrieren, danach nur Demo und Pitch.

## Bestätigter Stand
- Track 2 (Edge AI) ist offiziell eingereicht. Die genaue Abgabeuhrzeit ist offen.
- Rollen: Berkan = Umgebungssensorik (links), Teampartner = Wearable (rechts); Pi-Fusion, ML und Ausgabe gemeinsam.
- **Sa 05.12., 11:12 Uhr MEZ (Dokumentationsstand):** RPLIDAR C1 am Laptop live getestet. In der späteren Testanordnung blieb aufrechtes Sitzen ca. 40 s kompakt, beim Liegen erschien der LiDAR-Hinweis. SilentGuard mit LiDAR und Wearable bleibt der Ansatz. Testdetails und Zeitbasis siehe [06-LiDAR-Stand](06-LiDAR-Stand.md).
- **Sa 05.12. (11:22 Uhr MEZ, Dokumentationsstand):** Die LiDAR-Basis wurde per [PR #2](https://github.com/ademragam/roomcue/pull/2) nach `main` gemergt (`82225ab`). Spatial Processing und Raythink folgen auf eigenen Branches. Die Pi-Fusion braucht die maschinenlesbaren LiDAR-Merkmale und das Wearable-Signal. Details in [06-LiDAR-Stand](06-LiDAR-Stand.md).

- **Sa 05.12. (14:24 Uhr MEZ, Dokumentationsstand):** LiDAR am Pi mit Raumkarte, Live-Plot und Rechteckfilter getestet. Der defekte BNO055 wird durch den LIS2DH ersetzt. Der [PR für gespeicherte Testfläche und JSON-Ausgabe](https://github.com/ademragam/roomcue/pull/4) ist gemergt. Nächste Prüfung ist der Pi-Hardwaretest der neuen Ausgabe, danach die Fusion mit dem Wearable. Details in [06-LiDAR-Stand](06-LiDAR-Stand.md).
- **Sa 05.12. (14:39 Uhr MEZ, Dokumentationsstand):** Neues LiDAR-Rechteck gespeichert und ohne Plot geladen. Am Pi wechselte `cluster_present` beim Verlassen der Fläche von `true` auf `false`. `lidar_hint` blieb beim Gehtest `false`. Nächster Schritt ist der gemeinsame Test mit dem LIS2DH-Wearable. Siehe [06-LiDAR-Stand](06-LiDAR-Stand.md).
- **Sa 05.12. (15:43 Uhr MEZ, Dokumentationsstand):** USB-Wearable-Test und zweite LiDAR/Wearable-Parallelaufnahme bestätigt. Die 15:39:33-Aufnahme zeigt den LiDAR-Eintritt bei +19,9 s und eine deutliche Wearable-Bewegung rund eine Sekunde davor. Alarmregel und Funkbetrieb folgen. Siehe [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).

- **Sa 05.12. (ca. 16:01 Uhr MEZ):** Pi-Live-Test auf `feat/lidar-length-threshold` mit 0,60 m und fünf Sekunden Ruhe. Sitzen mit hochgelegten Füßen blieb ohne Hinweis. Beim Liegen erschien der LiDAR-Hinweis bei rund 0,71 m. [PR #8](https://github.com/ademragam/roomcue/pull/8)
- **Sa 05.12. (16:14 Uhr MEZ, Dokumentationsstand):** Alarm-Replay mit realen Gehdaten und simuliertem Positivfall geprüft. Positivtest mit beiden echten Sensoren verschoben, damit der Teampartner den Nano für die WLAN-Umstellung nutzen kann. UDP-Port 5005 und letzte Pi-IP weitergegeben. Siehe [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).

- **Sa 05.12. (ca. 16:57–17:00 Uhr MEZ):** LiDAR am neuen Standort kalibriert und Testbereich erneut geprüft. Nano sendet über den iPhone-Hotspot an den Pi auf UDP 5005. Ein gültiges Paket kam auch nach dem Neustart an der Powerbank an.
- **Sa 05.12. (17:02 Uhr MEZ, Dokumentationsstand):** WLAN-Firmware und einstellbare LiDAR-Schwelle sind auf GitHub gepusht. [PR #7](https://github.com/ademragam/roomcue/pull/7) und [PR #8](https://github.com/ademragam/roomcue/pull/8) sind offen. Gemeinsame WLAN-Aufnahme und Alarmtest stehen aus. Details in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).

- **Sa 05.12., nach 17 Uhr MEZ:** Zwei gemeinsame 35-s-WLAN-Aufnahmen erstellt. Liegetest: 17/327 Scans mit Hinweis, erste Flanke +33,1 s ab Wearable-Start. Sitztest: 0/328, mit 1.770 gültigen Wearable-Samples. Aufstehzeit im Liegelauf unbekannt. Kontrolllauf bei gleicher Geometrie, bis zum Ende liegen bleiben.
- **2026-12-05 17:43 MEZ (Dokumentationsstand):** WLAN-Firmware [#7](https://github.com/ademragam/roomcue/pull/7), LiDAR-Schwelle [#8](https://github.com/ademragam/roomcue/pull/8) und Pi-Fusion [#10](https://github.com/ademragam/roomcue/pull/10) auf `main` bestätigt. Die WLAN-Testnotiz ist auf dem Branch `docs/wlan-capture-test-results` gepusht ([offener PR #11](https://github.com/ademragam/roomcue/pull/11)). [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md) ist der Einstieg.

- **2026-12-05 19:04 MEZ (Dokumentationsstand):** Live-Fusion läuft auf dem Pi. Der kontrollierte Liegeversuch löste nach 5,29 s aus, der anschließende Sitztest blieb laut Berkan ohne neuen Alarm. Für die Demo dient die Terminalausgabe als Alarm. Die bisherigen 3 g / 8 s bleiben die getesteten Demo-Schwellen. [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md) enthält die Messwerte.
- **2026-12-05 19:09 MEZ:** Live-Runner und Demo-Doku als [PR #13](https://github.com/ademragam/roomcue/pull/13) veröffentlicht. Der GitHub-Branch steht bei `2ba07c3`.

- **05.12.2026, 21:35–21:56 MEZ:** Achtung bei parallelem Betrieb auf dem Pi. Der Dashboard-Runner und der ML-Recorder verwenden beide UDP 5005. Der erste separate Gehtest scheiterte am belegten Port. Die Wiederholung gelang nach Beenden des LiDAR-Kindprozesses des Dashboard-Runners. In diesem Zeitraum sechs synchrone ML-Aufnahmen mit den neuen Geometriefeldern erstellt.
- **05.12.2026, 22:01–22:02 MEZ:** Trainings-Sitzen und -Stehen ergänzt. Wegen UDP-Empfangslücken von bis zu 10,36 s blieben beim neuen Sitzlauf nach strengerem Qualitätsfilter nur drei Fenster. Beim Stehen blieben 18 Fenster.
- **05.12.2026, 22:07 MEZ (Dokumentationsstand):** Offline-Vergleich bei identischen Testfenstern. Erweitertes Training senkte die Spitze für normales Sitzen von 77,12 auf 2,26. Hinlegen lag bei beiden Verfahren knapp vor Aufheben. Demo weiterhin mit regelbasierter Fusion. Nächster ML-Lauf ist die Wiederholung von `train-sit` bei stabiler Wearable-Verbindung. [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md)

- **05.12.2026, 23:23–23:27 MEZ:** Marker am Pi funktionierten, der erste Probelauf erreichte wegen Wearable-Lücken nur 8/31 saubere Fenster. Der anschließende WLAN-Check im Sitzen hatte 13,1 Hz und 0/31 saubere Fenster.
- **05.12.2026, 23:34–23:39 MEZ:** WLAN-Zieladresse verifiziert. USB-Diagnose zeigte zunächst `sensor=0x00`. Danach wieder `sensor=0x18` und CSV-Messwerte. Erneuter Check an der Powerbank bestand mit 27/31 sauberen Fenstern und 50,5 Hz.
- **05.12.2026, 23:43 MEZ:** Markierter Sitz-Probelauf am Pi bestand mit drei Markern, 31/31 sauberen Fenstern und 0,08 s maximaler Empfangslücke. Vor der Serie sollte der Recorder ausdrücklich dieselbe LiDAR-Längenschwelle wie die Demo verwenden (0,60 m). [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md)
