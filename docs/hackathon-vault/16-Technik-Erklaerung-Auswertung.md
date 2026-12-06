---
title: RoomCue · Technik einfach erklärt und Auswertung
zuletzt_aktualisiert: 2026-12-06 11:45
tags: [hackathon, pitch, jury, technik, auswertung]
---

# RoomCue · Technik einfach erklärt und Auswertung

Spickzettel für Pitch und Jury, Stand 06.12. vormittags. Demo-Konfiguration und Tests stehen in [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md), kurze Jury-Antworten in [14-Jury-Fragen](14-Jury-Fragen.md), die Methodik der Auswertung in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).

## 1. Hardware

| Teil | Was es ist | Was es liefert |
|---|---|---|
| RPLIDAR C1 | 2D-Laserscanner, liegt am Boden und dreht sich 360° | etwa 10 Scans/s: Abstand je Winkel in **einer waagerechten Ebene** knapp über dem Boden |
| Armband: Nano ESP32 + **LIS2DH** | Beschleunigungssensor (**Accelerometer**), 3 Achsen, kein Gyroskop | nominell 50 Samples/s (x, y, z in m/s²) per WLAN/UDP an den Pi |
| Raspberry Pi 5 | Rechner für alles | Fusion, Regel, KI, Dashboard, Ton |
| Lautsprecher DFRobot FIT0449 an GPIO 18 | Alarmton | 8 Pieptöne mit 2 kHz, etwa 5 s |

- **Kein KI-Beschleuniger (NPU) nötig.** Das Modell rechnet auf der CPU des Pi in 0,32 ms (Median) bzw. höchstens 0,62 ms pro Fenster.
- **Ohne Internet:** Das iPhone stellt nur das Funknetz Armband ↔ Pi. Es gibt keine Cloud, und das Dashboard läuft auf dem Pi. Beweis für die Jury: am iPhone die mobilen Daten ausschalten. *(Das ist noch nicht formal getestet, siehe [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md) §4.)*

## 2. LiDAR: das Zuhause einlernen

1. **Raumkarte** (`room_map.npz`): Der leere Raum wird einmal gescannt und gespeichert. Das ist der Hintergrund: Wände, Möbelbeine.
2. **Bodenzone** (`area.json`): Nur in dieser Fläche wird gesucht. Bett und Sofa liegen außerhalb, Liegen dort ist normal.
3. **Im Betrieb:** Neue Punkte in der Zone, die nicht zur Raumkarte gehören, bilden einen **Cluster**, das ist die Person. Daraus werden berechnet:
   - **Länge** (`cluster_extent_m`): stehend etwa 0,3 m (Knöchel), liegend quer 0,8–1,5 m
   - **Ruhezeit** (`cluster_still_s`)
4. **Warum am Boden:** Nur in dieser Höhe ist der Unterschied zwischen Stehen (zwei Knöchel) und Liegen (langer Umriss) am größten. Auf Tischhöhe wäre eine gestürzte Person unsichtbar.
5. **Datenschutz:** Es entstehen keine Bilder und keine Gesichter, nur Abstände in einer Linie. Deshalb eignet es sich auch für Bad und Schlafzimmer.

**Pitch:** „Beim Einrichten scannt RoomCue einmal den leeren Raum und merkt sich, wie das Zuhause normal aussieht. Danach sieht es nur, was neu dazukommt, also die Person, und ob sie steht oder am Boden liegt.“

### Grenze: Lage zum LiDAR (Verdeckung)

Das LiDAR sieht nur die ihm zugewandte Seite.

| Lage zum LiDAR | Sichtbar | Länge |
|---|---|---|
| quer (Körperseite zum LiDAR) | ganze Seite | 1,0–1,5 m |
| längs, Füße zum LiDAR | nur Füße | etwa 0,3 m, wie Stehen |
| längs, Kopf zum LiDAR | Kopf/Schultern | etwa 0,4–0,5 m |

- Live-Seitenlage 10:04: 1,47 m (quer). In den Aufnahmen lag die Seitenlage nur bei 0,37–0,54 m, was am Zusammenkrümmen **oder** an der Richtung liegen kann. Die Richtung wurde nicht protokolliert.
- **Demo:** quer zum LiDAR hinlegen.
- **Lösung:** LiDAR in eine Ecke, zweites LiDAR aus einem anderen Winkel, oder Clusterform als Merkmal (zwei Füße gegenüber einem zusammenhängenden Körper).

