---
title: SilentGuard · Live-ML im Schattenmodus, Stresstest und Pitch-Grafiken
erstellt: 2026-12-06 03:00 (Europe/Berlin)
tags: [hackathon, silentguard, ml, edge-ai, pitch, stresstest]
---

# SilentGuard · Live-ML im Schattenmodus, Stresstest und Pitch-Grafiken

**Stand 06.12.2026, ca. 03:00 MEZ.** In der Nacht ohne Hardware gebaut und nur mit den 23 aufgenommenen Läufen geprüft:
- Das Modell läuft jetzt auch im Live-Pfad auf dem Pi. Es steht als eigene Zeile im Dashboard und löst den Alarm **nie** aus (Schattenmodus).
- Eine Replay-Demo dient als Notfall-Backup.
- Ein Stresstest prüft die Auswertung.
- Zwei Grafiken für den Pitch sind fertig.

> [!note] Nachtrag 06.12. 10:25
> - Am 06.12. auf der Hardware getestet und von Person B gemergt (PR #24/#25).
> - Danach kam der Langlieger-Alarm dazu: Die KI zeigt „On floor“ statt „Fall pattern“ und alarmiert optional nach 15 s am Boden. Er ist nach Review über PR #27 auf `main`.
> - Stand, Tests und Demo-Regeln stehen ganz oben in [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md).

*(Ursprünglicher Stand der Nacht:)* **Noch nichts ist committet oder gepusht, und auf dem Pi wurde nichts verändert.** Der Hardware-Test steht morgen früh aus, Ablauf in [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md). Grundlage: [12-ML-Serienvergleich](12-ML-Serienvergleich.md).

## 1. Live-ML im Schattenmodus

**Was es macht:**
- Mit `--ml-model` berechnet `pi/live_fusion.py` jede Sekunde den Score der logistischen Regression über die letzten 2 s, mit denselben Merkmalen und Regeln für die Fenster wie die Offline-Auswertung.
- Das Dashboard zeigt eine zusätzliche Zeile „On-device AI“ mit Balken und Prozentwert.
- Bei drei Fenstern hintereinander mit Score ≥ 0,5 erscheint dort **„Fall pattern“**, und auf stderr wird eine Zeile `ml_status` ausgegeben.
- Ohne `--ml-model` läuft alles exakt wie bisher.

**Modell:** `pi/models/silentguard-logreg-20261206.json`, trainiert auf **allen 23 akzeptierten Läufen** (Person A 18, Person B 5; 582 Fenster, davon 82 Liegen). Für dieses Endmodell gibt es keinen eigenen Test mehr. Die Zahlen für die Jury bleiben die aus [12-ML-Serienvergleich](12-ML-Serienvergleich.md) mit zurückgehaltenen Runden.

**Geprüft:**
- **Gleichheit von Live und Offline:** Alle 23 Läufe wurden durch den echten Live-Pfad gespielt (`LiveInputs` + `MlScorer`). In **661/661 Fenstern** stimmt der Score mit der Offline-Berechnung überein, maximale Abweichung 6,7 · 10⁻¹⁶. Die ausgelösten KI-Ereignisse sind in allen Läufen identisch. Skript: [check_live_scorer.py](ml-auswertung/check_live_scorer.py).
- **Unit-Tests:** 18 Tests (12 neu plus die 6 bisherigen) bestehen: `python3 -B -m unittest discover -s pi -p 'test_*.py'`.
- **Rechenzeit** für Merkmale plus Modell pro Fenster auf dem ThinkPad: Median **0,20 ms** (synthetische Daten) bzw. **0,26 ms** (echte Läufe). **Auf dem Pi noch nicht gemessen**, siehe Abschnitt 2.
- **Dashboard:** Mit einem Screenshot bei 1024×600 geprüft, alles passt ohne Scrollen auf den Bildschirm. Screenshot: Dashboard mit KI-Zeile, Replay (im Teamarchiv).

**Code:**
- Lokaler Branch `feat/pi-ml-score` im Worktree `~/thermalguard-ml-score`, Basis GitHub-`main` `e31024a`. Noch nicht committet.
- Neue Dateien: `pi/ml_score.py`, `pi/test_ml_score.py`, `pi/replay_dashboard.py`, `pi/bench_ml_score.py`, `pi/models/silentguard-logreg-20261206.json`.
- Geänderte Dateien: `pi/live_fusion.py`, `pi/dashboard.py`, `pi/dashboard.html`, `pi/README.md`.
- LiDAR (Track 1): `environmental/lidar/lidar_test.py` gibt zusätzlich `cluster_extent_m` und `cluster_still_s` aus, dieselbe Änderung wie in `3e14ab3`. Dokumentiert in `docs/environmental-to-pi.md`.
- **Laut `CLAUDE.md` gehören die beiden Tracks nicht in eine Änderung.** Beim Committen deshalb zwei Commits bzw. zwei PRs: `feat(lidar): …` für `environmental/` + `docs/`, und `feat(pi): …` für `pi/`.

**Offline-Skripte im Vault:** [export_model.py](ml-auswertung/export_model.py) (Modell exportieren), [check_live_scorer.py](ml-auswertung/check_live_scorer.py) (Live gleich Offline).

## 2. Morgen früh am Pi

Der vollständige Ablauf mit allen Befehlen, Tests, Entscheidung um 10:30, Replay-Backup und Störungstabelle steht in [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md). Er ersetzt die frühere Kurzfassung an dieser Stelle.

## 3. Stresstest der Auswertung (nur Prüfung, keine Anpassung)

Skript: [stresstest-20261206.py](ml-auswertung/stresstest-20261206.py). Gleiche Daten, Merkmale und zurückgehaltene Runden wie in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).

