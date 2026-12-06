---
title: Teststand LiDAR und Wearable
erstellt: 2026-12-05 15:43 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-05 23:45
tags: [hardware, lidar, wearable, sensorfusion, test]
---

# Teststand SilentGuard · 2026-12-05 19:04 MEZ

**Live-Fusion auf dem Pi bestätigt.** Positivlauf mit Terminalalarm nach 5,29 s und anschließende Sitz-Gegenprobe ohne neuen Alarm laut Berkan.

## Bestätigte Befunde

| Zeitpunkt (MEZ) | Test | Ergebnis |
| --- | --- | --- |
| Bis 14:39 | Pi, Anzeige und LiDAR | Pi bootet. Waveshare-Bild und Touch sowie SSH vom ThinkPad funktionieren. RPLIDAR C1 per USB mit `Health: OK`, Live-Auswertung um 10 Hz. Raumkarte und gezeichnetes Rechteck gespeichert. JSON ohne Plot lädt das Rechteck und meldet das Verlassen der Fläche. Siehe [06-LiDAR-Stand](06-LiDAR-Stand.md). |
| 14:43–15:08 | Sitz-/Liegeaufnahmen | Fünf LiDAR-Rohaufnahmen mit zwei Liegepositionen und drei Sitzversuchen, darunter ein Stuhltest mit ausgestreckten Beinen. Offline lieferte 0,60 m bei fünf Sekunden Ruhe Hinweise in 2 von 2 Liegeaufnahmen und 0 von 3 Sitzaufnahmen. Der Stuhltest hatte eine eigene Karte mit leerem Stuhl. 0,70 m verpasste einen Liegeversuch. |
| Ca. 15:20 | LIS2DH am Pi | Der defekte BNO055 wurde durch den LIS2DH (SEN0224) ersetzt. Nano per USB als `/dev/ttyACM0`; LiDAR als `/dev/ttyUSB0`. LIS2DH am Nano über I²C bei `0x18`, ±8 g. Der Pi-Recorder speicherte in 15 s 754 Samples, 0 übersteuerte Werte, 1 Sample-Überlauf und 0 fehlerhafte Zeilen. |
| 15:27:58 | Erste Parallelaufnahme | 277 LiDAR-Scans und 1.263 Wearable-Samples. LiDAR meldete durchgehend `cluster_present: true`, daher war kein Eintritt auswertbar. Danach wurde die Raumkarte neu aufgenommen und die Testfläche neu markiert. Im leeren Rechteck erschien `niemand`. |
| 15:39:33 | Zweite Parallelaufnahme | 277 LiDAR-Scans und 1.263 Wearable-Samples, 0 Übersteuerungen und 0 gemeldete Überläufe. LiDAR zeigt `false → true → false`; `lidar_hint` blieb beim Gehtest `false`. |
| Ca. 16:01 | Live-Test mit 0,60 m | Beim Sitzen mit hochgelegten Füßen erschien `niemand`. Beim anschließenden Liegen meldete der Pi einen länglichen, ruhigen Cluster von rund 0,71 m und gab über 23 aufeinanderfolgende Scans einen LiDAR-Hinweis aus. |
| Vor ca. 16:57 | Neuer LiDAR-Aufbau | LiDAR umgestellt, neue Raumkarte aufgenommen und Testfläche neu markiert. Der Leer-/Eintritts-/Austrittscheck wurde als erfolgreich gemeldet. |
| Ca. 16:57 | Einzelnes WLAN-Paket | Pi im iPhone-Hotspot unter `192.0.2.2`, Nano unter `192.0.2.4`. Der Pi empfing auf UDP-Port 5005 eine vollständige Zeile mit sechs CSV-Feldern. |
| Ca. 17:00 | Neustart mit Powerbank | Nach dem Umstecken kam wieder ein gültiges Paket vom Nano an. Die Nano-Laufzeit sprang von `235654` auf `26956` ms zurück. Damit ist der Empfang nach dem Neustart an der Powerbank bestätigt. |

## Zweite Parallelaufnahme

- Dateipaar im Ordner `~/lidar-probe/` auf dem ThinkPad: `lidar-sync-20261205-153933.jsonl` und `wearable-sync-20261205-153933.csv`. Die Zeit im Dateinamen bezeichnet den Start des Durchlaufs.
- Beide Dateien enthalten `t_monotonic_s` vom selben Pi. Die gemeinsame Zeitabdeckung beträgt rund 22,6 s. Relative Angaben hier beziehen sich auf den ersten LiDAR-Scan.
- Bei **+19,885 s** erkennt der LiDAR den Eintritt. Etwa **1,05 s davor** liegt eine deutliche Änderung des Beschleunigungsvektors zwischen zwei Wearable-Samples (Betrag der Änderung 7,34 m/s²). Der zeitliche Abstand beschreibt diese Aufnahme und enthält die Unterschiede zwischen Armbewegung, Betreten der Scanfläche und Empfangszeit.
- Bei **+27,376 s** meldet der LiDAR wieder eine leere Fläche. Zu diesem Zeitpunkt war die 25-s-Wearable-Aufnahme bereits beendet. Ein sensorübergreifender Vergleich des Austritts steht deshalb aus.

