---
title: SilentGuard · Markierte Probeläufe und Wearable-Diagnose
erstellt: 2026-12-05
zuletzt_aktualisiert: 2026-12-06 00:47
tags: [hackathon, silentguard, wearable, lidar, ml, aufnahme, diagnose]
---

# SilentGuard · Markierte Probeläufe und Wearable-Diagnose

**Stand 05.12.2026, 23:58 MEZ.** Der markierte Probelauf am echten Pi ist bestanden. `m-probe-teilnehmer-lauf` lieferte **1755 Wearable-Messwerte**, **50,6 Hz** im gemeinsamen Intervall, **31/31 saubere Fenster**, **0,08 s** größte Empfangslücke und alle drei Marker. Das Wearable lief an der Powerbank per WLAN. **Runde 1 läuft:** Der erste reguläre Rückenlage-Lauf `m-liegen_ruecken-teilnehmer-lauf` ist mit `OK` geprüft. Auch Aufheben (`m-aufheben-teilnehmer-lauf`) wurde mit `OK` geprüft. Bodensitzen und Seitenlage wurden mit `OK mit Hinweis` geprüft. Auch Stuhlsitzen wurde mit `OK` geprüft. Runde 1 ist mit allen acht akzeptierten Läufen vollständig. Die tatsächlich im Recorder eingestellte 0,60-m-Schwelle wurde im Chat noch nicht durch die Ausgabe von `grep` bestätigt.

Die frühere Auswertung mit acht Läufen steht in [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md). Der Aufbau, die Aktionen, die Runden und die vorab festgelegten Auswertungsregeln stehen in [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md). In dieser Notiz stehen die beobachteten Resultate des anschließend durchgeführten Probelaufs und der Fehlersuche.

## Probeläufe und WLAN-Checks

Alle Zeitpunkte und Lauf-IDs stammen aus der lokalen Pi-Zeit (MEZ). Diagnose- und Probeläufe dienen der Inbetriebnahme. Für das Modell bleiben sie außerhalb von Training und Test.

