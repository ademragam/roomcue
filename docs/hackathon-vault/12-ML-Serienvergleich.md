---
title: SilentGuard · Lokaler Modellvergleich der markierten Aufnahmeserie
erstellt: 2026-12-06
tags: [hackathon, silentguard, ml, evaluation, lidar, wearable]
---

# SilentGuard · Lokaler Modellvergleich der markierten Aufnahmeserie

**Ergebnis:** Die logistische Regression aus LiDAR- und Wearable-Merkmalen löste innerhalb der markierten Liegephase in **6/6 zurückgehaltenen Liegeläufen von Person A** aus, darunter **3/3 in Seitenlage**. Der aufgezeichnete LiDAR-Hinweis begann dort in **2/6** Liegephasen. Die logistische Regression löste aber in **2/9 harmlosen Kernläufen von Person A** aus. Bei Person B löste sie in **beiden positiven Läufen irgendwo im Lauf** aus, begann aber **nur in einer der zwei markierten Liegephasen** und löste außerdem bei **2/3 harmlosen Läufen** aus. Beide Teilnehmer wurden im selben Aufbau aufgenommen. Die Messung belegt einen Nutzen der kombinierten Merkmale in diesem kleinen Versuchsaufbau. Sie belegt keine verlässliche Sturzerkennung oder Übertragbarkeit auf weitere Personen.

## Was bisher passiert ist

1. **Hardware und ursprüngliche Demo:** Bodennaher RPLIDAR C1 per USB am Raspberry Pi 5. Der Nano ESP32 am Handgelenk nutzt den LIS2DH mit nominal 50 Hz und sendet per WLAN an UDP 5005. Der Pi verarbeitet beide Streams und zeigt die regelbasierte Fusion im lokalen Dashboard. Beim früheren kontrollierten Demo-Lauf löste der Terminalalarm **5,29 s nach einer gezielten Wearable-Spitze** aus. [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md) · [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md)
2. **Erster Offline-Vergleich:** Acht unmarkierte Läufe, z-Score und Isolation Forest. Ergänzendes Training mit Sitzen und Stehen senkte die z-Score-Spitze für Sitzen von **77,12 auf 2,26**. Hinlegen und Aufheben lagen mit **4,96 bzw. 4,68** weiterhin eng beieinander. [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md)
3. **Markierte Serie vorbereitet:** Zwei gleichzeitige SSH-Terminals zum Pi für Recorder und Marker. **B** markiert den Bewegungsbeginn, **E** die erreichte Zielposition, **A** das Wiederaufrichten bzw. Aufstehen. Zeitstempel kommen aus der monotonen Pi-Uhr. Der Qualitätscheck bewertet Überlappung, Rate, Lücken und Marker. Live-Runner und Recorder brauchen beide UDP 5005. [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md)
4. **Wearable-Fehlersuche:** Nach starken Empfangslücken gab es zeitweise null UDP-Pakete, obwohl der Nano im WLAN erreichbar war. Der vorübergehende USB-Test zeigte `sensor=0x00`. Danach wurde der LIS2DH wieder unter `0x18` erkannt. Nach der Rückkehr zur Powerbank bestand der markierte Probelauf mit **31/31 sauberen Fenstern und allen drei Markern**. Die genaue Ursache der sporadischen Lücken und der einzelne Kontakt, der die Wiedererkennung ermöglicht hat, wurden nicht bestätigt. [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md)
5. **Serie aufgenommen und kopiert:** **23 gültige Läufe** mit vollständigen LiDAR-, Wearable- und Markerdateien und akzeptiertem Eintrag in `protokoll.csv`. Person A nahm drei Kernrunden mit je fünf Aktionen und drei zusätzliche Kontrollen auf. Person B nahm fünf separate Testläufe auf. Ein abgelehnter Rückenlage-Versuch mit Person B hatte 27,5 s Überlappung bei mindestens 30 s und blieb ausgeschlossen. Runde 1 war vollständig, für die Folgerunden wurde das Mindestprogramm gewählt. Die Rohdateien und das Protokoll wurden vom Pi auf `~/lidar-probe/` auf dem ThinkPad kopiert und bei der Auswertung eingelesen. [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md)
6. **Lokale Auswertung:** Reproduzierbares Python-Skript erstellt. Vier Hauptverfahren plus zwei Varianten mit nur einem Sensor verglichen. Kein Training oder Download über das Internet. Die Auswertung verändert den Pi, den Live-Runner und das Dashboard nicht.