## 3. Armband

- Der Sensor misst immer auch die **Schwerkraft**. Im Ruhezustand sind das 1 g nach unten, daraus ergibt sich die **Neigung des Handgelenks**.
- Merkmale pro 2-s-Fenster:
  - **Spitze** (`peak_g`, maximaler Beschleunigungsbetrag in g)
  - **Unruhe** (`variation_g`)
  - **Richtung x/y/z**
- **Wichtig:** Die Achsen gehören zum Armband, nicht zum Körper. Das Armband weiß nicht, wo die Hand im Raum ist, und auch nicht, wie der Rest des Körpers liegt. Die Drehung um die senkrechte Achse ist ohne Gyroskop oder Kompass unsichtbar.
- Gleiche Handgelenk-Neigung bedeutet gleiche Zahlen, egal ob man liegt oder steht. Beispiel:

| Situation | y | z |
|---|---|---|
| Seitenlage | +0,37 | −0,90 |
| Handy halten im Stehen | +0,26 | −0,96 |
| Arm hängt | −0,84 | −0,54 |

## 4. Baseline (feste Regeln, keine KI)

| Regel | Liegen erkannt | Fehlalarme |
|---|---|---|
| Armband: Beschleunigungsspitze > 3 g | allein kein Alarm, nur Auslöser der Live-Regel | – |
| LiDAR-Hinweis: > 0,6 m und ≥ 5 s still | 2/6 (Seitenlage 0/3) | 0/9 |
| Live-Regel: 3 g, dann innerhalb 8 s LiDAR-Hinweis | **0/6** | 0/9 |

Bei den sechs kontrollierten Liegephasen löste die Live-Regel nicht aus. In der Live-Demo löste sie nach einem absichtlich ausgelösten Armausschlag ungefähr sechs Sekunden später aus (10:49:56).

## 5. KI

- **Modell:** logistische Regression, 8 Merkmale (LiDAR-Länge, Ruhezeit, „LiDAR sieht nichts“, Spitze, Unruhe, Richtung x/y/z). Jedes Merkmal bekommt ein gelerntes Gewicht, das Ergebnis ist ein Wert von 0 bis 100 %. Das Modell steckt als JSON-Datei mit den Gewichten auf dem Pi.
- **Training:** 23 markierte Läufe (Marker B/E/A), 582 Fenster, davon 82 Liegen. Ein Fenster zwischen E und A eines Liegelaufs gilt als „Liegen“, alles andere als „harmlos“.
- **Live:**
  1. Jede Sekunde wird ein Fenster von 2 s bewertet.
  2. 3 Fenster hintereinander ≥ 0,6 ergeben „On floor“.
  3. Bleibt die Person weitere 15 s am Boden, kommt der Alarm mit Ton.
  4. 2 Fenster unter 0,6 bedeuten „aufgestanden“.
- **Gewichte (standardisiert):**
  - LiDAR-Länge +3,94 (am stärksten)
  - Unruhe −2,2
  - Richtung y +1,72, z −1,89
  - „LiDAR sieht nichts“ −1,88

### Ergebnisse (zurückgehaltene Runden, Person A)

| Verfahren | Liegen erkannt | Fehlalarme | Bei Person B (Modell nur auf Person A) |
|---|---|---|---|
| Live-Regel | 0/6 | 0/9 | 0/2 Liegen |
| KI, nur LiDAR | 6/6 | 6/9 | 2/2, 2/3 Fehlalarme |
| KI, nur Armband | 5/6 | 6/9 | 2/2, 1/3 |
| KI, beide Sensoren **ohne** Handgelenk-Richtung | 6/6 | 6/9 | 2/2, 2/3 |
| Nur Armband ohne Richtung | 6/6 | 9/9 | 2/2, 3/3 |
| **KI, beide Sensoren (Demo)** | **6/6** | **2/9** (beide Stuhl) | 2/2, 2/3 |
| + 15-s-Langlieger-Regel (Live-Code) | – | **0/15** | – |
| Andersrum: nur auf Person B trainiert, an Person A getestet | 2/6 | 0/9 | – |

