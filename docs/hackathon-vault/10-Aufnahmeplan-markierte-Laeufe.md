---
title: SilentGuard · Aufnahmeplan markierte Läufe
erstellt: 2026-12-05 22:45 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-06 00:47
tags: [hackathon, silentguard, ml, aufnahme, plan]
---

# SilentGuard · Aufnahmeplan markierte Läufe (Nacht 05./06.12.)

**Ziel:** Neue Läufe mit Zeitmarkern, auf denen vier Verfahren fair verglichen werden: Live-Regel (3 g + LiDAR), LiDAR-Hinweis allein, z-Score und logistische Regression. Die Live-Demo bleibt regelbasiert. Das Modell wird Sonntag gegen Mittag eingefroren. Hintergrund und alte Läufe: [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md).

**Warum diese Läufe:** In den acht alten Läufen trennt das LiDAR Liegen bereits vollständig: 1,14 m Ausdehnung gegenüber höchstens 0,50 m, Hinweis in 12 Fenstern gegenüber 0. Die Handgelenk-Lage beim Liegen und beim Sitzen unterscheidet sich nur um ca. 16°. Mehr Läufe derselben Art zeigen deshalb nichts Neues. Neu dazu kommen die Fälle, in denen das LiDAR allein Probleme bekommen dürfte: **seitlich gekrümmt liegen** (könnte übersehen werden) und **bewusst auf dem Boden sitzen** (könnte Fehlalarm geben).

**Positivklasse:** „Person liegt am Boden“. Das ist kein echter Sturz und wird im Pitch auch so genannt.

---

**Umsetzung, 23:58 MEZ:** Der markierte Probelauf am Pi ist bestanden: 50,6 Hz, 31/31 saubere Fenster, 0,08 s größte Lücke und alle drei Marker. Nach einem Wearable-Ausfall wurde der LIS2DH per USB-Diagnose zunächst nicht und anschließend wieder bei 0x18 erkannt. Der anschließende Lauf an Powerbank und WLAN war erfolgreich. Runde 1 ist mit allen acht akzeptierten Läufen vollständig. Als Nächstes folgt Runde 2 mit fünf Kernaktionen. Status und Messwerte: [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md).

## 1. Rollen

| Rolle | Wer | Aufgabe |
|---|---|---|
| Proband | Person A (Runden 1–4), Person B (Runde P) | führt die Aktion aus, Wearable am Handgelenk |
| Bediener | jeweils der andere, am ThinkPad mit zwei SSH-Terminals zum Pi | startet Recorder und Marker, sagt die Zeiten an, prüft das Ergebnis |

## 2. Einmaliges Setup (ca. 15 min)

1. **Werkzeuge auf den Pi kopieren** (ThinkPad-Terminal, fragt nach dem Pi-Passwort):
   ```bash
   scp ~/Schreibtisch/KA-IGNITE-Hackathon/ml-auswertung/pi-tools/marker.py \
       ~/Schreibtisch/KA-IGNITE-Hackathon/ml-auswertung/pi-tools/check_run.py \
       pi-user@192.0.2.2:~/lidar-probe/
   ```
2. **UDP-Port 5005 freimachen.** Auf dem Pi `ss -lunp 'sport = :5005'` ausführen. Läuft dort noch `live_fusion.py` oder das Dashboard, im zugehörigen Terminal mit `Ctrl+C` beenden. **Nach der Session die Demo wieder starten** (Abschnitt 6).
3. **Raum und LiDAR.** Gleicher Aufbau wie bei den Läufen ab 21:35. Wurden LiDAR, Stuhl oder Möbel bewegt: Raumkarte mit leerem Stuhl neu aufnehmen und Rechteck neu speichern ([09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md) §1). Prüfen:
   - Die Liegefläche für Rücken- **und** Seitenlage liegt komplett im Rechteck.
   - Die Stuhlposition und die Stelle für den Gegenstand zum Aufheben (z. B. Flasche) mit Tape am Boden markieren.
   - Eine Unterlage oder Matte nur verwenden, wenn sie schon beim Raumscan lag. Sonst Raumkarte neu.
   - Kabel (LiDAR-USB, Powerbank) aus dem Liegebereich räumen.