1. **Exakter Permutationstest:** Innerhalb jeder Runde wurden alle Möglichkeiten durchgerechnet, zwei der fünf Läufe als „Liegen“ zu labeln (1.000 Zuordnungen, die echte eingeschlossen). Jedes Mal lief die komplette Auswertung mit zurückgehaltenen Runden. Nur **3 von 1.000** Zuordnungen schnitten mindestens so gut ab wie die echte (Erkennung minus Fehlalarmrate 0,78): **exaktes p = 0,003**. Mit zufälligen Labels liegt der Median bei 0,00, das 95. Perzentil bei 0,50. Das Modell trennt Liegen in von Person A Daten also deutlich besser als Zufall. Über andere Personen oder Räume sagt das nichts.
2. **Empfindlichkeit:** 27 Einstellungen (Schwelle 0,4/0,5/0,6 × 2/3/4 Fenster × L2 0,1/1/10).
   - Person A Liegen: **6/6 in allen 27**. Fehlalarme bei Person A zwischen 0/9 und 5/9, bei der vorab festgelegten Einstellung 2/9.
   - Person B: **2/2 erkannt und 2/3 Fehlalarme in allen 27**. von Person B Fehlalarme liegen also nicht an der Schwelle.
   - Die vorab festgelegte Einstellung bleibt das berichtete Ergebnis. Eine höhere Schwelle wird nicht nachträglich gewählt.
3. **Umgekehrte Richtung**, trainiert nur auf von Person B 5 Läufen: Bei Person A **2/6 erkannt**, 0/9 Fehlalarme, 0/3 in den Zusatzläufen. Verpasst wurden zwei Seiten- und zwei Rückenlagen. Mit einer einzigen Trainingsperson trägt das Modell in beide Richtungen schlecht. Das stützt die Folgerung „mehr Personen im Training“.

## 4. Grafiken für den Pitch

Skript: [pitch_grafiken.py](ml-auswertung/pitch_grafiken.py). SVG für die Folien, im Ordner `ml-auswertung/grafiken/`.

- **Zeitverlauf einer Seitenlage** ([SVG](ml-auswertung/grafiken/zeitverlauf-seitenlage.svg)). von Person A zurückgehaltene Seitenlage aus Runde 2, mit dem Modell ohne diesen Lauf. Drei Felder untereinander: LiDAR-Ausdehnung, Lage des Handgelenks, KI-Score, dazu die Marker B, E und A. Die Live-Regel und der LiDAR-Hinweis lösen nicht aus, der KI-Alarm kommt 4,1 s nach E. Die Grafik zeigt auch ehrlich, dass die Ausdehnung in der Liegephase unter 0,6 m fällt und der Score dort vor allem von der umgedrehten Handgelenk-Lage getragen wird.
- **Vergleich der Verfahren** ([SVG](ml-auswertung/grafiken/vergleich-verfahren.svg)): erkannte Liegephasen (von 6) und Fehlalarme (von 9) für sechs Verfahren. „Modell, beide Sensoren“ ist blau hervorgehoben, die übrigen sind grau.

## 5. Grenzen

- Das Live-Modell ist im Schattenmodus. Es wurde noch nicht auf Hardware getestet und ist nur auf zwei Personen in einem Raum trainiert.
- Die Lage des Handgelenks hängt von der Person ab ([12-ML-Serienvergleich](12-ML-Serienvergleich.md), Nachanalyse). Eine dritte Person kann deutlich schlechter abschneiden.
- Es gibt keine echten Stürze. Die Positivklasse ist kontrolliertes Liegen am Boden.
- Antworten auf schwierige Fragen: [14-Jury-Fragen](14-Jury-Fragen.md).
