---
title: SilentGuard · ML-Datenerhebung und Auswertung
erstellt: 2026-12-05
zuletzt_aktualisiert: 2026-12-06 00:47
tags: [hackathon, silentguard, ml, daten, lidar, wearable, auswertung]
---

# SilentGuard · ML-Datenerhebung und Auswertung

**Stand 5. Dezember 2026, 22:07 MEZ.** Acht gemeinsame Aufnahmen wurden auf dem Pi erstellt, auf den ThinkPad kopiert und offline ausgewertet. Das Training mit Gehen, Sitzen und Stehen senkte die z-Score-Spitze des separaten Sitztests von **77,12 auf 2,26**. Im erweiterten Vergleich lag kontrolliertes Hinlegen bei beiden Modellen vorn, aber die Spitzen von Hinlegen und Aufheben lagen eng beieinander. Die Ergebnisse reichen für einen Vergleich der Modelle in diesem Aufbau. Eine validierte Alarmschwelle, Sturzerkennungsrate oder Fehlalarmrate lässt sich daraus noch nicht ableiten.

Der Live-Demoablauf steht in [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md). Die Auswertung hier ist offline. Die Live-Fusion verwendet weiterhin die regelbasierte Folge aus Wearable-Spitze und anschließendem LiDAR-Hinweis.

## 1. Aufbau und Aufnahmeprotokoll

- **Umgebung:** RPLIDAR C1 per USB am Raspberry Pi 5. Der LiDAR stand bodennah auf einer festen Unterlage am Rand der freien Fläche. Die waagerechte Scanebene bestimmt, welche Teile von Beinen oder Körper sichtbar sind. Die gemessene Clusterausdehnung ist der Abstand der am weitesten voneinander entfernten sichtbaren Punkte in dieser Ebene, geglättet über das Trackingfenster.
- **Wearable:** LIS2DH am Handgelenk, angeschlossen an den Nano ESP32. Der Nano lief an der Powerbank und sendete nominal ca. 50 Hz per WLAN/UDP an den Pi. Letzte bestätigte Adresse im iPhone-Hotspot war `192.0.2.2:5005`.
- **Testfläche:** Fester Roll-Bürostuhl, freier Gehweg und ausreichend Liegefläche im gespeicherten Rechteck. Beim Umbau zuerst die Hintergrundkarte mit leerem Stuhl aufnehmen, dann das Rechteck speichern. Zwischen den vergleichbaren Läufen Stuhl, Mobiliar, LiDAR-Position und Wearable-Platzierung beibehalten. Im leeren Bereich sollte der Plot `niemand` melden.
- **Aufnahme:** Pro Versuch 35 Sekunden. Ungefähr fünf Sekunden außerhalb beginnen. Die jeweilige Aktion in der Testfläche ausführen und außerhalb enden. Gehen bedeutete zweimal normales Durchqueren, Sitzen mit Füßen auf dem Boden, Bücken ohne Gegenstand und Aufheben einmal mit Gegenstand. Kontrolliertes Hinlegen bedeutete langsames Hinlegen auf den Rücken und ungefähr zehn Sekunden Ruhe. Trainings-Sitzen und -Stehen waren jeweils für ungefähr 15 Sekunden in ruhiger Haltung vorgesehen. Die Zeitangaben beschreiben das Protokoll. Die Aktionen wurden im Stream ohne genaue Start- und Endmarker aufgezeichnet.
- **Sicherheit der Durchführung:** Der Liegelauf enthielt keinen simulierten Aufprall. Die spätere Offline-Auswertung darf daher nur als Vergleich mit kontrolliertem Hinlegen beschrieben werden.
- **Synchronisierung:** `t_monotonic_s` basiert bei beiden Streams auf derselben monotonen Uhr des Pi. Beim LiDAR ist es der Empfangszeitpunkt der fertigen Umdrehung vor der Verarbeitung, beim Wearable der UDP-Empfang. `t_ms` kommt vom Nano und dient als Zusatzinformation. Die Lauf-IDs enthalten die lokale Uhrzeit des Pi. Die zeitliche Zuordnung der Streams verwendet die monotone Uhr.

### Erfasste Felder

| Stream | Felder |
| --- | --- |
| LiDAR-JSONL | `t_monotonic_s`, `cluster_present`, `lidar_hint`, `cluster_extent_m`, `cluster_still_s` |
| Wearable-CSV | `t_ms`, `ax_m_s2`, `ay_m_s2`, `az_m_s2`, `clipped`, `overrun`, `t_monotonic_s` |

Die Geometriefelder können `null` sein, wenn noch keine gültige Schätzung vorliegt. Eine Bewegungsphase kann bei erfasstem Cluster eine Ruhezeit von null haben. Der ML-Vergleich verwendet den booleschen `lidar_hint` nicht als Eingangsmerkmal. Frühere gemeinsame Aufnahmen ohne die beiden Geometriefelder sind über `--legacy-presence` im Replay lesbar. Ihre Merkmale bilden eine andere Vergleichsbasis.

