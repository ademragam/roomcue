---
title: Architektur und Workflow
erstellt: 2026-12-04 21:56 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 22:07
tags: [architektur, workflow, sturzerkennung]
---

# Architektur und Workflow (Stand Sa 05.12.2026)

Zugehörig: [01 Idee SilentGuard](01%20Idee%20SilentGuard.md), [02 Stand und Hardware](02%20Stand%20und%20Hardware.md), [04 ML-Plan](04%20ML-Plan.md).

## Aufteilung im Team
Das Whiteboard hat zwei Hälften (dort "Track 1/2" genannt, nicht zu verwechseln mit den Hackathon-Tracks):
- **Links: Environmental Sensing (Berkan):** Raythink EX100 (Wärmebild, optional), Lidar (räumliche Information, USB) → *Spatial Processing* (Position und Haltung).
- **Rechts: Wearable Sensing (Teampartner):** LIS2DH (Beschleunigung auf drei Achsen, Verantwortlicher: Adem) → I2C → Nano ESP32 + 3D-gedrucktes Gehäuse (Wearable mit Strom) → *Motion Processing* (Bewegungsmerkmale).
- **Gemeinsam:** Pi 5 als Sensorfusion (z. B. Zeitstempel-Abgleich) → ML/Anomalie-Erkennung → Dashboard, Alarm, Notification.
- Schnittstelle zwischen den Hälften: Format und Zeitstempel der Daten, die am Pi ankommen. Früh abstimmen (siehe unten).

## Wer läuft wo
- **ESP32 (rechte Hälfte):** liest den LIS2DH und sendet Rohdaten per UDP. Keine ML auf dem ESP32.
- **Laptop:** Daten sammeln, Features und Modelle entwickeln, trainieren (kein GPU nötig).
- **Pi 5:** UDP-Empfang, LiDAR-Treiber und Raumkartenfilter sind praktisch geprüft. Der regelbasierte Fusionskern liegt auf GitHub. Der Live-Runner verbindet UDP und LiDAR-JSON mit dem Kern und gibt `Sturzverdacht` im Pi-Terminal aus.
- Das trainierte Modell wird als Datei (z. B. pickle oder ONNX) auf den Pi kopiert; wie genau, ist noch offen.