4. **Wearable.** Dasselbe Handgelenk wie bei den bisherigen Läufen und dieselbe Ausrichtung. Mit Edding oder Tape am Band markieren, z. B. einen Pfeil Richtung Finger. Person B trägt es in Runde P genauso. Powerbank voll.
5. **WLAN stabil halten.** Den Pi und das iPhone mit Hotspot nah an die Testfläche legen (≤ 2 m). Die Hotspot-Einstellungsseite offen und das iPhone entsperrt lassen. Keine anderen Geräte mit viel Traffic im Hotspot.
   - Hinweis für Person B: Die Lücke von 10,36 s im alten `train-sit` passt zum 10-s-Reconnect-Intervall der Firmware (`kWifiRetryMs = 10000`). Wahrscheinlich ist das WLAN abgebrochen, es fehlten also nicht nur einzelne Pakete. Optional `WiFi.setSleep(false)` nach `WiFi.mode(WIFI_STA)` setzen. Nur ändern, wenn die Demo danach noch einmal getestet wird.
6. **Probelauf.** Label `m-probe-berkan`, einmal mit allen Markern durchklicken (Ablauf siehe Abschnitt 3). Die Prüfung muss `OK` zeigen. Probeläufe ignoriert die Auswertung.

## 3. Ablauf pro Lauf (35 s)

**Label-Schema:** `m-<aktion>-<person>`, z. B. `m-liegen_ruecken-berkan`. Aktionen mit Unterstrich schreiben, nicht mit Bindestrich. Den Zeitstempel hängt `record-trial.sh` selbst an.

| Terminal | Befehl (auf dem Pi) |
|---|---|
| 1 | `bash ~/lidar-probe/record-trial.sh m-liegen_ruecken-berkan` |
| 2 (direkt danach) | `python3 ~/lidar-probe/marker.py m-liegen_ruecken-berkan` |

Tipp: Mit Pfeil-hoch wiederholen und das Label nur ändern, wenn die Aktion wechselt.

| Zeit | Proband | Bediener |
|---|---|---|
| 0–5 s | steht ruhig außerhalb der Fläche | zählt ab Start von Terminal 1 bis 5, dann „los“ |
| ca. 5–8 s | geht zur Position | — |
| — | beginnt die Aktion (absenken, bücken, setzen) | **Enter = B** |
| — | Endposition erreicht (liegt, sitzt, Hand am Gegenstand) | **Enter = E** |
| ca. 10 s | hält ruhig | zählt laut bis 10 |
| — | beginnt aufzustehen oder sich aufzurichten | **Enter = A** |
| bis 35 s | verlässt die Fläche, wartet außerhalb | wartet auf die Prüfung |

Danach zeigt Terminal 2 die Prüfung (`OK`, `OK mit Hinweis` oder `WIEDERHOLEN`), fragt nach einer Notiz und schreibt eine Zeile nach `~/lidar-probe/protokoll.csv`.

- Marker zu früh gedrückt: `u` + Enter nimmt den letzten zurück.
- Bei `gehen` sind keine Marker nötig, gleich `q` + Enter.
- **`WIEDERHOLEN`:** denselben Lauf mit demselben Label noch einmal. Die Auswertung ignoriert alles, was im Protokoll als `WIEDERHOLEN` steht.
- **„LiDAR-Hinweis blieb in der Liegephase aus“** ist ein echter Befund und **kein Grund zum Wiederholen**, solange die Prüfung sonst ok ist. Besonders bei `liegen_seite`.

### Aktionen

| Label | Genau so ausführen | Marker | Klasse |
|---|---|---|---|
| `liegen_ruecken` | langsam auf den Rücken legen, Arme neben dem Körper, ca. 10 s ruhig | B, E, A Pflicht | positiv |
| `liegen_seite` | auf die Seite legen, Knie angezogen, ca. 10 s ruhig | B, E, A Pflicht | positiv |
| `aufheben` | zum markierten Gegenstand, aufheben, aufrichten, Gegenstand zurücklegen außerhalb des Laufs | B = bücken, E = Hand am Gegenstand, A = aufrichten | negativ |
| `boden_sitzen` | bewusst auf den Boden setzen, Beine ausgestreckt, ca. 10 s | B, E, A | negativ (schwierig für LiDAR) |
| `sitzen` | auf den Stuhl, Füße am Boden, **Hände auf den Oberschenkeln**, ca. 10 s | B, E, A | negativ (schwierig für die Handgelenk-Lage) |
| `buecken` | ohne Gegenstand bücken, ca. 2 s, aufrichten | B, E, A | negativ |
| `stehen` | in die Fläche, ca. 15 s ruhig stehen | B = betritt die Fläche, E = steht still, A = geht los | negativ |
| `gehen` | zweimal normal durch die Fläche | keine | negativ |
| `matte` (optional) | **nur mit dicker Matte:** aus dem Knien kontrolliert seitlich auf die Matte, liegen bleiben | B, E, A Pflicht | positiv, nur beschreibend |

## 4. Reihenfolge: in Runden, nicht in Blöcken