## 2. Rohaufnahmen und Datenqualität

Für jede Lauf-ID existieren genau zwei Dateien mit den Endungen `-lidar.jsonl` und `-wearable.csv`. Die 16 Dateien liegen auf dem **Pi** in `/home/test/lidar-probe/` und auf dem **ThinkPad** in `~/lidar-probe/`. Die Rohdaten wurden nicht zusätzlich ins Repository übernommen. Die angehängte CSV enthält die abgeleiteten Merkmale und Scores je ausgewertetem Fenster.

| Lauf-ID | Rolle | LiDAR-Scans | Davon mit Geometrie | Wearable-Zeilen | Zeitüberlappung (s) | Größte Wearable-Lücke (s) | Fenster vor → nach Lückenfilter |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `train-walk-20261205-213536` | Training, Gehen | 328 | 149 | 1.769 | 32,52 | 0,11 | 31 → 31 |
| `train-sit-20261205-220106` | Training, Sitzen | 328 | 310 | 582 | 32,51 | **10,36** | 5 → 3 |
| `train-stand-20261205-220156` | Training, Stehen | 328 | 281 | 1.306 | 32,55 | 1,42 | 26 → 18 |
| `test-walk-20261205-215628` | Test, Gehen | 328 | 95 | 1.663 | 32,52 | 1,26 | 24 → 21 |
| `test-sit-20261205-214139` | Test, Sitzen | 328 | 272 | 1.762 | 32,56 | 1,29 | 30 → 28 |
| `test-bend-20261205-214338` | Test, Bücken | 327 | 137 | 1.768 | 32,50 | 0,08 | 31 → 31 |
| `test-pickup-20261205-214608` | Test, Aufheben | 328 | 84 | 1.770 | 32,60 | 0,09 | 31 → 31 |
| `test-lie-20261205-214829` | Test, Hinlegen | 327 | 263 | 1.761 | 32,49 | 1,24 | 25 → 22 |

**Datenqualität im Detail:** Alle acht Dateipaare waren lesbar. In den empfangenen Wearable-Zeilen waren `clipped` und `overrun` jeweils null. Das sagt nichts über fehlende UDP-Pakete aus. Im Trainings-Sitzlauf lagen die drei größten Empfangslücken bei **10,36 s**, **5,70 s** und **3,54 s**. Die Zeitüberlappung berechnet sich aus dem ersten und letzten Sample je Stream und kann Lücken innerhalb des Intervalls verdecken. Nach dem Lückenfilter enthielten die drei Sitz-Trainingsfenster höchstens **1,00 s** geschätzte Ruhezeit. In den 18 Steh-Trainingsfenstern reichte die Ruhezeit bis **23,88 s**. Damit kam der größte Teil der langen ruhigen Trainingsfenster aus Stehen.

## 3. Merkmale und Versuchsvarianten

### Merkmale pro Fenster

2-Sekunden-Fenster, Schrittweite 1 s. Start an der gemeinsamen Zeitüberlappung. Das Replay verlangt mindestens 20 gültige Wearable-Samples und fünf LiDAR-Scans sowie eine tatsächliche Zeitspanne von mindestens 1,5 s innerhalb des Fensters in beiden Streams.

| Merkmal | Berechnung |
| --- | --- |
| `peak_g` | Maximum des Betrags des Beschleunigungsvektors innerhalb des Fensters, in g |
| `variation_g` | Populationsstandardabweichung des Beschleunigungsbetrags innerhalb des Fensters, in g |
| `cluster_extent_m` | Größte geglättete LiDAR-Clusterausdehnung im Fenster, in Metern |
| `cluster_still_s` | Größte bis dahin angesammelte LiDAR-Ruhezeit im Fenster, in Sekunden |

Für die beiden LiDAR-Merkmale ersetzt der Code eine vollständig fehlende Schätzung im Fenster jeweils durch null. Die Ruhezeit ist eine aufsummierte Dauer und kann daher deutlich länger als das Fenster selbst sein. Die Lage des Spitzenfensters relativ zum Wearable-Aufnahmestart steht in der Ergebnis-CSV. Ein Spitzenfenster kann auch beim Betreten oder Verlassen des Bereichs liegen.

### Modelle