## Schnittstellen
- **LiDAR:** [JSON pro Scan](https://github.com/ademragam/roomcue/blob/main/docs/environmental-to-pi.md) mit `t_monotonic_s`, `cluster_present` und `lidar_hint`. Rechteckdatei und Ausgabe sind auf `main`. Das Laden der gespeicherten Testfläche ohne Plot und der Präsenzwechsel beim Verlassen wurden am Pi bestätigt.
- **Wearable:** USB-CSV mit `t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun`. Der USB-Recorder ergänzt `t_monotonic_s` beim Empfang auf dem Pi. Der Zeitabgleich mit dem LiDAR ist im Gehtest dokumentiert. Der WLAN-Entwurf übernimmt die sechs CSV-Felder und nutzt für den ersten Test UDP-Port 5005. Einzelpakete kamen im iPhone-Hotspot auf `192.0.2.2:5005` an. Ein Neustart des Nano an der Powerbank wurde mit einem weiteren empfangenen Paket bestätigt. Die fortlaufende WLAN-Aufnahme mit Pi-Empfangszeitstempeln wurde für zwei Durchläufe bestätigt. Die Wearable-CSV ergänzt außerdem `nano_session`, um Neustarts zu unterscheiden. [PR #7](https://github.com/ademragam/roomcue/pull/7) Siehe [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).
- **Fusion:** Der gemergte [Pi-Kern](https://github.com/ademragam/roomcue/pull/10) erwartet eine ansteigende Wearable-Beschleunigung über 3 g, danach eine ansteigende LiDAR-Hinweisflanke innerhalb von 8 s bei erkanntem Cluster und frischen Streams. Der frühere lokale Replay-Versuch arbeitete mit einer Vektoränderung von 6,0 m/s² und 12 s Fenster. Das separate Experiment bleibt in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md) dokumentiert. Der End-to-End-Alarm wurde auf der Hardware im kontrollierten Demoablauf geprüft. Dashboard, physischer Alarm und Benachrichtigungen sind mögliche Erweiterungen.

## Verbindungen (wer hängt woran)
- **Lidar (RPLIDAR C1)** → USB → Pi
- **Pi** → HDMI + USB (Touch) → 7"-Display
- **Laptop** ↔ Pi per SSH über WLAN (getestet). Cat6 ist als direkte Verbindung verfügbar.
- **Wärmekamera (optional)** → USB → Pi
- **LIS2DH** → I²C → **Nano ESP32**
- **Powerbank** → USB-C → Nano ESP32 (am Handgelenk bzw. in der Tasche)
- **Nano ESP32** → WLAN/UDP → Pi

## Netzwerk
- Der geprüfte Aufbau nutzt einen iPhone-Hotspot im 2,4-GHz-Kompatibilitätsmodus. Letzte Zieladresse am Pi: `192.0.2.2:5005` (UDP). Nach einem Netzwechsel prüfen. Ein Pi-Hotspot bleibt eine Demo-Option.
- ESP-NOW erreicht den Pi nicht, deshalb UDP.
- "Ohne Internet" (Track-Vorgabe) ist nicht "ohne WLAN".
- Benachrichtigung bleibt lokal: Display, Ton, Handy im Pi-Hotspot. Im echten Einsatz würde nur der Alarm die Wohnung verlassen, nie Sensordaten.

## Aufgabenteilung der Komponenten (Whiteboard)
- **Raumerkennung:** Lidar (und optional Wärmekamera). Läuft komplett in Python auf dem Pi.
- **Bewegungsmerkmale / Sturz:** LIS2DH am Handgelenk über den ESP32 (zunächst abrupte Beschleunigungsänderung).
- Beide Streams sollen gleichzeitig am Pi laufen. Die Ereignisse werden zeitversetzt abgeglichen.

## Ablauf
1. **Einrichtung:** leeren Raum scannen (Raumkarte), Zonen festlegen (Boden = Liegen verdächtig, Bett/Sofa = normal).
2. **Betrieb:** Raumkarte vom neuen Scan abziehen, übrig bleibt die Person (Position, Ausdehnung, Bewegung).
3. **Parallel:** IMU-Strom vom ESP32 kommt per UDP an, der Pi stempelt beim Empfang.
4. **Ereignisabgleich:** Wearable-Ereignis auf dem Pi so lange puffern, dass der verzögerte LiDAR-Hinweis noch zugeordnet werden kann.
5. **Demo-Baseline:** Der Fusionskern kombiniert eine Wearable-Spitze mit einem späteren LiDAR-Hinweis für einen länglichen, ruhigen Cluster.
6. **Status:** Bei erfüllter Regel meldet der Kern „Sturzverdacht“. ML und Modellvalidierung sind als spätere Arbeit dokumentiert.
7. **Ausgabe:** Anzeige auf dem Bildschirm, Alarmton, Benachrichtigung (lokal).

## Technische Hinweise
- ESP32 streamt zunächst Rohdaten (50–100 Hz); Features und Modell laufen auf dem Pi.
- Keine Geschwindigkeit per Integration (Drift): Zunächst die Änderung des Betrags des Beschleunigungsvektors nutzen.
- Am Pi getrennte Threads/Prozesse für Lidar, UDP und ggf. Wärmebild, gemeinsamer Zeitpuffer.
- LIS2DH am Nano ESP32 über 3V3, GND, A4 (SDA) und A5 (SCL) anschließen.

## Bewertung
Mit dem vorhandenen Material umsetzbar. Das Risiko liegt in der Lidar-Auswertung (Person als Abweichung von der Raumkarte), deshalb der Entscheidungspunkt am Samstagmittag, siehe [03 Entscheidungslog](03%20Entscheidungslog.md).

## Ergänzung vom 5. Dezember, 22:07 MEZ

Der Dashboard-Runner aus `main` wurde auf dem Pi mit Port 8080 gestartet. Der Pi-Browser kann das lokale Dashboard anzeigen. Die Offline-Auswertung nutzt zusätzliche Felder `cluster_extent_m` und `cluster_still_s` aus der separaten ML-Variante des LiDAR-Skripts. Der ML-Recorder und der Live-Runner beanspruchen beide UDP 5005. Der während der ML-Aufnahme gestoppte Live-Runner kann nach beendeter Aufnahme wieder gestartet werden. Details stehen in [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md) und [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md).