| Lauf-ID | Rolle | LiDAR-Scans / mit Geometrie | Wearable-Zeilen / Rate | Gemeinsames Intervall | Größte Empfangslücke | Saubere Fenster | Marker relativ zum ersten gültigen Wearable-Sample | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m-probe-teilnehmer-lauf` | Markierter Sitz-Probelauf | 328 / 324 | 1504 / 42,4 Hz | 32,5 s | 2,31 s | 8/31 | B +6,4 s, E +8,5 s, A +20,7 s | WIEDERHOLEN |
| `m-wlancheck-teilnehmer-lauf` | Ruhiges Sitzen als Funkdiagnose | 329 / 325 | 448 / 13,1 Hz | 32,0 s | 8,49 s | 0/31 | — | WIEDERHOLEN |
| `m-wlancheck-teilnehmer-lauf` | Funkdiagnose nach Wiedererkennung des Sensors | 328 / 324 | 1778 / 50,5 Hz | 32,5 s | 1,14 s | 27/31 | — | OK |
| `m-probe-teilnehmer-lauf` | Zu kurze Wiederholung | 116 / 0 | 692 / 50,6 Hz | 11,3 s | 0,07 s | 10/10 | Keine Markerzeile gemeldet | WIEDERHOLEN |
| `m-probe-teilnehmer-lauf` | Vollständiger markierter Sitz-Probelauf | 327 / 216 | 1755 / 50,6 Hz | 32,3 s | 0,08 s | 31/31 | B +6,7 s, E +8,3 s, A +21,4 s | **OK** |

- Im ersten Sitz-Probelauf lagen Lücken von **2,31 s bei +17,0 s**, **2,27 s bei +19,3 s** und **1,24 s bei +15,7 s** innerhalb der Sitzphase. Der Markerablauf funktionierte, aber nur 26 % der Fenster waren sauber.
- Im ersten WLAN-Check traten Lücken von **8,49 s bei +22,0 s**, **2,97 s bei +17,2 s** und **2,89 s bei +14,3 s** auf. Nach Aus- und Wiedereinstecken an der Powerbank lieferten zwei kurze UDP-Empfangstests je **null Pakete in 15 Sekunden**.
- Beim zu kurzen Probelauf bestand die Datenqualität innerhalb der verfügbaren elf Sekunden. Der Qualitätscheck verlangte mindestens **30 s Überlappung**. Die Ursache des vorzeitigen Aufnahmeendes wurde nicht ermittelt. Ein an der Eingabe `Notiz zum Lauf` eingefügter Shell-Befehl wurde als Text gespeichert. Daraus lässt sich keine Ursache für den kurzen Mitschnitt ableiten.
- Der vollständige Probelauf enthält ca. **13,1 s zwischen E und A**. Die größte LiDAR-Ausdehnung war **0,57 m**, ein `lidar_hint` trat in keinem Scan auf. Dieser Sitz-Probelauf ist ein Funktionscheck des Aufnahmeworkflows und keine Aussage über die Erkennung in der markierten Serie.
- Die vielen Scans mit Geometrie im ersten Probelauf waren Anlass, den leeren Bereich zu prüfen. Person A meldete keine Änderung des Raums. Der erste WLAN-Check fand absichtlich durchgehend im Sitzen statt, daher war dort oft sichtbare Geometrie zu erwarten. Aus den Summen allein lässt sich kein Hintergrundcluster in einer bestimmten Phase ableiten.

## Diagnose und Behebung des Wearable-Ausfalls

1. **Pi und Netzwerk:** `ip -4 -br addr` bestätigte `wlan0 192.0.2.2/28`. Die zuletzt bekannte Nano-Adresse `192.0.2.4` antwortete auf drei von drei ICMP-Pings (ca. 20–228 ms). Der erneute UDP-Test am Pi-Port **5005** blieb trotzdem leer. ICMP-Erreichbarkeit zeigt nur, dass ein Gerät auf dem Netz antwortet.
2. **Temporäre USB-Diagnose:** Der Nano erschien am Pi als `/dev/ttyACM0`. Bei **115200 Baud** meldete die Firmware `sensor=0x00`, `WiFi configured; target=192.0.2.2:5005`, `WiFi IP=192.0.2.4` und `# ERROR: Sensor unavailable; check wiring`. Damit war für diesen Zustand die fehlende Sensorerkennung direkt bestätigt. Die Ursache der früheren sporadischen UDP-Lücken bleibt unbestätigt.
3. **I²C-Verbindungen und Neustart:** Empfohlene Pinprüfung am stromlosen Nano: **VCC → 3V3**, **GND → GND**, **SDA → A4**, **SCL → A5**. Die Firmware prüft beim Booten die Adressen `0x18` und `0x19`. Beim anschließenden USB-Test meldete sie **`sensor=0x18`** und produzierte gültige CSV-Zeilen im Abstand von ca. **20 ms**. Welcher einzelne Kontakt bzw. welcher Schritt die Wiedererkennung ausgelöst hat, wurde nicht verifiziert.
4. **Rückkehr zur Powerbank:** Mit unverändertem WLAN-Ziel lief der nächste Check mit **1778 Messwerten, 50,5 Hz und 27/31 sauberen Fenstern**. Die Wiederholung ohne USB-Kabel bestand anschließend mit **31/31**. Damit ist die kabellose Aufnahme im aktuellen Aufbau wieder bestätigt.

Bei erneuten **null UDP-Paketen** zuerst Zieladresse und Strom prüfen. Wenn der Nano im Hotspot erreichbar ist, zeigt die kurze serielle Diagnose, ob der Sensor tatsächlich erkannt wird. USB wurde hier nur vorübergehend für die Diagnose verwendet. Der bestätigte Aufnahmemodus bleibt Powerbank + WLAN.

```bash
# Auf dem Pi, solange der Nano zur Diagnose per USB angeschlossen ist
ls -l /dev/ttyACM*
stty -F /dev/ttyACM0 115200 raw -echo &&
timeout 8s head -n 20 /dev/ttyACM0
```

## Pi und Dashboard

- Die Marker-Werkzeuge wurden auf den Pi nach `~/lidar-probe/` kopiert und am echten Pi erfolgreich genutzt. Der Recorder schreibt `<lauf>-lidar.jsonl` und `<lauf>-wearable.csv`. Das Marker-Skript ergänzt `<lauf>-markers.csv` und führt das Urteil in `~/lidar-probe/protokoll.csv`. Die gezeigten Probelauf-Rohdateien lagen zum Dokumentationszeitpunkt auf dem **Pi**. Ein Transfer dieser neuen Dateien auf den ThinkPad ist nicht bestätigt.
- Der erste Versuch scheiterte zunächst an einem fehlenden `marker.py` auf dem Pi und an **UDP 5005**, den ein Python-Prozess belegte (damalige PID **21290**). Ein späterer vollständiger Probelauf bestätigt, dass Werkzeugtransfer und Portfreigabe funktioniert haben. PID immer neu prüfen. Der Live-Runner und der Recorder benötigen denselben Wearable-Port und den USB-LiDAR. Für diese Serie läuft der Recorder separat.
- Die frühere Aufnahmekonfiguration ohne explizites `--long-extent` verwendete im lokalen ML-LiDAR-Code **0,80 m**. Der Live-Runner verwendet **0,60 m**. Für die markierte Serie wurde vor dem ersten echten Lauf empfohlen, **`--long-extent 0.60`** im Recorder explizit zu setzen. Die Ausgabe des Prüfkommandos wurde noch nicht gemeldet. Ergebnisse aus dem alten Probelauf sind davon getrennt.