- **Standardisierter Abstand (z-Score):** Pro Merkmal Mittelwert und Populationsstandardabweichung aus den Trainingsfenstern. Die Skalierung ist das Maximum aus der gemessenen Standardabweichung und einer Mindestskala. Mindestskalen in Merkmalsreihenfolge sind **0,10 g**, **0,05 g**, **0,10 m** und **0,25 s**. Der Score ist die euklidische Norm der vier standardisierten Abweichungen. Größer bedeutet weiter vom Trainingsmittel entfernt.
- **Isolation Forest:** Gemeinsame Merkmalsfenster und Trainingsaufnahmen. Für diese Auswertung lief eine eigenständige Python-Implementierung mit **256 Bäumen** und **Seed 0**. Zufällige Merkmalsauswahl und Schnittpunkte zwischen beobachtetem Minimum und Maximum, Tiefenlimit `ceil(log2(n))`, Pfadlängenkorrektur an nicht weiter aufgeteilten Blättern. Der Score ist `2 ** (-mittlere_Pfadlänge / c(n))`. Größer bedeutet leichter isolierbar. Der Repository-Branch bietet separat eine Option mit scikit-learn. Dieses Paket war lokal nicht verfügbar, daher stammen die hier dokumentierten Forest-Werte aus dem Replay im Vault. Die absoluten Skalen der beiden Verfahren sind verschieden.

### Varianten der Auswertung

1. **Erster Vergleich:** 31 Fenster aus `train-walk`. Die fünf separaten Testläufe wurden nach den Mindestabdeckungen des Replay-Codes bewertet.
2. **Vergleich mit konstantem Datenfilter:** Zusätzlich jedes Fenster entfernen, in dem eine Lücke zwischen gültigen Wearable-Samples oder zwischen Fenstergrenze und nächstem Sample größer als 250 ms ist. Auf diesen gleichen Testfenstern wurden zwei Trainingsvarianten verglichen. **Nur Gehen** verwendet 31 Fenster. **Gehen + Sitzen + Stehen** verwendet **52 Fenster** (31 + 3 + 18). Die 250 ms sind ein explorativer Qualitätsfilter für dieses Experiment.

## 4. Ergebnisse

### Erster Vergleich · nur Gehen im Training

| Testlauf | Fenster | z-Score max. | z-Score Median | Forest max. | Forest Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gehen | 24 | 2,18 | 2,00 | 0,669 | 0,488 |
| Sitzen | 30 | **77,12** | 24,84 | 0,636 | 0,560 |
| Bücken | 31 | 11,24 | 1,99 | 0,646 | 0,495 |
| Aufheben | 31 | 5,49 | 1,96 | 0,664 | 0,526 |
| Hinlegen | 25 | 62,11 | 6,64 | **0,689** | 0,578 |

Der erste Gehlauf enthielt in allen ausgewerteten Fenstern eine maximale Ruhezeit von **0 s**. Der Spitzen-z-Score im Sitztest trat im Fenster ab **+27,44 s** bei **19,28 s** Ruhezeit und **0,36 m** Clusterausdehnung auf. Mit der Mindestskala **0,25 s** liefert die Ruhezeit allein bereits ungefähr **77 Standardisierungseinheiten**. Beim Hinlegen lag der Spitzen-z-Score im Fenster ab **+26,51 s** bei **15,49 s** Ruhezeit und ca. **1,06 m** Ausdehnung. Der hohe Sitzwert ist damit auf die Trainingszusammensetzung und die Gewichtung der Ruhezeit zurückzuführen.

### Vergleich nach Lückenfilter · dieselben Testfenster für beide Trainingsvarianten

| Testlauf | Fenster | z max. nur Gehen | z max. erweitert | z Median erweitert | Forest max. nur Gehen | Forest max. erweitert | Forest Median erweitert |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gehen | 21 | 2,01 | 2,13 | 2,13 | 0,612 | 0,546 | 0,465 |
| Sitzen | 28 | 77,12 | 2,26 | 1,65 | 0,636 | 0,586 | 0,532 |
| Bücken | 31 | 11,24 | 2,92 | 1,52 | 0,646 | 0,603 | 0,494 |
| Aufheben | 31 | 5,49 | 4,68 | 2,07 | 0,664 | 0,660 | 0,475 |
| Hinlegen | 22 | 62,11 | **4,96** | **4,29** | 0,689 | **0,677** | 0,540 |

### Interpretation und Grenzen

