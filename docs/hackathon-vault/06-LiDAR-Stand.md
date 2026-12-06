---
title: LiDAR-Stand
erstellt: 2026-12-05 11:12 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 19:04
tags: [hardware, lidar, test, sensorfusion]
---

# LiDAR-Stand · 05.12.2026

**Der RPLIDAR C1 läuft per USB auf dem Raspberry Pi 5.** Raumkarte, Auswahlrechteck und JSON-Ausgabe wurden auf der Hardware geprüft. Der LiDAR-Hinweis löste zusammen mit dem Wearable im Live-Liegelauf einen Terminalalarm aus. Die gemessene Zeit vom Wearable-Trigger zum Alarm betrug 5,29 s. Der anschließende Sitztest löste laut Berkan keinen neuen Alarm aus. Details in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md).

## Hardwaretest auf dem Raspberry Pi 5

| Prüfschritt | Befund |
| --- | --- |
| Pi und Anzeige | Raspberry Pi OS bootet bis zum Desktop. Bild und Touch am Waveshare funktionieren. SSH vom ThinkPad wurde genutzt. |
| LiDAR über USB | Der Pi erkennt den Adapter als `/dev/ttyUSB0`. `info` meldete Firmware 1.02, `Health: OK` und in fünf Umdrehungen 500–532 Punkte bei 77–80 % gültigen Messpunkten. |
| Raumkarte und Live-Auswertung | Die Raumkarte wurde auf dem Pi aufgenommen. Das Laufprotokoll zeigt etwa 10 Hz sowie einen länglichen, ruhigen Cluster mit LiDAR-Hinweis bei rund 1,01 m. Später meldete die Ausgabe wieder einen kompakten Cluster. Die jeweilige Körperhaltung ist aus diesem Log allein nicht ableitbar. |
| Testfläche | Berkan hat das Rechteck im Plot auf dem Waveshare aufgezogen und bestätigt, dass der eigene Cluster beim Verlassen der Fläche aus der Auswertung verschwand. |
| Gespeicherte Testfläche und JSON-Ausgabe | Das im Plot neu gezeichnete Rechteck wurde in `lidar/area.json` gespeichert und mit `live --no-plot --area-file lidar/area.json --json` geladen. Beim Verlassen der Fläche wechselte `cluster_present` von `true` zu `false` und blieb im gezeigten Ausschnitt dort. `lidar_hint` blieb während dieses Gehtests `false`. Die gezeigten Scans lagen etwa 0,1 s auseinander. |

## Frühere Beobachtungen am Laptop

| Versuch | Beobachtung |
| --- | --- |
| Früher Test im offenen Raum | Ein etwa 0,60 m langer Cluster blieb im Plot, nachdem Berkan die Liegeposition verlassen hatte. Die genaue Quelle blieb offen. Daraufhin wurde die Auswahl eines Rechtecks für die freie Testfläche ergänzt. |
| Früher Sitzversuch mit ausgestreckten Beinen | Die alte Anzeige meldete einen Sturzverdacht, obwohl Berkan saß. Die Anzeige wurde auf die messbaren Eigenschaften des Clusters umgestellt. |
| Aufrecht sitzen mit ausgestreckten Beinen im späteren Aufbau | Rund 40 s durchgehend `kompakter Cluster`, laut Berkan. |
| Liegen im späteren Aufbau | `LiDAR-Hinweis: laenglicher, ruhiger Cluster` erschien laut Berkan. Ein Hardware-Screenshot zeigt einen solchen Hinweis bei 0,81 m. |

Der spätere Sitz-/Liegetest zeigt eine Unterscheidung in dieser konkreten Anordnung. Position, Körperausrichtung, Montagehöhe und Möbel beeinflussen, welcher Teil des Körpers in der Scanebene sichtbar ist. Die Versuche waren qualitative Live-Tests. Für die einzelnen Versuche liegen keine verifizierten Messzeitpunkte vor.

## Was der aktuelle Code macht