## LiDAR-Schwelle und Live-Test

- Die Länge kann auf `main` mit `--long-extent METRES` gewählt werden. Ohne Parameter bleibt der Standard 0,80 m. Der Pi-Live-Test nutzte `--long-extent 0.60` und die bestehende Regel von fünf Sekunden Ruhe. [PR #8](https://github.com/ademragam/roomcue/pull/8)
- Die 0,60 m sind ein Testwert für diesen Aufbau. Aufgezeichnete Liegecluster lagen je nach Ausrichtung grob zwischen 0,64 und 0,72 m. Lage des Sensors, Scanebene, Ausrichtung der Person und Abgrenzung der Testfläche beeinflussen die sichtbare Länge.
- Offline wurden mit 0,60 m beide Liegeaufnahmen und keiner der drei Sitzversuche als LiDAR-Hinweis erkannt. Live bestätigt sind ein Sitzversuch mit hochgelegten Füßen ohne Hinweis und ein Liegeversuch mit Hinweis.

## Früherer lokaler Alarm-Replay

1. **Wearable-Ereignis:** Im Replay-Prototyp zählt eine Änderung des Beschleunigungsvektors um mindestens 6,0 m/s² zwischen gültigen aufeinanderfolgenden Samples als Bewegung. Die Samples müssen aus derselben Nano-Sitzung stammen und höchstens 0,1 s auseinanderliegen. Geclippte Samples oder Sensorüberläufe unterbrechen den Vergleich.
2. **Verknüpfung:** Ein LiDAR-Hinweis bei erkanntem Cluster löst einen Sturzverdacht aus, wenn in den vorherigen zwölf Sekunden ein Wearable-Ereignis lag. Ein durchgehender Hinweis erzeugt nur eine Meldung. Die Werte 6,0 m/s² und zwölf Sekunden sind vorläufige Einstellungen für den Test.
3. **Prüfstand:** Beide vorhandenen USB-Gehläufe ergaben beim Replay null Alarme. Simulierte Ereignisse bestätigten einen Alarm bei passender Reihenfolge, die Unterdrückung doppelter Meldungen und den Ausschluss fehlender oder veralteter Bewegungssignale.
4. Diese frühere Regel wurde durch den aktuellen Fusionskern abgelöst. Die späteren Replay- und Hardwaretests stehen unten.

## Erste gemeinsame WLAN-Aufnahmen

- Das iPhone stellt den gemeinsamen **2,4-GHz-Hotspot** mit aktivierter Option „Kompatibilität maximieren“. Aktuell sendet der Nano unter **`192.0.2.4`** an **`192.0.2.2:5005` (UDP)**. Nach erneutem Netzwechsel die Pi-IP prüfen.
- Der Pi empfing vor dem Wechsel auf die Powerbank das Sample `235654,0.706,-2.903,9.767,0,0`. Nach dem Neustart an der Powerbank empfing er `26956,9.611,-2.981,0.549,0,0`. Die letzten beiden Felder sind die Qualitätsflags. Sie waren in beiden Paketen 0.
- Für beide 35-s-Durchläufe wurden UDP-Pakete bei Empfang auf dem Pi mit `time.monotonic()` gestempelt. Das lokale Datum im Dateinamen bezeichnet den Aufnahmestart. Relative Sekunden unten beginnen beim ersten Wearable-Sample. Der geplante `timeout -s INT 35s` erklärt Exit 124 im LiDAR-Prozess.

| Lauf-ID | Ablauf | LiDAR-Scans | Hinweis aktiv | Zeitlicher Befund |
|---|---|---:|---:|---|
| `20261205-170740` | Liegen | 327 | 17 | Erster LiDAR-Scan bei +2,3 s. Hinweis ab +33,1 s bis zum letzten Scan. Aufstehzeit nicht dokumentiert. |
| `20261205-171109` | Zügig hinsetzen, Beine ausstrecken, sitzen, rausgehen | 328 | 0 | 1.770 gültige Wearable-Samples. Cluster +6,9 bis +9,9 s und +22,9 bis +26,0 s. |

Die Dateien heißen `lidar-wlan-<Lauf-ID>.jsonl` und `wearable-wlan-<Lauf-ID>.csv`. Beide Paare liegen im Pi-Checkout `~/thermalguard`. Eine ThinkPad-Kopie des Liegelaufs liegt in `~/lidar-probe/`. Die CSV enthält die sechs Wearable-Felder plus `t_monotonic_s,nano_session`. Die Paketverlustrate wurde nicht separat bestimmt.

## GitHub und lokale Arbeitsstände

| Ort | Geprüfter Stand |
|---|---|
| GitHub `main` | Zuletzt geprüft bei `9c07d71`. [WLAN-Firmware #7](https://github.com/ademragam/roomcue/pull/7), [LiDAR-Schwelle #8](https://github.com/ademragam/roomcue/pull/8) und [Pi-Fusion #10](https://github.com/ademragam/roomcue/pull/10) sind gemergt. |
| WLAN-Testnotiz | [PR #11](https://github.com/ademragam/roomcue/pull/11) auf `main` gemergt (`9c07d71`). Enthält die Testzusammenfassung. |
| Pi und Nano | WLAN-Build auf Powerbank und LiDAR mit 0,60 m auf der Hardware bestätigt. Exakter Pi-HEAD und geflashter Firmware-Commit wurden nicht ermittelt. Gemeinsame Aufnahme lief als Terminalblock. |
| ThinkPad-Hauptcheckout | Beim Push-Check stand die lokale Arbeitskopie auf `589c9d6` mit älteren lokalen Änderungen. Älteren Stand lokal auf `chore/local-lidar-snapshot` bei `d2d68ce` gesichert. |
| Pi-Fusion | Offline-Kern auf `main`: 3 g, 8 s, frische Streams (höchstens 1 s) und ansteigender LiDAR-Hinweis bei erkanntem Cluster. Live-Runner auf dem Pi getestet und als [PR #13](https://github.com/ademragam/roomcue/pull/13) veröffentlicht. GitHub-Commit `2ba07c3`, lokaler Commit `1b14b20`. |

Nächster Lauf und Zuständigkeiten: [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md).

## Wiederholungen und aktueller Live-Test

| Lauf | Beobachtung |
|---|---|
| `20261205-175319` | 327 LiDAR-Scans, 1.769 Wearable-Samples. LiDAR-Hinweis bei +17,82 s, maximal 1,48 g. |
| `20261205-175642` | 327 Scans, 1.770 Samples. Trigger bei +5,51 s, +6,09 s, +6,32 s und +13,49 s. LiDAR-Hinweis bei +17,95 s. Bei durchgehend frischen Streams blockiert das erste 8-s-Fenster den Trigger knapp vor seinem Ablauf. Für diesen Lauf wurde kein Alarm-Replay bestätigt. |
| `20261205-175910` | 328 Scans, 1.771 Samples. Im Replay mit dem gemergten Kern genau ein `Sturzverdacht` bei +18,620 s, nach dem Trigger bei +18,082 s. Differenz 0,538 s. Die beiden Rohdateien liegen auf dem Pi und dem ThinkPad (`~/lidar-probe/`). Der Replay von `170740` blieb ohne Alarm. |
| Hotspot-Unterbrechung | Nach Rückkehr des Hotspots kamen drei gültige UDP-Pakete von `192.0.2.4` auf Port 5005 an. |
| Live-Positivtest gegen 19:00 MEZ | Nach kontrolliertem Hinlegen und einer kurzen Armbewegung gab der Pi `Sturzverdacht` aus. Pi-monotone Zeiten 26080,092155077 s (Wearable) und 26085,384830502 s (LiDAR/Alarm). Differenz 5,292675425 s. |
| Live-Sitz-Gegenprobe | Kurz nach dem Positivtest mit ausgestreckten Beinen. Laut Berkan kam kein weiterer Alarm. |

Die Live-Regel verarbeitet nur frische Streams (höchstens eine Sekunde alt), eine Beschleunigungsflanke über 3 g und eine anschließende LiDAR-Hinweisflanke innerhalb von acht Sekunden. Die Tests bestätigen den aktuellen Demoaufbau. Erkennungsrate und Fehlalarmrate unter Alltagsbedingungen wurden nicht ermittelt.

## Spätere gemeinsame ML-Aufnahmereihe

Am 5. Dezember ab 21:35 MEZ wurden acht neue LiDAR-/Wearable-Paare mit zusätzlicher Clusterlänge und Ruhezeit aufgezeichnet. Diese Reihe umfasst einen Gehlauf zum Training, ruhiges Sitzen und Stehen zum erweiterten Training sowie separate Testläufe für Gehen, Sitzen, Bücken, Aufheben und kontrolliertes Hinlegen. Lauf-IDs, Datenlücken, z-Score, Isolation Forest und offene Validierung stehen in [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md).

## Markierter Probelauf und Wearable-Diagnose

Der markierte Probelauf am Pi ist bestanden: 50,6 Hz, 31/31 saubere Fenster, 0,08 s größte Lücke und alle drei Marker. Nach einem Wearable-Ausfall wurde der LIS2DH per USB-Diagnose zunächst nicht und anschließend wieder bei 0x18 erkannt. Der anschließende Lauf an Powerbank und WLAN war erfolgreich. Als Nächstes folgt der erste markierte Rückenlage-Lauf aus Runde 1. [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md)