Jede Runde enthält jede Kernaktion einmal. Wenn die Zeit ausgeht, sind die fertigen Runden trotzdem vollständig. Eine nachlassende Verbindung oder ein leerer Akku betrifft dann alle Aktionen gleich. Außerdem kann die Auswertung jeweils eine ganze Runde zurückhalten.

| Runde | Proband | Läufe | Anzahl |
|---|---|---|---:|
| 1 | Person A | liegen_ruecken, aufheben, boden_sitzen, liegen_seite, sitzen, buecken, gehen, stehen | 8 |
| 2 | Person A | liegen_ruecken, aufheben, boden_sitzen, liegen_seite, sitzen | 5 |
| 3 | Person A | wie Runde 1 | 8 |
| 4 | Person A | wie Runde 2 | 5 |
| P | Person B | liegen_ruecken, aufheben, boden_sitzen, liegen_seite, sitzen | 5 |
| optional | Person A | matte ×3 | 3 |

**Zeit:** pro Lauf ca. 35 s plus 30–45 s für Prüfung und Umsetzen, also gut 1 min. Runden 1–4 dauern ca. 35 min, Runde P ca. 6 min, mit Setup ca. 1 h.
**Mindestprogramm bei Zeitnot:** Runden 1–3 mit den fünf Kernaktionen (15 Läufe, ca. 20 min) plus Runde P.
**Runde P** ist der Test mit einer anderen Person. Sie wird nie für Training oder Schwellenwahl verwendet.

## 5. Sicherheit

- Kein echter Sturz und kein Aufprall auf hartem Boden. Langsam hinlegen und dabei abstützen.
- `matte` nur auf einer dicken Turn- oder Weichbodenmatte und nur aus dem Knien. Sofort aufhören, wenn etwas wehtut.

## 6. Nach der Session

1. **Daten auf den ThinkPad holen:**
   ```bash
   scp 'pi-user@192.0.2.2:~/lidar-probe/m-*' 'pi-user@192.0.2.2:~/lidar-probe/protokoll.csv' ~/lidar-probe/
   ```
2. **Auswerten:** `ml-auswertung/eval_supervised.py` (umgesetzt, Ergebnisse in [12-ML-Serienvergleich](12-ML-Serienvergleich.md)). Die Tabelle für die Jury kommt nach [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md).
3. **Demo wieder starten** (Befehl in [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md)) und einmal Liegen prüfen.

## 7. Auswertungsregeln, vor der Aufnahme festgelegt

Diese Regeln werden nach Sichtung der neuen Daten **nicht** mehr angepasst. Weicht die Auswertung davon ab, steht das als Abweichung im Ergebnis.

- **Fenster:** 2 s, Schritt 1 s, Mindestabdeckung wie bisher. Fenster mit einer Wearable-Lücke über 250 ms fallen raus.
- **Labels:** Positiv sind Fenster, die komplett zwischen E und A eines Positivlaufs liegen. Fenster, die [B, A + 3 s] eines Positivlaufs nur teilweise berühren, gehen nicht ins Training. Alle Fenster in Negativläufen und außerhalb von [B, A + 3 s] sind negativ.
- **Merkmale der logistischen Regression:** `peak_g`, `variation_g`, die Mittelwerte von gx, gy und gz (Lage des Handgelenks, normiert), Median der LiDAR-Ausdehnung, Ruhezeit, Merker „Geometrie fehlt“. Fehlende LiDAR-Werte werden nicht als 0 m behandelt. Standardisierung und Klassengewichte werden nur auf den Trainingsdaten des jeweiligen Durchgangs berechnet.
- **Verfahren und Alarm pro Lauf:**
  - *Regel:* Replay von `pi/fusion.py` (Spitze über 3 g, LiDAR-Hinweis innerhalb von 8 s). Alarm, wenn das Replay im Lauf „Sturzverdacht“ meldet.
  - *LiDAR-Hinweis allein:* Alarm, wenn `lidar_hint` im Lauf auftritt.
  - *z-Score:* trainiert auf den Negativläufen der Trainingsrunden. Fensterschwelle ist das 99. Perzentil der Trainings-Negativfenster. Alarm bei mindestens 3 aufeinanderfolgenden Fenstern darüber.
  - *Logistische Regression:* Alarm bei p ≥ 0,5 in mindestens 3 aufeinanderfolgenden Fenstern.
- **Validierung:** Jede Runde von Person A wird einmal zurückgehalten und mit den übrigen trainiert (4 Durchgänge). Danach wird das Endmodell auf allen Läufen von Person A trainiert und genau einmal auf Runde P angewendet.
- **Kennzahlen pro Verfahren:**
  - „Liegen erkannt: X von Y“, getrennt nach Rücken- und Seitenlage
  - „Alarm in harmlosen Läufen: Z von N“, aufgeschlüsselt nach Aktion
  - Verzögerung von Marker E bis zum Alarm