## Start der regulären Serie (Runde 1)

1. **Auf dem Pi** die Recorder-Argumente prüfen. Die Zeile soll `"--long-extent", "0.60"` enthalten:

   ```bash
   grep -n -- '--long-extent' ~/lidar-probe/record-trial.sh
   ```

2. **Terminal 1** startet die erste reguläre Aufnahme:

   ```bash
   bash ~/lidar-probe/record-trial.sh m-liegen_ruecken-berkan
   ```

3. **Terminal 2**, direkt nach `AUFNAHME LÄUFT`:

   ```bash
   python3 ~/lidar-probe/marker.py m-liegen_ruecken-berkan
   ```

4. Erste 5 s außerhalb warten, kontrolliert hinlegen und ungefähr 10 s ruhig bleiben. Person B setzt **B** beim Absenken, **E** bei erreichter Rückenlage und **A** beim Beginn des Aufstehens. Terminal 1 läuft bis zum Ende durch. Bei `Notiz zum Lauf` nur die Notiz schreiben oder Enter drücken.
5. Bei `OK` oder `OK mit Hinweis` mit der Reihenfolge aus [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md) weiter. Bei `WIEDERHOLEN` zuerst den konkreten Fehler aus der Ausgabe ablesen und den Lauf unter demselben Label wiederholen. Nach der Serie die Demo gemäß [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md) wieder starten.


### Bestätigte Serienläufe

| Lauf-ID | Urteil | Überlappung / Wearable-Rate | Größte Empfangslücke / saubere Fenster | Marker B / E / A | LiDAR |
| --- | --- | --- | --- | --- | --- |
| `m-liegen_ruecken-teilnehmer-lauf` | **OK** | 32,2 s / 50,5 Hz (1747 Zeilen) | 1,21 s bei +12,8 s / 28 von 31 | +7,7 s / +10,2 s / +25,0 s | 328 Scans, 242 mit Geometrie, max. 1,17 m im ganzen Lauf |
| `m-aufheben-teilnehmer-lauf` | **OK** | 31,9 s / 50,6 Hz (1740 Zeilen) | 0,07 s bei +7,7 s / 30 von 30 | +8,4 s / +10,3 s / +12,1 s | 327 Scans, 121 mit Geometrie, max. 0,50 m, kein Hinweis |
| `m-boden_sitzen-teilnehmer-lauf` | **OK mit Hinweis** | 32,0 s / 50,5 Hz (1739 Zeilen) | 1,21 s bei +20,0 s / 23 von 31 | +7,3 s / +10,2 s / +22,2 s | 327 Scans, 216 mit Geometrie, max. 0,74 m, kein Hinweis |
| `m-liegen_seite-teilnehmer-lauf` | **OK mit Hinweis** | 32,1 s / 50,5 Hz (1744 Zeilen) | 1,14 s bei +10,5 s / 27 von 31 | +7,9 s / +11,7 s / +25,4 s | 328 Scans, 254 mit Geometrie, max. 0,90 m im ganzen Lauf, kein Hinweis |
| `m-sitzen-teilnehmer-lauf` | **OK** | 31,1 s / 50,6 Hz (1699 Zeilen) | 0,15 s bei +13,8 s / 30 von 30 | +6,8 s / +8,8 s / +22,3 s | 328 Scans, 221 mit Geometrie, max. 0,60 m, kein Hinweis |
| `m-buecken-teilnehmer-lauf` | **OK** | 30,8 s / 50,5 Hz (1680 Zeilen) | 1,14 s bei +19,2 s / 24 von 29 | +6,3 s / +7,8 s / +9,2 s | 329 Scans, 81 mit Geometrie, max. 0,39 m, kein Hinweis |
| `m-gehen-teilnehmer-lauf` | **OK** | 31,1 s / 50,6 Hz (1697 Zeilen) | 0,07 s bei +9,5 s / 30 von 30 | Ohne Marker (planmäßig) | 328 Scans, 77 mit Geometrie, max. 0,45 m, kein Hinweis |
| `m-stehen-teilnehmer-lauf` | **OK** | 30,9 s / 50,6 Hz (1688 Zeilen) | 0,36 s bei +15,6 s / 27 von 29 | +8,0 s / +10,3 s / +21,7 s | 326 Scans, 177 mit Geometrie, max. 0,46 m, kein Hinweis |

