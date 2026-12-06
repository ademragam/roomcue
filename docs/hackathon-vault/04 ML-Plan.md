---
title: ML-Plan
erstellt: 2026-12-04 21:05 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 22:07
tags: [ml, plan, sturzerkennung]
---

# ML-Plan für SilentGuard

**Demo-Stand:** Regelbasierter Fusion-Kern gemergt. Der aktuelle LIS2DH liefert nur drei Beschleunigungsachsen. Drehrate und direkte Orientierung in diesem Plan sind Erweiterungen für andere Sensorik. Für die Offline-Anomalieerkennung liegen drei Trainings- und fünf separate Testläufe vor. z-Score und Isolation Forest wurden verglichen. Modellvalidierung mit unabhängigen Testläufen steht aus. [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md) · [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md)

Prinzip: erst einfach, dann Deep Learning, wenn Zeit bleibt. Laptop ohne GPU reicht, die Modelle sind klein. Einordnung im Gesamtablauf: [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md).

## 1. Daten
- Beide Sensoren gleichzeitig aufnehmen, gemeinsamer Zeitstempel auf dem Pi (der Pi stempelt beim Empfang).
- Klassen: Gehen, Stehen, Hinsetzen, Bücken, Gegenstand aufheben, bewusst Hinlegen, **Sturz** (auf der Matte).
- Schwierige Gegenbeispiele (hart Hinsetzen, Hinlegen) sind entscheidend gegen Fehlalarme.
- Mehrere Personen aufnehmen und **nach Person trennen** (Leave-one-person-out).

## 2. Merkmale
- **IMU:** Betrag der Beschleunigung, Spitzenwert, Ruck, Drehrate, Änderung der Lage (Pitch/Roll), Freifall-Phase, Ruhe nach dem Aufprall. Keine Geschwindigkeit durch Integration (Drift).
- **Lidar:** Raumkarte vom Scan abziehen, übrig bleibende Punkte clustern (z. B. DBSCAN), dann Ausdehnung, Position (Zone Boden/Bett/Sofa), Geschwindigkeit des Clusters, Dauer der Regungslosigkeit. Fenster 1–3 s, überlappend.

## 3. Modelle (in dieser Reihenfolge)
1. Regelbasierte Live-Baseline sowie z-Score und Isolation Forest offline
2. Random Forest oder Gradient Boosting auf den Merkmalen
3. Stretch: 1D-CNN/GRU auf dem IMU-Fenster, kleines CNN auf einem Belegungsbild des Lidars (Vogelperspektive); Augmentierung gegen Überanpassung (Rauschen, Drehen der Scans)
4. Fusion: Late Fusion der Wahrscheinlichkeiten beider Modelle

## 4. Anomalie plus Klassifikator
Ein Anomalie-Score (Abweichung vom Normalverhalten) allein gäbe zu viele Fehlalarme. Daher: Anomalie als Auslöser, Klassifikator entscheidet, ob es ein Sturz ist.

## 5. Unsicherheit
Kalibrierte Wahrscheinlichkeiten oder kleines Ensemble (Anknüpfung an das Ironman-Unsicherheitsprojekt). Alarm nur bei hoher Sicherheit plus Regungslosigkeit.

## 6. Auswertung für die Jury
- Erkennungsrate und **Fehlalarme pro Stunde**
- Vergleich: nur Lidar, nur IMU, beides, Schwellenwert-Baseline
- Latenz und Rechenlast auf dem Pi

## Technik
- Aktueller Demoaufbau: Nano ESP32 liest den LIS2DH mit nominal 50 Hz und sendet per WLAN/UDP über einen iPhone-Hotspot an den Pi. Die Live-Demo verwendet die regelbasierte Fusion aus [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md). Die Modellideen oben sind mögliche Folgearbeit.
- Lidar: USB am Pi, Scans speichern.
- Auf dem Pi: getrennte Threads/Prozesse für Lidar, UDP-Empfänger und ggf. Wärmebild, die in einen gemeinsamen Zeitpuffer schreiben.
- Inferenz auf dem Pi 5 (Hardware-Fit für Edge-AI-Bewertung zeigen: Latenz, Rechenlast).