- **Die Handgelenk-Richtung ist der eigentliche Beitrag des Armbands.** Ohne sie steigen die Fehlalarme von 2 auf 6 von 9. Ihr Nachteil: Eine gedrehte Hand im Stehen sieht aus wie Liegen.
- Die Ablation „ohne Richtung“ wurde am 06.12. ca. 11:20 mit derselben Auswertung gerechnet wie [stresstest-20261206.py](ml-auswertung/stresstest-20261206.py). Die Zeilen „alle 8“ und „nur LiDAR“ reproduzieren die bekannten Zahlen.
- Stresstest: Ein so gutes Ergebnis kommt bei zufällig vertauschten Labels nur in 0,3 % der Fälle vor (p = 0,003). Live und offline ist der Score in 661/661 Fenstern gleich.

**Pitch:** „Die feste Regel erkannte keine der sechs kontrollierten Liegephasen. Das Modell aus beiden Sensoren erkannte sechs von sechs in den zurückgehaltenen Aufnahmen und meldete zwei von neun Alltagsläufen. Mit der 15-Sekunden-Regel gab es im separaten Replay der 15 Alltagsaufnahmen keinen Alarm. Und das alles lokal auf dem Pi in 0,3 Millisekunden.“

## 6. Warum Sitzen und Halten Fehlalarme geben

| Situation | LiDAR | Handgelenk | KI |
|---|---|---|---|
| Stuhl, Hände auf den Oberschenkeln (live) | 0,66 m (Stuhlbeine + Füße) | Uhr schräg oben, z +0,68 (wie Rückenlage) | 72–78 % |
| Handy halten im Stehen (live) | 0,30 m | wie Seitenlage | 82 % |

Kern: Das LiDAR sieht nur eine Linie am Boden, das Armband nur ein Handgelenk. Niemand misst, wo der Kopf ist.

## 7. Warum es bei Person B schlechter war

Median in der Haltephase:

| Haltung | Person A y / z | Person B y / z | KI bei Person B |
|---|---|---|---|
| Rückenlage | ≈ 0 / +1,0 | −0,94 / −0,34 | 100 % ✅ |
| Seitenlage | +0,36 / −0,93 | +0,78 / −0,54 | 100 % ✅ |
| Stuhlsitzen | −0,24 / +0,94 | −0,86 / −0,50 | 91 % ❌ |
| Bodensitzen | −0,08 / +1,0 | −0,97 / ≈ 0 | 97 % ❌ |

- Bei Person B zeigt y fast immer nach unten, sogar in der Rückenlage. Das Armband saß also **anders am Handgelenk**, verdreht oder anders herum, oder er hielt den Arm grundlegend anders.
- Liegen wurde trotzdem erkannt, weil er lang lag (LiDAR 1,27–1,29 m). Sitzen kippte aber auf „Liegen“, weil das gelernte Merkmal für harmloses Sitzen (bei Person A zeigt die Uhr dabei nach oben) fehlte.
- **Lösung:**
  - feste Trageweise mit Markierung
  - Kalibrierung beim Anlegen (kurz mit hängendem Arm stehen, Werte darauf beziehen)
  - mehr Personen im Training
  - Sensor am Rumpf
- **Demo:** Person A trägt das Armband genau wie bei den Aufnahmen.

## 8. Optimierungspotenzial

| Maßnahme | Hilft gegen | Aufwand |
|---|---|---|
| Mehr Stuhl-Aufnahmen, verschiedene Handhaltungen | Stuhl-Fehlalarm (Werte unterscheiden sich tatsächlich) | gering |
| Mehr Personen + Kalibrierung | Person B-Problem, Fremde | gering bis mittel |
| Vorgeschichte 10–20 s („ist runtergegangen“) | Handy halten im Stehen | mittel (neue Merkmale) |
| Clusterform (zwei Füße, Stuhlbeine, ein Körper) | Stehen, Stuhl, Längs-Liegen | mittel |
| Zweites LiDAR oder Ecke | Verdeckung längs | Hardware |
| Sensor am Rumpf, Wärmebild (Track 1) | Höhe/Oberkörper, alles oben | Hardware |

**Wichtig:** Beim Handy in der Hand helfen mehr Aufnahmen derselben Art kaum, denn die Werte sind fast identisch mit einer kurzen Seitenlage. Dort braucht es neue Information.

**Jury:** „Mehr Sitzbeispiele könnten Stuhl-Fehlalarme reduzieren. Das müssen wir mit neuen Aufnahmen überprüfen. Beim Handy in der Hand sieht es für unsere Sensoren fast gleich aus wie eine zusammengekrümmte Seitenlage. Dort hilft nur mehr Information: ob jemand runtergegangen ist, die Form am Boden oder ein Sensor am Rumpf.“