**Rückenlage im Detail.** Die Phase E bis A dauerte **14,8 s**. In dieser Phase hatten alle **148 Scans** eine Geometrieschätzung. Die maximale Ausdehnung betrug **1,16 m**. Der LiDAR-Hinweis lag in **89 Scans** vor und erschien erstmals bei **+15,8 s**, also rund **5,6 s nach E**. Das ist die Verzögerung des LiDAR-Hinweises, keine gemessene Verzögerung eines Live-Alarms. Trotz der Empfangslücke bei +12,8 s lagen **10 saubere Fenster vollständig in der Liegephase**. Die Ausgabe endete beim Prompt für die Notiz. Das endgültige Anhängen der Protokollzeile wurde noch nicht gezeigt.

**Aufheben im Detail.** Zwischen E (Gegenstand erreicht) und A (Aufrichten beginnt) lagen 1,8 s. Alle 30 Fenster erfüllten die Wearable-Lückengrenze. Das LiDAR meldete in diesem Lauf keinen Hinweis. Der Prüfdialog stand bei der Notizabfrage, die finale Protokollzeile wurde noch nicht gezeigt.

**Bodensitzen im Detail.** Die Sitzphase von E bis A dauerte etwa 12,0 s. Die größten Wearable-Lücken lagen bei +20,0 s (1,21 s), +21,6 s (1,20 s) und +10,2 s (1,13 s). Der Qualitätscheck akzeptierte den Lauf mit Hinweis auf nur 74 % saubere Fenster. Der LiDAR-Hinweis blieb aus, obwohl die maximale geglättete Ausdehnung 0,74 m erreichte. Ein Maximalwert allein sagt nichts darüber aus, ob der Cluster lange genug ruhig und ausgedehnt war.

**Seitenlage im Detail.** E bis A dauerte 13,7 s. In der gesamten Liegephase hatten **137/137 Scans** Geometrie, die maximale Ausdehnung lag dort bei **0,55 m** und der LiDAR-Hinweis blieb aus. **9 saubere Fenster** lagen vollständig in der Liegephase. Der höhere Lauf-Maximalwert von 0,90 m lag außerhalb der markierten Liegephase. Der Lauf ist deshalb ein gültiger positiver Testfall mit fehlendem LiDAR-Hinweis, wie im Aufnahmeplan vorgesehen. Die tatsächliche Recorder-Schwelle ist weiterhin nicht separat bestätigt.

**Stuhlsitzen im Detail.** Die Sitzphase von E bis A dauerte 13,5 s. Alle 30 Fenster waren sauber. Die maximale Ausdehnung über den gesamten Lauf betrug gerundet 0,60 m. In keinem Scan wurde ein LiDAR-Hinweis ausgegeben. Der Prüfdialog stand bei der Notizabfrage, die finale Protokollzeile wurde noch nicht gezeigt.

**Fortsetzung:** Alle acht Läufe der vollen Runde 1 stehen in der Tabelle oben. Für die Auswertung neuer Runden dienen die Zeitstempel zur Zuordnung der Wiederholungen mit identischem Label. Vor einer Pause die Notizabfrage mit Enter abschließen, die markierten Dateien und das Protokoll vom Pi kopieren und bei Bedarf den Dashboard-Runner wieder starten. Weitere Runden bleiben für die Auswertung mit zurückgehaltenen Läufen erforderlich.

**Weiteraufnahme nach Mitternacht:** Person A und Person B setzen die volle Runde 1 mit `m-buecken-berkan` fort. Danach folgen Gehen und Stehen. Die Ergebnisse werden erst nach dem jeweiligen Qualitätscheck eingetragen. Die Anforderung für lokalen Betrieb und Offline-Training ist in [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md) festgehalten.

**Bücken im Detail.** Zwischen E und A lagen 1,4 s. Die größten Wearable-Lücken traten erst nach A auf. Das Prüfskript meldete `OK` und zeigte die Eingabe für die Laufnotiz. Anschließend wurde Gehen aufgenommen.

**Gehen im Detail.** Der Gehlauf wurde planmäßig ohne Zeitmarker abgeschlossen (`q` im Marker-Terminal). Alle 30 Fenster waren sauber. Der LiDAR-Hinweis blieb aus. Das Prüfskript meldete `OK` und zeigte die Notizabfrage. Als letzter Lauf in Runde 1 folgt `m-stehen-berkan`.