## Datensatz und Aufteilung

| Gruppe | Auswertbare Läufe | Verwendung |
| --- | ---: | --- |
| Person A, Kernrunde 1–3 | 15 (6 Liegen, 9 Alltag) | Drei Durchgänge. Jeweils zwei vollständige Runden trainieren, dritte Runde testen. |
| Person B, Runde P | 5 (2 Liegen, 3 Alltag) | Ein separater Test mit einem Modell aus allen drei Person A-Kernrunden. von Person B Daten blieben aus Training und Schwellenwahl. |
| Person A, Zusatzläufe | 3 (Bücken, Gehen, Stehen) | Separater negativer Kontrollblock für das Modell aus allen drei Kernrunden. Die drei Zusatzläufe wurden nicht zum Training verwendet. |

Die Zuordnung der drei Person A-Runden erfolgt über die jeweilige erste, zweite und dritte akzeptierte Aufnahme pro Kernaktion, nach Zeitstempel. Sie entspricht der dokumentierten Aufnahmefolge. Die Ergebnis-CSV (im Teamarchiv) enthält jede Lauf-ID, Personengruppe und Methode. Die Positivklasse ist **kontrolliertes Liegen am Boden**. Es gab keine echten Stürze. Alle drei Zusatzläufe wurden akzeptiert. Der Gehlauf hat planmäßig eine Markerdatei ohne Ereigniszeilen.

## Auswertungsverfahren

- **Fenster:** 2 s, Schrittweite 1 s. Mindestens 20 gültige Wearable-Samples und fünf LiDAR-Scans, je mindestens 1,5 s tatsächliche Spannweite. Wearable-Lücken über 250 ms einschließlich Fenstergrenzen verwerfen. Ein verworfenes Fenster unterbricht die Folge für die Alarmentscheidung. Die Zahl der dadurch akzeptierten Auswertefenster kann von der Terminalprüfung abweichen, die bei `saubere Fenster` nur die Wearable-Lücken zählt.
- **Labels für die Regression:** In einem Liegelauf ist ein Fenster positiv, wenn es vollständig zwischen E und A liegt. Fenster vollständig vor B oder ab A + 3 s sind negativ. Alle übrigen Übergangsfenster werden aus dem Training ausgeschlossen, einschließlich solcher, die ganz im Absenken oder Aufstehen liegen. In negativen Kernläufen sind alle gültigen Fenster negativ. Beim Test werden Scores ohne Zugriff auf die Marker berechnet. Die Marker dienen zum anschließenden Auswerten der Alarmzeitpunkte.
- **Live-Regel:** Tatsächliche `LiveInputs`-/Fusion-Implementierung aus Lokal-Commit `e31024a` im Replay verwendet. Wearable-Pakete und LiDAR-Zeilen werden nach den gespeicherten Pi-Zeitstempeln zusammengeführt. Der Absender ist pro Mitschnitt konstant, weil der Recorder keine UDP-Quelladresse speichert. LiDAR-Eingang und Zeitbezug stammen aus dem Scan-Zeitstempel. Verarbeitungslatenzen der Live-Demo wurden nicht mitgemessen. Die Regel verlangt eine steigende Beschleunigungskante über 3 g und anschließend einen steigenden LiDAR-Hinweis innerhalb des 8-s-Fensters bei frischen Daten. Der LiDAR-Hinweis wurde **wie aufgezeichnet** verwendet. Ob die Recorder-Schwelle in sämtlichen Serienläufen ausdrücklich auf **0,60 m** gesetzt war, ist nicht separat bestätigt. Deshalb ist das Ergebnis als Regel-Replay auf den vorhandenen Mitschnitten zu lesen.
- **LiDAR allein:** Beginn eines gespeicherten `lidar_hint`. Die Folgescans mit demselben aktiven Hinweis zählen nicht als neue Ereignisse.
- **z-Score:** Euklidischer Abstand der standardisierten Werte aus Spitzenbeschleunigung, Streuung der Beschleunigung, größter LiDAR-Ausdehnung und maximaler Ruhezeit. Pro Trainingsgruppe nur harmlose Kernläufe für Mittelwerte, Skalen und 99. Perzentil genutzt. Die Mindestskalen sind gleich wie in der früheren Auswertung. Fehlende Geometrie in dieser Baseline wird mit null kodiert. Auslösung beim dritten aufeinanderfolgenden Fenster über dem Trainingsperzentil.
- **Logistische Regression:** Beschleunigungsspitze, Standardabweichung des Beschleunigungsbetrags, normalisierte mittlere Richtung der drei Beschleunigungsachsen, Median der vorhandenen Clusterausdehnungen, maximale Ruhezeit und ein Indikator für fehlende Geometrie. Fehlende numerische Geometriewerte werden mit dem jeweiligen Trainingsmedian aufgefüllt. Standardisierung, Klassenbalancierung und Modellanpassung erfolgen ausschließlich auf den Trainingsrunden. Die Implementierung nutzt NumPy, Newton-Schritte und eine L2-Strafe von 1 auf die standardisierten Koeffizienten (ohne Interzept). Auslösung beim dritten aufeinanderfolgenden Fenster mit Modellscore ≥ 0,5. Der Wert ist in diesem Experiment keine kalibrierte Sturzwahrscheinlichkeit.
- **Alarm pro Lauf:** Hauptwertung nach vorab festgelegtem Auftreten irgendwo im Lauf. Zusätzlich separat ausgewertet, ob ein Alarm **zwischen E und A begann**. Ein laufender Hinweis, der schon vor E begann, zählt weiterhin zum Gesamtwert für den Lauf, im Zusatzwert jedoch nicht als Beginn innerhalb der Liegephase. Zeiten unten sind relativ zu E und beziehen sich auf den ersten Beginn. Bei fensterbasierten Verfahren ist der Zeitpunkt das Ende des dritten qualifizierenden Fensters. Frühe Alarme bleiben als negative Zeitabstände sichtbar.