- **Zusatzvergleich, nur beschreibend:** logistische Regression nur mit LiDAR-Merkmalen, nur mit Wearable-Merkmalen und mit beiden.
- **Grenzen, die im Ergebnis genannt werden:** eine Testperson plus eine Person im Fremdtest, ein Raum, kein echter Sturz und wenige Läufe pro Aktion.

## Dateien

- [marker.py](ml-auswertung/pi-tools/marker.py): Marker setzen, auf das Ende der Aufnahme warten, prüfen, Protokoll schreiben
- [check_run.py](ml-auswertung/pi-tools/check_run.py): Qualitätscheck, auch einzeln: `python3 ~/lidar-probe/check_run.py [STEM ...]`. Die Kriterien: WLAN-Aussetzer über 3 s, weniger als 50 % saubere Fenster, unter 40 Hz, Marker fehlen oder liegen außerhalb der Aufnahme, weniger als 4 saubere Fenster in der Liegephase.
- An den acht alten Läufen getestet: `train-sit` (10,36 s Lücke) und `train-stand` (36 Hz) würden als `WIEDERHOLEN` markiert, die übrigen sechs als ok.

## 8. Betrieb ohne Internet

- **Demo:** Das Wearable sendet per lokalem WLAN an UDP 5005. Der LiDAR liefert per USB an denselben Pi. Fusion und Dashboard laufen auf dem Pi, dessen eigener Browser `http://127.0.0.1:8080` öffnet. Für diese Datenkette wird kein externer Dienst verwendet. WLAN und Internetzugang sind getrennte Voraussetzungen. Wie der iPhone-Hotspot sich ohne Internet-Uplink verhält, muss am konkreten Aufbau geprüft werden.
- **Training:** Rohdateien und Modellvergleich bleiben auf dem ThinkPad. Geplant ist zunächst eine lokale logistische Regression als Offline-Vergleich. Die fünf Kernläufe aus Runde 1 reichen zum Prüfen der Verarbeitung und Markerzuordnung. Eine Auswertung mit zurückgehaltenen vollständigen Runden braucht zusätzliche Aufnahmen. Das Auswerteskript ist umgesetzt und die Serie wurde lokal ausgewertet. Die Demo verwendet die regelbasierte Fusion.
- **Abnahme:** Vor dem Pitch die Demo einmal bei weiterhin funktionierendem lokalem WLAN, aber ohne Internet-Uplink starten. Wearable-Daten, LiDAR-Daten, Dashboard und die vereinbarte kontrollierte Alarmprobe prüfen. Dieser End-to-End-Test ohne Internet wurde noch nicht bestätigt.

## 9. Gewählter Aufnahmeumfang

Nach der vollständigen Runde 1 wurde für die weiteren Aufnahmen das **Mindestprogramm** gewählt. Runde 1 umfasst fünf Kernläufe plus Bücken, Gehen und Stehen. Es folgen **Runde 2 und Runde 3 mit je fünf Kernläufen von Person A** und **Runde P mit fünf separat zurückgehaltenen Kernläufen von Person B**. Runde 4 sowie die drei Zusatzläufe in Runde 3 entfallen. Damit sind **15 Läufe offen** und **23 tatsächlich geplante Aufnahmen** einschließlich der drei bereits vorhandenen Zusatzläufe aus Runde 1. Diese Zusatzläufe gehören nicht zum balancierten Kernvergleich und können separat beschrieben werden.

Für den Vergleich auf von Person A Kernläufen wird jede der drei vollständigen Runden einmal als Gruppe zurückgehalten und auf den anderen beiden trainiert. von Person B Runde bleibt bis zum separaten Personentest aus Training und Schwellenwahl. Runde 2 ist vollständig. Der nächste Lauf ist Rückenlage in Runde 3, danach folgt Runde P. Die übrigen Kernaktionen folgen in der festgelegten Reihenfolge: Aufheben, Bodensitzen, Seitenlage und Stuhlsitzen.

**Stand 2026-12-06 00:31 MEZ:** die drei Runden von Person A sind vollständig (18 akzeptierte Läufe einschließlich der drei Zusatzaufnahmen). Offen sind die fünf von Person B separate Kernläufe für Runde P, beginnend mit Rückenlage. Siehe [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md).

**Lokaler Modellvergleich nach der Aufnahmeserie:** Alle 23 akzeptierten Läufe samt Markerdateien und Prüfprotokoll wurden auf dem ThinkPad eingelesen. Methoden, Ergebnisse je Person, Reproduktion und offene Demo-Abnahme stehen in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).