**Stehen im Detail.** Die ruhige Stehphase dauerte 11,4 s (E bis A). Die größte Wearable-Lücke von 0,36 s lag innerhalb dieser Phase. Der Qualitätscheck akzeptierte den Lauf mit 27/29 sauberen Fenstern. Ein LiDAR-Hinweis trat nicht auf.

**Runde 1 abgeschlossen.** Fünf Kernaktionen plus Bücken, Gehen und Stehen ergeben acht geprüfte Läufe. Der LiDAR-Hinweis trat in dieser Runde bei Rückenlage auf. In Seitenlage und in den sechs harmlosen Läufen blieb er aus. Das ist eine Beobachtung aus je einem markierten Versuch pro Aktion und keine Modellvalidierung. Auf dem Pi sind die Daten erfasst. Eine vollständige Übertragung der Serienläufe und die letzte Protokollzeile sind noch nicht bestätigt.

**Runde 2:** Rückenlage → Aufheben → Bodensitzen → Seitenlage → Stuhlsitzen. Die Label bleiben gleich. Die neuen Aufnahmen erhalten getrennte Zeitstempel.

**Entscheidung nach Runde 1:** Mindestprogramm für die restliche Aufnahme. Zwei weitere Kernrunden mit Person A und eine separate Fünfer-Runde mit Person B sind vorgesehen. Die Entscheidung und die entsprechende Rundentrennung für die Auswertung stehen in [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md).

## Runde 2 · Person A

| Lauf-ID | Urteil | Überlappung / Wearable-Rate | Größte Empfangslücke / saubere Fenster | Marker B / E / A | LiDAR |
| --- | --- | --- | --- | --- | --- |
| `m-liegen_ruecken-teilnehmer-lauf` | **OK mit Hinweis** | 31,3 s / 50,6 Hz (1704 Zeilen) | 0,10 s bei +21,2 s / 30 von 30 | +9,0 s / +12,1 s / +24,8 s | 328 Scans, 255 mit Geometrie, max. 1,08 m, kein Hinweis |
| `m-aufheben-teilnehmer-lauf` | **OK** | 31,1 s / 50,6 Hz (1697 Zeilen) | 0,12 s bei +7,0 s / 30 von 30 | +5,9 s / +7,1 s / +8,2 s | 328 Scans, 91 mit Geometrie, max. 0,48 m, kein Hinweis |
| `m-boden_sitzen-teilnehmer-lauf` | **OK** | 30,7 s / 50,6 Hz (1676 Zeilen) | 0,13 s bei +17,5 s / 29 von 29 | +8,2 s / +10,8 s / +21,2 s | 328 Scans, 230 mit Geometrie, max. 0,90 m im ganzen Lauf, kein Hinweis |
| `m-liegen_seite-teilnehmer-lauf` | **OK mit Hinweis** | 31,2 s / 50,5 Hz (1703 Zeilen) | 0,16 s bei +18,9 s / 30 von 30 | +5,6 s / +8,4 s / +24,2 s | 327 Scans, 232 mit Geometrie, max. 1,05 m, kein Hinweis |
| `m-sitzen-teilnehmer-lauf` | **OK** | 31,4 s / 50,5 Hz (1709 Zeilen) | 0,24 s bei +18,8 s / 30 von 30 | +6,6 s / +8,4 s / +19,7 s | 328 Scans, 191 mit Geometrie, max. 0,59 m, kein Hinweis |

**Rückenlage im Detail.** Die 12,7 s lange Liegephase hatte 127/127 Scans mit Geometrie, maximal 1,07 m Ausdehnung und 11 vollständig darin liegende saubere Fenster. Der LiDAR-Hinweis blieb aus. Der Maximalwert allein sagt nicht, wie lange der Cluster gleichzeitig ausgedehnt und ruhig blieb. Die genaue Ursache ist aus der Terminalausgabe offen. Der Lauf bleibt im Datensatz. Bei Rückenlage trat der LiDAR-Hinweis damit bisher in einem von zwei regulären Läufen auf. Die Notizabfrage wurde gezeigt. Aufheben wurde anschließend ebenfalls erfolgreich aufgenommen.

**Aufheben im Detail.** 30/30 saubere Fenster, 1,1 s von E bis A und kein LiDAR-Hinweis. Das Prüfergebnis war `OK`. Der Dialog für die Laufnotiz war in der gezeigten Ausgabe noch offen. Danach wurde Bodensitzen aufgenommen.

**Bodensitzen im Detail.** Die Sitzphase von E bis A dauerte 10,4 s. Alle 29 Fenster waren sauber. Die maximale LiDAR-Ausdehnung im gesamten Lauf lag bei 0,90 m, ohne LiDAR-Hinweis. Das Prüfergebnis war `OK`. Die Notizabfrage war noch offen. Danach wurde Seitenlage aufgenommen.