## Ergebnisse auf Laufebene

| Verfahren | Person A: Liegelauf mit Alarm | Person A: Alarmbeginn E–A | Person A: harmlose Kernläufe mit Alarm | Person B: Liegelauf mit Alarm | Person B: Alarmbeginn E–A | Person B: harmlose Läufe mit Alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Live-Regel (Replay) | 0/6 | 0/6 | 0/9 | 0/2 | 0/2 | 0/3 |
| LiDAR-Hinweis | 2/6 | 2/6 | 0/9 | 2/2 | 1/2 | 0/3 |
| z-Score | 1/6 | 0/6 | 0/9 | 1/2 | 1/2 | 0/3 |
| Logistische Regression, beide Sensoren | **6/6** | **6/6** | **2/9** | **2/2** | **1/2** | **2/3** |
| Logistische Regression, nur LiDAR | 6/6 | 6/6 | 6/9 | 2/2 | 1/2 | 2/3 |
| Logistische Regression, nur Wearable | 5/6 | 5/6 | 6/9 | 2/2 | 1/2 | 1/3 |

### Welche Situationen lösten aus?

- **Person A, beide Sensoren:** Jeweils 3/3 Rückenlage und 3/3 Seitenlage mit Alarmbeginn in der Liegephase. Beginn bei Rückenlage **+2,33 bis +8,20 s**, in Seitenlage **+3,72 bis +4,08 s** nach E. Die zwei harmlosen Alarme waren Stuhlsitzen in Runde 1 und 2. Beim Aufheben und Bodensitzen löste das kombinierte Modell bei Person A in keinem seiner jeweils drei Kernläufe aus.
- **Person B, beide Sensoren:** Rückenlage löste **+5,81 s nach E** aus. Seitenlage löste **5,61 s vor E** aus. Der Alarmbeginn liegt damit beim Übergang und außerhalb der markierten Liegephase. Die harmlosen Alarme waren **Bodensitzen und Stuhlsitzen**. Aufheben blieb ohne Alarm.
- **LiDAR-Hinweis:** Bei Person A zwei Rückenlagen mit Beginn etwa **+5,64 s** und **+6,15 s** nach E. Bei seinen drei Seitenlagen kein Hinweis. Bei Person B Rückenlage **+6,36 s** nach E, Seitenlage **−2,80 s**. In allen zwölf harmlosen Kernläufen und allen drei Zusatzläufen blieb der aufgezeichnete Hinweis aus.
- **z-Score:** Bei Person A eine Auslösung in Rückenlage **−5,67 s** vor E, keine innerhalb der Liegephasen. Bei Person B eine Auslösung in Seitenlage **+8,39 s** nach E. Keine Alarme in den harmlosen Kernläufen oder Zusatzläufen.
- **Live-Regel:** Kein Replay-Alarm in allen 23 kontrollierten Läufen. Das steht neben dem früheren positiven Demo-Test mit bewusst erzeugter Wearable-Spitze. Die markierte Serie prüft kontrolliertes Hinlegen ohne einen absichtlich erzwungenen Trigger.
- **Zusatzläufe:** Das kombinierte Modell löste bei Stehen aus (1/3). Das reine Wearable-Modell löste bei Gehen und Stehen aus (2/3). Die übrigen Verfahren lösten bei den Zusatzläufen nie aus.

