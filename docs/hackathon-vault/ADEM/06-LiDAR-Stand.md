---
title: LiDAR-Stand
erstellt: 2026-12-05 11:12 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 17:43
tags: [hardware, lidar, test, sensorfusion]
---

# LiDAR-Stand · 05.12.2026, 11:12 Uhr MEZ

> **Historische Übergabe.** Aktueller Einstieg: [08-Agenten-Uebergabe](../08-Agenten-Uebergabe.md). WLAN-Firmware und LiDAR-Schwelle sind auf `main`. Die Live-Demo auf dem Pi hat im kontrollierten Liegeversuch nach 5,29 s einen Terminalalarm ausgegeben. Die Details und der Startbefehl stehen in der aktuellen Übergabe.

**Der RPLIDAR C1 liefert über USB echte Live-Daten am Laptop.** Kalibrierung, Live-Plot, Auswahl der Testfläche und der LiDAR-Hinweis wurden im Hackathon-Raum ausprobiert. Die gemeinsame Sturzentscheidung mit dem Wearable steht noch aus.

## Was im Raum beobachtet wurde

| Versuch | Beobachtung |
| --- | --- |
| Früher Test im offenen Raum | Ein etwa 0,60 m langer Cluster blieb im Plot, nachdem Berkan die Liegeposition verlassen hatte. Die genaue Quelle blieb offen. Daraufhin wurde die Auswahl eines Rechtecks für die freie Testfläche ergänzt. |
| Früher Sitzversuch mit ausgestreckten Beinen | Die alte Anzeige meldete einen Sturzverdacht, obwohl Berkan saß. Die Anzeige wurde auf die messbaren Eigenschaften des Clusters umgestellt. |
| Aufrecht sitzen mit ausgestreckten Beinen im späteren Aufbau | Rund 40 s durchgehend `kompakter Cluster`, laut Berkan. |
| Liegen im späteren Aufbau | `LiDAR-Hinweis: laenglicher, ruhiger Cluster` erschien laut Berkan. Ein Hardware-Screenshot zeigt einen solchen Hinweis bei 0,81 m. |

Der spätere Sitz-/Liegetest zeigt eine Unterscheidung in dieser konkreten Anordnung. Position, Körperausrichtung, Montagehöhe und Möbel beeinflussen, welcher Teil des Körpers in der Scanebene sichtbar ist. Die Versuche waren qualitative Live-Tests. Für die einzelnen Versuche liegen keine verifizierten Messzeitpunkte vor.

## Was der aktuelle Code macht

1. `scan-room` erstellt aus standardmäßig 40 Umdrehungen eine Hintergrundkarte bei leerer Testfläche. Nach jeder Änderung der Sensorposition oder -höhe die Karte neu aufnehmen.
2. `live --select-area` begrenzt die Auswertung auf das Rechteck im Plot. Das Programm filtert Hintergrund und Punkte näher als 0,40 m am Sensor heraus und gruppiert die übrigen Punkte.
3. Der Live-Status betrachtet den Cluster mit den meisten Punkten und glättet Position und sichtbare Länge über 1,5 s. Zwei relevante Standardwerte sind **mehr als 0,80 m** Clusterlänge und eine Positionsstreuung von **unter 0,08 m**. Bleiben beide Bedingungen mindestens **5 s** erfüllt, zeigt das Programm den LiDAR-Hinweis an.

Testaufbau: LiDAR waagerecht auf einer festen Unterlage mit bodennaher Scanebene (Zielhöhe ca. 15 cm), seitlich zur freien Fläche. Stuhl und Durchgang möglichst außerhalb des ausgewählten Rechtecks lassen. Einstieg im Repo unter [LiDAR-README](thermalguard/environmental/lidar/README.md).

## Zeitstempel im Code und für die Fusion

| Wo | Zeitbasis und Bedeutung |
| --- | --- |
| `live` | `time.monotonic()` auf dem ausführenden Rechner nach der Verarbeitung der aktuellen Umdrehung. Dient für Aktualisierungsrate, Glättung und Ruhezeit. Der Live-Hinweis erscheint im Plot bzw. Terminal. |
| `record --label …` | CSV-Spalte `t` ist Unix-Zeit in Sekunden (`time.time()`, mit drei Nachkommastellen ausgegeben). Sie wird nach Übergabe der vollständigen Umdrehung an Python gesetzt. Alle Punkte derselben Umdrehung teilen sich `t` und `rotation`. Die Messpunkte einer Umdrehung entstehen zeitlich verteilt. |
| Geplante Fusion auf dem Pi | Beide Eingänge auf demselben Pi beim Empfang mit derselben monotonen Uhr versehen. Das IMU-Merkmal für die abrupte Bewegung zeitlich vor dem späteren LiDAR-Hinweis erwarten. Für Protokolle können zusätzlich Unix-Zeit und Quell-Zeitstempel gespeichert werden. |

CSV-Prüfung mit simulierten Scans: Bei sechs Umdrehungen hatten alle Punkte derselben Umdrehung jeweils denselben Zeitstempel. `record --seconds` stoppte in einem separaten Kurztest nicht wie erwartet. Aufnahmen bis zur Behebung mit `Strg+C` beenden.

**Offen zur Fusion:** Der Pi verknüpft die Sensorströme noch nicht. Die Wearable-Anbindung ist noch nicht bestätigt, da der passende BNO055-Gegenstecker fehlt. Der nächste gemeinsame Test vergleicht ruhiges Sitzen mit einem kontrolliert simulierten Sturzablauf. Ruhiges Sitzen soll auch bei einem möglichen LiDAR-Hinweis ohne passendes Wearable-Ereignis stumm bleiben.

## GitHub und Übergabe

- [LiDAR-PR #2](https://github.com/ademragam/roomcue/pull/2) ist in `ademragam/roomcue` auf `main` gemergt. Merge-Commit: `82225ab250f22e5ba961ff145f1eec21c2d9089a`. Der Code, die Simulation und die Schnittstellenbeschreibung liegen unter `environmental/lidar/`. Die lokale Raumkarte wird im jeweiligen Aufbau neu erzeugt.
- Der erneute Simulator-Kurztest deckte Geräteinfo, Kalibrierung mit 40 Umdrehungen und Live-Ausgabe ohne Plot ab. Die Live-Ausgabe zeigte Cluster und Ruhezeit. In diesem kurzen Lauf erschien kein LiDAR-Hinweis. Der Hinweis beim Liegen stammt aus dem separaten Hardwaretest.
- Die Rechteckauswahl braucht aktuell das Plotfenster. Für den Pi fehlen noch eine konfigurierbare Testfläche für den Betrieb ohne Plot und eine maschinenlesbare Ausgabe für die Fusion.
- Vorschlag für die gemeinsame Fusion: Empfangszeit je Stream auf dem Pi monoton erfassen. IMU-Bewegungsereignis puffern und mit dem späteren LiDAR-Hinweis abgleichen. Die LiDAR-Regel wartet bereits 5 s auf einen länglichen, ruhigen Cluster. Das Fusionsfenster muss diese Verzögerung berücksichtigen.
- Nächste Branches von GitHub-`main`: `feat/spatial-processing` für die Ausgabe der LiDAR-Merkmale an die Pi-Fusion, bei Bedarf `feat/raythink-ex100` für die Wärmebildkamera.