**Seitenlage im Detail.** E bis A dauerte 15,8 s. Alle 159 LiDAR-Scans in der Liegephase lieferten Geometrie. Die maximale Ausdehnung betrug dort 1,05 m. Der LiDAR-Hinweis blieb aus, obwohl 14 saubere Fenster vollständig in der Liegephase lagen. Aus dem Maximalwert allein lässt sich die Dauer eines zugleich ausgedehnten und ruhigen Clusters nicht ableiten. Damit gab es in beiden bisherigen Seitenlage-Läufen keinen LiDAR-Hinweis. Das Prüfergebnis war `OK mit Hinweis`, die Notizabfrage war noch offen. Stuhlsitzen schloss die Runde anschließend ab.

**Stuhlsitzen im Detail.** Die Phase E bis A dauerte 11,3 s. Alle 30 Fenster waren sauber. Der LiDAR-Hinweis blieb aus. Das Prüfergebnis war `OK`. Ob die Laufnotiz danach abgeschlossen wurde, ist in der gezeigten Ausgabe offen.

**Runde 2 abgeschlossen.** Alle fünf Kernaktionen sind geprüft und akzeptiert. Von den vier Liegeläufen in Runde 1 und 2 erzeugte bisher nur die erste Rückenlage einen LiDAR-Hinweis. Das beschreibt diese vier Aufnahmen und ist keine Modellvalidierung. Es bleiben zehn Läufe im Mindestprogramm. Runde 3 (Person A) und Runde P (Person B) bestehen aus je Rückenlage, Aufheben, Bodensitzen, Seitenlage und Stuhlsitzen.

## Runde 3 · Person A

| Lauf-ID | Urteil | Überlappung / Wearable-Rate | Größte Empfangslücke / saubere Fenster | Marker B / E / A | LiDAR |
| --- | --- | --- | --- | --- | --- |
| `m-liegen_ruecken-teilnehmer-lauf` | **OK** | 31,2 s / 50,5 Hz (1701 Zeilen) | 0,10 s bei +17,9 s / 30 von 30 | +5,8 s / +7,9 s / +18,8 s | 328 Scans, 204 mit Geometrie, max. 1,07 m, Hinweis in 46 Scans, zuerst +14,1 s |
| `m-aufheben-teilnehmer-lauf` | **OK** | 31,3 s / 50,5 Hz (1707 Zeilen) | 0,07 s bei +14,1 s / 30 von 30 | +7,4 s / +8,6 s / +9,4 s | 328 Scans, 74 mit Geometrie, max. 0,46 m, kein Hinweis |
| `m-boden_sitzen-teilnehmer-lauf` | **OK** | 31,1 s / 50,6 Hz (1692 Zeilen) | 0,32 s bei +12,0 s / 28 von 30 | +5,4 s / +7,5 s / +17,8 s | 329 Scans, 184 mit Geometrie, max. 0,82 m im ganzen Lauf, kein Hinweis |
| `m-liegen_seite-teilnehmer-lauf` | **OK mit Hinweis** | 31,0 s / 50,5 Hz (1691 Zeilen) | 0,10 s bei +20,7 s / 30 von 30 | +6,3 s / +8,5 s / +21,4 s | 328 Scans, 230 mit Geometrie, max. 0,61 m im ganzen Lauf, kein Hinweis |
| `m-sitzen-teilnehmer-lauf` | **OK** | 30,9 s / 50,5 Hz (1682 Zeilen) | 1,11 s bei +20,8 s / 24 von 29 | +6,9 s / +8,4 s / +20,8 s | 328 Scans, 210 mit Geometrie, max. 0,62 m, kein Hinweis |

**Rückenlage im Detail.** E bis A dauerte 10,9 s. Alle 109 Scans in der Phase hatten Geometrie, mit maximal 1,07 m Ausdehnung. Neun saubere Fenster lagen vollständig in der Liegephase. Der erste LiDAR-Hinweis lag rund 6,2 s nach E. Damit gab es bislang in zwei von drei Rückenlage-Läufen einen LiDAR-Hinweis. Das Prüfergebnis war `OK`, die Notizabfrage stand in der gezeigten Ausgabe noch offen. Anschließend wurde Aufheben aufgenommen.

**Aufheben im Detail.** 30/30 saubere Fenster, 0,8 s von E bis A und kein LiDAR-Hinweis. Das Prüfergebnis war `OK`, die Notizabfrage war noch offen. Anschließend wurde Bodensitzen aufgenommen.