## Nachanalyse (post hoc, 06.12.2026 ca. 01:00 MEZ)

Diese Auswertungen wurden erst nach Sichtung der Ergebnisse oben gerechnet. Sie erklären die Ergebnisse, sind aber **kein zusätzlicher unabhängiger Test**. Datenaufbereitung, Modelle und Alarmregel stammen unverändert aus `eval_supervised.py`. Reproduktion mit dem [Nachanalyse-Skript](ml-auswertung/nachanalyse-20261206.py), siehe unten.

**Reproduzierbarkeit geprüft.** Ein erneuter Lauf von `eval_supervised.py` erzeugte eine byteidentische Ergebnis-CSV. Standardisierung, Auffüllen fehlender Werte, Klassengewichte und z-Score-Schwelle werden nur aus den Trainingsläufen des jeweiligen Durchgangs berechnet. Die Marker gehen nicht in die Scores ein. Eine Vermischung von Training und Test wurde nicht gefunden.

### 1. Die Handgelenk-Lage trägt zur Unterscheidung bei und variiert zwischen den aufgenommenen Personen

Mittelwerte in Fenstern, die vollständig zwischen E und A liegen. `gz` ist die z-Komponente der normierten mittleren Beschleunigungsrichtung am Handgelenk, in Ruhe also die Lage relativ zur Schwerkraft. Aufheben hat keine vollständigen Fenster zwischen E und A.

| Person | Aktion | gz | Clusterausdehnung (Median) |
| --- | --- | ---: | ---: |
| Person A | Rückenlage | +0,98 | 0,90 m |
| Person A | Seitenlage | **−0,93** | **0,52 m** |
| Person A | Stuhlsitzen | +0,93 | 0,48 m |
| Person A | Bodensitzen | +0,96 | 0,43 m |
| Person B | Rückenlage | −0,34 | 1,27 m |
| Person B | Seitenlage | −0,54 | 1,29 m |
| Person B | Stuhlsitzen | **−0,50** | **0,43 m** |
| Person B | Bodensitzen | −0,00 | 0,61 m |