- Der erweiterte z-Score normalisiert ruhige Phasen deutlich stärker. Die im Modell verwendete Skala für Ruhezeit steigt von **0,25 s** auf **8,09 s**. Das erklärt den Einbruch des Sitz-Scores.
- Das beste z-Score-Fenster beim Hinlegen beginnt bei **+11,51 s**. Dort wurden ca. **1,14 m** Clusterausdehnung und **2,03 g** Spitzenbeschleunigung gemessen. Die Ausdehnung ist in diesem Fenster ungefähr **4,46** skalierte Einheiten oberhalb des erweiterten Trainingsmittels.
- Aufheben liegt beim erweiterten z-Score-Maximum nur **0,28** unter Hinlegen. Das Spitzenfenster beim Aufheben beginnt früh bei **+2,39 s**, enthält **2,75 g** und hat keine verfügbare LiDAR-Geometrieschätzung. Ohne manuelle Aktionsmarkierung lässt sich dieser Peak nicht eindeutig dem eigentlichen Aufheben zuordnen. Über alle gültigen Fenster liegen die Mediane weiter auseinander (**4,29** gegenüber **2,07**).
- Das Forest-Maximum im Liegelauf beginnt in beiden Varianten bei **+4,51 s**, mit **2,34 g** und ohne verfügbare LiDAR-Geometrie. Der höchste Forest-Wert ist deshalb kein Beleg dafür, dass der Forest die Liegeposition im Peak erkannt hat.
- Eine Person, ein Aufbau, ein kontrollierter Liegelauf und je ein Lauf pro übriger Testaktion. Überlappende Fenster aus demselben Lauf sind keine unabhängigen Versuche. Die fünf Testläufe wurden nach Sichtung der ersten Ergebnisse erneut zur Modellverbesserung verglichen. Für eine belastbare Aussage braucht es neue unabhängige Testläufe. Der Datensatz enthält keine bestätigten echten Stürze.
- Die Anomalie-Scores sind noch keine Sturzklassifikation. Für eine spätere Ereignisentscheidung wären ein definiertes Zeitfenster um die Aktion, Umgang mit fehlender Sensorabdeckung und eine getrennte Schwellenvalidierung nötig.

## 5. Reproduzieren und weiterarbeiten

- **Repository:** lokaler Branch `feat/pi-anomaly-comparison`, Commit `3e14ab3` auf Basis `f90a24b`. Worktree zum Zeitpunkt der Auswertung `/tmp/thermalguard-anomaly-comparison`. Der Commit liegt weiterhin im lokalen Git-Repository, falls der temporäre Worktree verschwindet. Er enthält LiDAR-Felder, Stream-Doku und `pi/anomaly_replay.py`. Der Push und PR dieses ML-Branches wurden hier nicht bestätigt.
- **Pi:** Die ML-Variante des LiDAR-Codes wurde nach `~/thermalguard-anomaly/environmental/lidar/` übertragen. Aufnahme mit `bash ~/lidar-probe/record-trial.sh LABEL`, z. B. `train-sit`. Das Skript verwendet die bestehende Raumkarte und Testfläche aus dem Pi-Checkout. Der ML-Plot kann per SSH mit `DISPLAY=:0` auf dem Pi-Display geöffnet werden.
- **Portkonflikt:** Live-Fusion und Aufnahme verwenden den gleichen UDP-Empfangsport `5005`. Der erste Versuch für `test-walk` endete mit `OSError: [Errno 98] Address already in use`. `ss -lunp 'sport = :5005'` zeigte `python3` PID 19782, `ps` bestätigte den Dashboard-Runner. Nach Beenden seines konkreten LiDAR-Kindprozesses war die Wiederholung erfolgreich. PIDs gelten nur für diesen Vorfall. Beim nächsten Konflikt zuerst den aktuellen Prozess identifizieren und eine gemeinsam laufende Demo koordinieren.
- **Offener nächster Schritt:** `train-sit` mit stabiler Wearable-Verbindung wiederholen. Danach neue komplette Wiederholungen von Sitzen, Aufheben und Hinlegen mit Zeitmarken für Eintritt, Aktion und Austritt erheben. Bei Folgeauswertungen nach vollständigem Lauf trennen und später zusätzlich nach Person. Demo-Schwellen auf Basis dieses Datensatzes nicht neu einstellen.

### Dateien und Kommando

- [Replay-Skript](ml-auswertung/replay-20261205.py)
- CSV mit 407 ausgewerteten Fensterzeilen über alle drei Varianten (im Teamarchiv)

Aus dem Vault-Verzeichnis auf dem ThinkPad:

```bash
python3 -B ml-auswertung/replay-20261205.py \
  --pi-dir /tmp/thermalguard-anomaly-comparison/pi \
  --data "$HOME/lidar-probe"
```

Der Befehl schreibt die Ergebnis-CSV auf die Standardausgabe. Die Varianten heißen `walk-initial`, `walk-screened` und `walk-sit-stand-screened`. Das Replay benötigt Python 3 und den oben genannten Repository-Commit. Die Offset-Spalte heißt `window_start_s` und misst relativ zum ersten empfangenen Wearable-Sample des jeweiligen Laufs.

**Lokaler Modellvergleich nach der Aufnahmeserie:** Alle 23 akzeptierten Läufe samt Markerdateien und Prüfprotokoll wurden auf dem ThinkPad eingelesen. Methoden, Ergebnisse je Person, Reproduktion und offene Demo-Abnahme stehen in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).