**Bodensitzen im Detail.** Die Phase E bis A dauerte 10,3 s. 28 von 30 Fenstern waren sauber. Die größte Empfangslücke lag bei +12,0 s innerhalb der Sitzphase. Der LiDAR-Hinweis blieb aus. Das Prüfergebnis war `OK`, die Notizabfrage war noch offen. Anschließend wurde Seitenlage aufgenommen.

**Seitenlage im Detail.** E bis A dauerte laut Prüfung 13,0 s. Alle 129 Scans der Liegephase lieferten Geometrie. Die maximale Ausdehnung in der Liegephase lag gerundet bei 0,60 m, der LiDAR-Hinweis blieb aus. 11 saubere Fenster lagen vollständig in dieser Phase. Bei von Person A Seitenlage gab es damit in keinem der drei markierten Läufe einen LiDAR-Hinweis. Das Prüfergebnis war `OK mit Hinweis`. In der gezeigten Ausgabe war die Notizabfrage noch offen. Anschließend wurde Stuhlsitzen aufgenommen.

**Stuhlsitzen im Detail.** 12,4 s von E bis A, 24/29 saubere Fenster. Die größte Empfangslücke begann ungefähr bei A. Der LiDAR-Hinweis blieb aus. Das Prüfergebnis war `OK`, die Notizabfrage war noch offen.

**von Person A Aufnahmen abgeschlossen.** 18 akzeptierte Läufe: drei vollständige Kernrunden mit je fünf Aktionen und drei Zusatzläufe aus Runde 1. In den sechs markierten Liegeläufen meldete der LiDAR bei zwei Rückenlagen einen Hinweis (2/3 Rückenlage und 0/3 Seitenlage). In allen zwölf harmlosen Läufen blieb der Hinweis aus. Das sind Beobachtungen aus den Aufnahmeprotokollen, noch keine Validierung eines trainierten Modells. Noch offen sind fünf Kernläufe mit Person B für Runde P. Sie bleiben vollständig aus Training und Schwellenwahl. Für den Personenwechsel Wearable an dasselbe Handgelenk und in dieselbe Orientierung setzen, Label `-adem` in beiden Terminals verwenden. Person A setzt jetzt die Marker.

## Runde P · Person B

| Lauf-ID | Urteil | Überlappung / Wearable-Rate | Größte Empfangslücke / saubere Fenster | Marker B / E / A | LiDAR |
| --- | --- | --- | --- | --- | --- |
| `m-liegen_ruecken-teilnehmer-lauf` | **WIEDERHOLEN** | 27,5 s / 50,5 Hz (1512 Zeilen) | 1,16 s bei +9,4 s / 24 von 26 | +9,2 s / +11,2 s / +21,7 s | 337 Scans, 226 mit Geometrie, max. 1,28 m, Hinweis in 51 Scans, zuerst +16,8 s |
| `m-liegen_ruecken-teilnehmer-lauf` | **OK** | 30,9 s / 50,5 Hz (1683 Zeilen) | 1,18 s bei +8,5 s / 26 von 29 | +6,3 s / +8,6 s / +19,9 s | 328 Scans, 239 mit Geometrie, max. 1,28 m, Hinweis in 50 Scans, zuerst +14,9 s |
| `m-aufheben-teilnehmer-lauf` | **OK** | 31,5 s / 50,5 Hz (1715 Zeilen) | 1,17 s bei +19,2 s / 27 von 30 | +6,6 s / +7,2 s / +7,9 s | 328 Scans, 109 mit Geometrie, max. 0,48 m, kein Hinweis |
| `m-boden_sitzen-teilnehmer-lauf` | **OK mit Hinweis** | 31,2 s / 50,0 Hz (1687 Zeilen) | 1,17 s bei +32,3 s und +30,7 s / 22 von 30 | +5,6 s / +7,9 s / +22,1 s | 328 Scans, 269 mit Geometrie, max. 0,70 m, kein Hinweis |
| `m-liegen_seite-teilnehmer-lauf` | **OK** | 30,8 s / 50,5 Hz (1679 Zeilen) | 0,13 s bei +14,6 s / 29 von 29 | +8,3 s / +16,1 s / +28,2 s | 327 Scans, 299 mit Geometrie, max. 1,38 m, Hinweis in 148 Scans, zuerst +13,3 s |
| `m-sitzen-teilnehmer-lauf` | **OK** | 30,1 s / 45,5 Hz (1495 Zeilen) | 0,30 s bei +24,2 s / 24 von 29 | +8,3 s / +11,9 s / +25,0 s | 327 Scans, 228 mit Geometrie, max. 0,53 m, kein Hinweis |