- **LiDAR:** von Person A gekrümmte Seitenlage liegt mit 0,52 m nahe am Sitzen (0,48 m und 0,43 m) und unter der 0,60-m-Schwelle der Live-Demo. Die kurze Ausdehnung passt zu **0/3** aufgezeichneten LiDAR-Hinweisen in von Person A Seitenlagen. Die Recorder-Schwelle wurde nicht separat bestätigt. Unterscheidbar war sie bei Person A vor allem über das umgedrehte Handgelenk (gz −0,93 statt +0,93 beim Sitzen).
- **Gewichte des Modells:** Standardisierte Koeffizienten des Modells aus allen 15 Person A-Kernläufen (387 Trainingsfenster, davon 64 positiv): Ausdehnung **+3,48**, gz **−2,25**, Streuung der Beschleunigung −1,94, fehlende Geometrie −1,69, Spitze −0,76, gx, gy und Ruhezeit nahe null.
- **Fehlalarme bei Person B:** gz lag schon beim Stuhlsitzen bei −0,50. Das Modell vergab dort bei 0,43 m mittlerer Ausdehnung einen Median-Score von **0,91**. Setzt man im unveränderten Modell nur die drei Lagemerkmale auf ihre Trainingsmittelwerte, fällt der Median in diesen neun Sitzfenstern auf **0,19** (Bereich 0,15–0,23) und die Auslösung in der Sitzphase entfällt. Das isoliert den Beitrag der Lagemerkmale für diese Modellentscheidung. Die künstlich veränderten Eingaben sind keine neue Messung. Beim Bodensitzen lag von Person B Ausdehnung mit 0,61 m über von Person A Werten (Scores um 0,97).
- **von Person A zwei Stuhl-Fehlalarme waren knapp:** Scores **0,50–0,64**, Ausdehnung 0,57–0,59 m (über seinem Mittel beim Sitzen von 0,48 m), gz +0,93 bzw. +0,94.
- **Gegenprobe ohne Handgelenk-Lage** (nur Spitze, Streuung, Ausdehnung, Ruhezeit und fehlende Geometrie, gleiche Durchgänge und Alarmregel): Person A Liegen 6/6, harmlose Kernläufe **6/9 statt 2/9** (alle drei Stuhl- und alle drei Bodensitzläufe), Zusatzläufe 0/3, Person B Liegen 2/2, Person B harmlos 2/3. Die Lagemerkmale senkten die Zahl der Fehlalarme bei Person A. Bei Person B blieb die Anzahl in der neu trainierten Variante trotz Weglassen der Lagemerkmale bei 2/3. Die Gegenprobe am selben Modell und das Neutrainieren beantworten unterschiedliche Fragen.
- **Folgerung:** Mit nur einer Trainingsperson lernt das Modell, wie diese Person ihr Handgelenk hält. Für eine übertragbare Unterscheidung von Seitenlage und Sitzen braucht es Training mit mehreren Personen oder einen Sensor am Rumpf, der die Lage des Oberkörpers statt des Arms misst.

### 2. von Person B Seitenlage: Früher Alarm und unsicherer Markerzeitpunkt

- Das erste Fenster mit Score ≥ 0,5 begann **9,6 s vor E**, rund **1,8 s vor B**, und endete kurz nach B. Der Alarm folgte erst am Ende des dritten qualifizierenden Fensters, **5,61 s vor E**. Ab 8,6 s vor E zeigten einzelne Fenster bereits **1,29–1,37 m** Clusterausdehnung.
- Ein spät gesetzter E-Marker oder eine weniger gekrümmte Haltung sind mögliche Erklärungen für das Muster. Die geometrische Ausdehnung allein erlaubt keine sichere Zuordnung der Körperhaltung. Das Protokoll enthält zu diesem Lauf keine Notiz, und beide Erklärungen bleiben unbestätigt.
- Der Zusatzwert „Alarmbeginn E–A: 1/2“ bei Person B ist deshalb mit Vorsicht zu lesen. Am Hauptwert „Alarm im Lauf“ ändert das nichts.

### 3. Unsicherheit der Hauptzahlen

95-%-Intervalle nach Clopper-Pearson für das kombinierte Modell bei Person A: Liegen erkannt 6/6 → **54–100 %**, harmlose Kernläufe mit Alarm 2/9 → **3–60 %**. Läufe derselben Person im selben Raum sind zudem nicht streng unabhängig. Für den Pitch daher „6 von 6 in diesem Aufbau“ sagen und keine Prozentangaben machen.


### 4. Schwellen-Gegenprobe auf bereits ausgewerteten Läufen

Die trainierten Modelle, Fenster und Rundentrennung bleiben für diese Gegenprobe identisch. Nur die Auslöseschwelle für drei aufeinanderfolgende Fenster wird nachträglich variiert. **Diese Tabelle dient zur Diagnose. Die vorab festgelegte Schwelle von 0,50 und die Hauptauswertung bleiben bestehen.** Eine auf diesen Läufen ausgesuchte Schwelle wäre auf neuen Personen und Aufnahmen zu prüfen.