1. `scan-room` erstellt aus standardmäßig 40 Umdrehungen eine Hintergrundkarte bei leerer Testfläche. Nach jeder Änderung von Sensorposition, Höhe oder Möblierung in der Testfläche die Karte neu aufnehmen. Bei einem Stuhltest den leeren Stuhl mitkalibrieren.
2. `live --select-area` begrenzt die Auswertung auf das Rechteck im Plot. Das Programm filtert Hintergrund und Punkte näher als 0,40 m am Sensor heraus und gruppiert die übrigen Punkte.
3. Der Live-Status betrachtet den Cluster mit den meisten Punkten und glättet Position und sichtbare Länge über 1,5 s. Zwei relevante Standardwerte sind **mehr als 0,80 m** Clusterlänge und eine Positionsstreuung von **unter 0,08 m**. Bleiben beide Bedingungen mindestens **5 s** erfüllt, zeigt das Programm den LiDAR-Hinweis an. Seit dem Merge von [PR #8](https://github.com/ademragam/roomcue/pull/8) lässt sich auf `main` die Mindestlänge mit `--long-extent` ändern. Mit 0,60 m löste der Live-Liegetest am Pi bei einem Cluster von rund 0,71 m einen Hinweis aus.

Testaufbau: LiDAR waagerecht auf einer festen Unterlage mit bodennaher Scanebene (Zielhöhe ca. 15 cm), seitlich zur freien Fläche. Stuhl und Durchgang möglichst außerhalb des ausgewählten Rechtecks lassen. Einstieg im Repo unter [LiDAR-README](../../environmental/lidar/README.md).

## Zeitstempel im Code und für die Fusion

| Wo | Zeitbasis und Bedeutung |
| --- | --- |
| `live --json` | `t_monotonic_s` verwendet `time.monotonic()` auf dem Pi unmittelbar nach Empfang der vollständigen Umdrehung und vor der Auswertung. Pro Umdrehung kommen außerdem `cluster_present` und `lidar_hint`. Fehlt ein Cluster, werden beide Werte auf `false` gesetzt. |
| `record --label …` | CSV-Spalte `t` ist Unix-Zeit in Sekunden (`time.time()`, mit drei Nachkommastellen ausgegeben). Sie wird nach Übergabe der vollständigen Umdrehung an Python gesetzt. Alle Punkte derselben Umdrehung teilen sich `t` und `rotation`. Die Messpunkte einer Umdrehung entstehen zeitlich verteilt. |
| Geplante Fusion auf dem Pi | Beide Eingänge auf demselben Pi beim Empfang mit derselben monotonen Uhr versehen. Das IMU-Merkmal für die abrupte Bewegung zeitlich vor dem späteren LiDAR-Hinweis erwarten. Für Protokolle können zusätzlich Unix-Zeit und Quell-Zeitstempel gespeichert werden. |

CSV-Prüfung mit simulierten Scans: Bei sechs Umdrehungen hatten alle Punkte derselben Umdrehung jeweils denselben Zeitstempel. `record --seconds` stoppte in einem separaten Kurztest nicht wie erwartet. Aufnahmen bis zur Behebung mit `Strg+C` beenden.

**Live-Fusion:** Der Pi verknüpft den LiDAR-JSON-Stream mit dem LIS2DH-Wearable über UDP. Für den Positivtest legte sich Berkan kontrolliert hin und bewegte den Arm kurz zur Seite.

## GitHub und Übergabe

- [LiDAR-PR #2](https://github.com/ademragam/roomcue/pull/2) ist in `ademragam/roomcue` auf `main` gemergt. Merge-Commit: `82225ab250f22e5ba961ff145f1eec21c2d9089a`. Der Code, die Simulation und die Schnittstellenbeschreibung liegen unter `environmental/lidar/`. Die lokale Raumkarte wird im jeweiligen Aufbau neu erzeugt.
- Der erneute Simulator-Kurztest deckte Geräteinfo, Kalibrierung mit 40 Umdrehungen und Live-Ausgabe ohne Plot ab. Die Live-Ausgabe zeigte Cluster und Ruhezeit. In diesem kurzen Lauf erschien kein LiDAR-Hinweis. Der Hinweis beim Liegen stammt aus dem separaten Hardwaretest.
- [Spatial-Processing-PR #4](https://github.com/ademragam/roomcue/pull/4) ist auf `main` gemergt (Feature-Commit `99d9af3`). `--area-file lidar/area.json` speichert die im Plot gezogenen Grenzen in Metern und lädt sie für den Betrieb ohne Plot. `--json` gibt den [LiDAR-Status](https://github.com/ademragam/roomcue/blob/main/docs/environmental-to-pi.md) maschinenlesbar aus. Im Test wurde die Auswahl gespeichert und geladen. Im Simulator liefen 134 Umdrehungen mit 15 Hinweis-Ausgaben. Speichern, Laden und der Präsenzwechsel ohne Plot sind am realen Pi bestätigt.
- Vorschlag für die gemeinsame Fusion: Empfangszeit je Stream auf dem Pi monoton erfassen. IMU-Bewegungsereignis puffern und mit dem späteren LiDAR-Hinweis abgleichen. Die LiDAR-Regel wartet bereits 5 s auf einen länglichen, ruhigen Cluster. Das Fusionsfenster muss diese Verzögerung berücksichtigen.
- Der Positivtest und die Sitz-Gegenprobe sind abgeschlossen. Raythink bleibt optional. Als möglicher Einsatz ist eine Wärmebeobachtung in derselben Zone vorgesehen.

- Aktuelle Auswertung und Wiederholung: [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md) und [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md).