**Erste Rückenlage.** E bis A dauerte 10,5 s. 106/106 Scans in der Phase enthielten Geometrie, mit maximal 1,28 m Ausdehnung und einem Hinweis in 50 Scans. Neun saubere Fenster lagen vollständig in der Liegephase. Der einzige gemeldete Ablehnungsgrund war eine gemeinsame Aufnahmedauer von 27,5 s bei mindestens 30 s. Was den gemeinsamen Zeitraum verkürzte, geht aus der Ausgabe allein nicht hervor. Die Aufnahme bleibt im Archiv und wird gemäß Aufnahmeplan nicht als Testlauf gewertet. Die Notizabfrage war noch offen. Danach folgte die Wiederholung unter demselben Label.

**Rückenlage in der Wiederholung.** 11,3 s von E bis A, 113/113 LiDAR-Scans mit Geometrie und 8 vollständig darin liegende saubere Fenster. Der LiDAR-Hinweis kam rund 6,3 s nach E. Der Check meldete `OK`; die Notizabfrage war noch offen. Das ist der erste akzeptierte Fremdtestlauf. Danach folgte Aufheben.

**Aufheben.** Der Check meldete `OK` mit 27/30 sauberen Fenstern. Die größte Empfangslücke trat nach A auf. Ein LiDAR-Hinweis blieb aus. Die Notizabfrage war noch offen. Danach folgte Bodensitzen.

**Bodensitzen.** E bis A dauerte 14,2 s. Die drei größten Empfangslücken lagen nach A. Der LiDAR-Hinweis blieb aus. Der Check meldete `OK mit Hinweis` wegen 22/30 sauberen Fenstern (73 %). Die Notizabfrage war noch offen. Danach folgte Seitenlage.

**Seitenlage.** E bis A dauerte 12,1 s, mit 121/121 Scans mit Geometrie, maximal 1,29 m Ausdehnung und einem LiDAR-Hinweis in 119 Scans innerhalb dieser Phase. Zehn saubere Fenster lagen vollständig in der Liegephase. Der erste LiDAR-Hinweis lag bei +13,3 s, rund 2,8 s vor Marker E und nach B. Der frühe Hinweis wird separat von Alarmen nach E dokumentiert. Anders als bei von Person A drei Seitenlage-Läufen war der Hinweis bei von Person B Aufnahme vorhanden. Der Check meldete `OK`, die Notizabfrage war noch offen. Danach folgte Stuhlsitzen als letzter Lauf.

**Stuhlsitzen.** E bis A dauerte 13,1 s. Der Lauf erfüllte mit 30,1 s knapp die Mindestüberlappung. 24/29 Fenster waren sauber und der LiDAR-Hinweis blieb aus. Der Check meldete `OK`. Die Notizabfrage war noch offen, die letzte Zeile in `protokoll.csv` ist damit noch nicht bestätigt.

## Aufnahmeserie abgeschlossen

- **23 akzeptierte Serienläufe:** 18 von Person A (15 Kernläufe in drei Runden und drei Zusatzläufe) und fünf getrennt zurückgehaltene Kernläufe von Person B. Der erste Rückenlage-Versuch mit Person B und die früheren Probeläufe gehören nicht zur Modellbewertung.
- In den **acht akzeptierten Liegeläufen** trat der LiDAR-Hinweis in **vier** auf (drei Rückenlagen und eine Seitenlage). In **keinem der 15 harmlosen Läufe** trat laut Prüfprotokoll ein LiDAR-Hinweis auf. Das sind Beobachtungen zum protokollierten LiDAR-Hinweis auf Laufebene. Die Live-Fusionsregel und die Klassifikatoren müssen separat ausgewertet werden.
- **Nächster Schritt:** letzte Notiz am Pi mit Enter abschließen, die markierten Dateien und `protokoll.csv` vollständig auf den ThinkPad kopieren und den Export prüfen. Erst dann Fenster und Marker für den lokalen Modellvergleich verarbeiten. die fünf von Person B akzeptierte Läufe bleiben vollständig außerhalb von Training und Schwellenwahl. Die aktuell beim Recorder eingestellte LiDAR-Schwelle ist weiter nicht separat durch die Terminalausgabe bestätigt.

**Lokaler Modellvergleich nach der Aufnahmeserie:** Alle 23 akzeptierten Läufe samt Markerdateien und Prüfprotokoll wurden auf dem ThinkPad eingelesen. Methoden, Ergebnisse je Person, Reproduktion und offene Demo-Abnahme stehen in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).