| Schwelle | Person A: Alarmbeginn in Liegephase | Person A: harmlose Kernläufe mit Alarm | Person A: Zusatzläufe mit Alarm | Person B: Alarmbeginn in Liegephase | Person B: harmlose Läufe mit Alarm |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0,50 | 6/6 | 2/9 | 1/3 | 1/2 | 2/3 |
| 0,60 | 6/6 | 0/9 | 0/3 | 1/2 | 2/3 |
| 0,80 | 5/6 | 0/9 | 0/3 | 1/2 | 2/3 |
| 0,95 | 5/6 | 0/9 | 0/3 | 1/2 | 1/3 |
| 0,98 | 5/6 | 0/9 | 0/3 | 1/2 | 0/3 |

von Person B zwei positive Läufe haben an allen gezeigten Schwellen eine Auslösung irgendwo im Lauf. Die Seitenlage beginnt jeweils vor E. Bei Person A blieben die beiden Stuhlsitz-Fehlalarme und der zusätzliche Steh-Fehlalarm bereits bei 0,60 aus. Auf von Person B Sitzläufen half diese Erhöhung nicht. Bei 0,80 ging auf von Person A Daten bereits eine Rückenlage verloren, bevor von Person B Fehlalarme bei höheren Schwellen verschwanden. Das macht sichtbar, warum die Fehlalarme in den beiden Personengruppen unterschiedlich zu behandeln sind.


### 5. Relative Handgelenk-Lage als weiteres Experiment

Die drei absoluten Lagemerkmale wurden durch den Kosinus des Winkels zwischen der mittleren Beschleunigungsrichtung im Fenster und einer Referenzrichtung ersetzt. Die Referenzrichtung ist der normierte Mittelwert der gültigen Wearable-Samples aus den **ersten zwei Sekunden jedes Mitschnitts**. Sie wird ohne Aktionslabel oder Marker berechnet und lag vor den bewerteten Fenstern sämtlicher Läufe. Die übrigen Merkmale, Rundenaufteilung, Schwelle 0,50 und Auslösung nach drei aufeinanderfolgenden Fenstern blieben wie im Hauptvergleich. Das relative Modell wurde pro Durchgang neu trainiert, weiterhin ohne von Person B Läufe.

| Modellvariante | Person A: Alarmbeginn in Liegephase | Person A: Fehlalarme (Kern) | Person A: Fehlalarme (Zusatz) | Person B: Alarm irgendwo im Liegelauf | Person B: Alarmbeginn in Liegephase | Person B: Fehlalarme |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Absolute Achsen (Hauptvergleich) | 6/6 | 2/9 | 1/3 | 2/2 | 1/2 | 2/3 |
| Relative Lage (post hoc) | 6/6 | 0/9 | 0/3 | 2/2 | 1/2 | 0/3 |

von Person B Seitenlage löste weiterhin rund 5,61 s vor E aus. Die Gegenprobe hilft auf diesen Daten bei Sitz-Fehlalarmen. Sie ist nach Sichtung dieser Läufe entstanden und braucht deshalb eine Bestätigung auf neuen Personen. Ein getrennter Mitschnitt pro Aktion liefert einen definierten Start. Im Dauerbetrieb wäre eine verlässliche Referenz nötig, etwa eine klar definierte Ausgangshaltung oder ein eigenständig erkannter stabiler Ausgangszustand. Die Aufnahme beginnt nicht garantiert mit ruhigem, aufrechtem Handgelenk. Die Gegenprobe hat daher keinen nachgewiesenen Live-Betriebsmodus.

```bash
python3 -B ml-auswertung/nachanalyse-20261206.py "$HOME/lidar-probe"
```

## Optionale Live-Vorschau mit gelerntem Modell

Der lokale Feature-Branch `feat/pi-ml-preview` im Thermalguard-Repository enthält Commit `65721b7` auf Basis des lokalen `origin/main` bei `e31024a`. Die optionale Dashboard-Zeile **Local ML · posture preview** bewertet laufend gemeinsame LiDAR-/Wearable-Fenster und zeigt einen Modellscore. Nach drei aufeinanderfolgenden Scores ab 0,50 erscheint **Lying pattern detected**. Der bestehende Alarm bleibt regelbasiert. Die Funktionsprobe am echten Raspberry Pi und ein Abgleich mit dem aktuellen GitHub-`main` stehen aus.

Das Modell stammt aus den 15 Person A-Kernläufen. Es verwendet die relative Handgelenk-Lage aus der Nachanalyse und eine einmalige Referenz aus den ersten zwei Wearable-Sekunden. Deshalb beim Start kurz ruhig in Ausgangshaltung bleiben. Der Pi braucht für die Inferenz weder Internet noch NumPy. Der Export auf dem ThinkPad nutzt NumPy:

```bash
python3 -B ml-auswertung/nachanalyse-20261206.py "$HOME/lidar-probe"   --export-model ml-auswertung/modell-lagevorschau.json
```

Der [Modell-Export](ml-auswertung/modell-lagevorschau.json) enthält Koeffizienten und Vorverarbeitungswerte. Der Pi-Runner im Feature-Branch wird zusätzlich zu den bisherigen Argumenten mit `--ml-model /pfad/zur/modell-lagevorschau.json` gestartet. Er braucht den LiDAR-Code desselben Branches mit `cluster_extent_m` und `cluster_still_s` im JSON. Die Kalibrierdateien des Hardware-Aufbaus werden weiter benötigt.

**Verifiziert:** Die bestehende Ergebnis-CSV und der Modell-Export sind bytegenau reproduzierbar. Sechs Repository-Tests und die Syntaxprüfung des Dashboard-JavaScripts bestanden. Beim lokalen Stream-Replay durch den neuen Laufzeitcode zeigte die Vorschau bei beiden bereits analysierten Person B-Liegeläufen ein Liegemuster und bei seinen drei harmlosen Läufen keines. Die Eventausgabe der vorhandenen Fusion entsprach dabei dem Lauf ohne Vorschau. Die Vorschau wurde über die lokale Dashboard-API abgefragt. Das ist ein Funktionstest mit den bekannten Aufnahmen und keine zusätzliche Modellvalidierung. Der lokale Branch wurde nicht gepusht.

## Stand für Demo und Pitch

- **Demo:** Die regelbasierte Live-Fusion mit dem lokalen Dashboard bleibt für den Hackathon bestehen. Bühnentest ohne Internet-Uplink bei weiterhin bestehendem lokalem WLAN steht noch aus. Regel-Replay und Klassifikator sind getrennte Offline-Ergebnisse, kein Austausch der Live-Logik.
- **Aussage für die Jury:** Kombinierte Merkmale erkannten in von Person A zurückgehaltenen Aufnahmen sechs von sechs kontrollierten Liegephasen, einschließlich Seitenlage. Bei Person B war die Übertragung eingeschränkt und harmlose Sitzaktionen lösten weiterhin aus. Die Daten stammen aus einem Raum und von zwei Personen. von Person B Fremdtest hat je Aktion nur eine Wiederholung. Eine Rate echter Stürze oder Fehlalarme pro Stunde wurde nicht gemessen.
- **Ergänzung aus der Nachanalyse:** Beim Stuhlsitzen war von Person B Handgelenk-Lage ein starker Treiber des Scores. Für die eingeschränkte Übertragung kommen auch andere Merkmale und Unterschiede in der Durchführung infrage. Antwort auf „Was kommt als Nächstes?“: Training mit mehreren Personen und ein Sensor am Rumpf. Keine Prozentzahlen nennen. 6/6 entspricht einem 95-%-Intervall von 54–100 %.
- **Stresstest und Live-Variante:** Permutationstest (p = 0,003), Empfindlichkeit über 27 Einstellungen, umgekehrte Übertragung und das Live-Modell im Schattenmodus stehen in [13-Live-ML-Stresstest-Pitch](13-Live-ML-Stresstest-Pitch.md).
- **Reproduzieren:** Rohdateien und `protokoll.csv` in `~/lidar-probe/`, Version der Fusionsregel aus dem lokalen Git-Commit. Das Skript benötigt vorhandenes NumPy. Es benötigt keinen Pi, keinen Internetzugang und kein scikit-learn.

```bash
python3 -B ml-auswertung/eval_supervised.py "$HOME/lidar-probe" \
  > ml-auswertung/serienvergleich-20261206.csv
```

[Auswerteskript](ml-auswertung/eval_supervised.py) · Ergebnisse je Lauf und Verfahren (im Teamarchiv)
