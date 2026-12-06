---
title: SilentGuard Agenten-Übergabe
zuletzt_aktualisiert: 2026-12-06 10:15
tags: [hackathon, uebergabe, lidar, wearable, sensorfusion]
---

# SilentGuard · Agenten-Übergabe

**Stand 06.12.2026, ca. 10:15 MEZ.** Die KI läuft live auf dem Pi:
- Schwelle 0,6, Langlieger-Alarm nach 15 s am Boden.
- Getestet: Liegen alarmiert nach 15 s, Hinlegen und Aufstehen löst nichts aus.
- Bekannte Fehlalarme: Handy in der Armband-Hand und Stuhl in der Zone.
- Die KI-Basis ist auf `main` (PR #24/#25).
- Der Langlieger-Alarm ist über [PR #27](https://github.com/ademragam/roomcue/pull/27) auf `main` (von Adem gemergt). Der längere GPIO-Ton ist über [PR #31](https://github.com/ademragam/roomcue/pull/31) auf `main`. Mit aktiviertem Langlieger-Alarm piept nur dieser. Technik und Auswertung: [16-Technik-Erklaerung-Auswertung](16-Technik-Erklaerung-Auswertung.md).

Alles Weitere steht in [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md) (Kasten oben und §7).

**Nachtrag 06.12.2026, ca. 03:00 MEZ.** Ohne Hardware vorbereitet: Live-ML im Schattenmodus (lokaler Branch `feat/pi-ml-score`, Worktree `~/thermalguard-ml-score`, nicht committet), Replay-Demo als Backup, Stresstest und Pitch-Grafiken. **Ablauf für Sonntag am Pi, Schritt für Schritt: [15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md)** (Entscheidung um 10:30). Jury-Antworten: [14-Jury-Fragen](14-Jury-Fragen.md).

**Stand 05.12.2026, 23:58 MEZ.** Der markierte Probelauf am Pi ist bestanden: 50,6 Hz, 31/31 saubere Fenster, 0,08 s größte Lücke und alle drei Marker. Nach einem Wearable-Ausfall wurde der LIS2DH per USB-Diagnose zunächst nicht und anschließend wieder bei 0x18 erkannt. Der anschließende Lauf an Powerbank und WLAN war erfolgreich. Runde 1 ist mit allen acht akzeptierten Läufen vollständig. Als Nächstes folgt Runde 2 mit fünf Kernaktionen. [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md)

**Zwischenstand 05.12.2026, 22:07 MEZ.** Der Pi-Checkout wurde auf GitHub-`main` aktualisiert und der Dashboard-Runner meldete `Dashboard at http://127.0.0.1:8080`. Später wurde die Live-Fusion für die ML-Aufnahmen gestoppt. Ob sie danach wieder gestartet wurde, ist offen. **Acht ML-Läufe** sind auf dem Pi und ThinkPad verfügbar. Beim erweiterten Training sank die z-Score-Spitze des Sitztests von **77,12 auf 2,26**. Für Rohdateipfade, Qualitätsprüfung, Ergebnisse und Replay siehe [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md).

**Früherer Hardwaretest gegen 19:04 MEZ.** Die Live-Demo hat im kontrollierten Liegeversuch einen Terminalalarm ausgegeben. Der Abstand vom Wearable-Trigger zum Alarm betrug 5,29 s. Der Sitztest mit ausgestreckten Beinen blieb laut Berkan ohne neuen Alarm. Nach einer Hotspot-Unterbrechung empfing der Pi wieder Wearable-Daten.

## Projekt und Zuständigkeiten

- KA:IGNITE, Edge AI. SilentGuard ist ein lokaler Sturzerkennungsprototyp. GitHub-Repo [ademragam/roomcue](https://github.com/ademragam/roomcue). Lies dort zuerst die aktuelle `AGENTS.md`.
- **Berkan** betreut LiDAR und Umgebungssensorik. **Adem** betreut Nano, LIS2DH, WLAN und Wearable. Beide arbeiten an Pi-Fusion und Demoausgabe.
- **Geprüfter Aufbau:** RPLIDAR C1 per USB am Pi 5. LIS2DH per I²C am Nano ESP32. Der Nano läuft an der Powerbank und sendet per WLAN/UDP an den Pi. Der ausgefallene BNO055 wurde ersetzt. Wärmebild bleibt optional.

## Relevante Stellen

| Thema | Einstieg |
|---|---|
| Firmware, WLAN und Konfiguration | [PR #7](https://github.com/ademragam/roomcue/pull/7), `wearable/`, [Wearable-Anleitung](https://github.com/ademragam/roomcue/blob/main/wearable/README.md) |
| LiDAR, Raumkarte und Testfläche | [06-LiDAR-Stand](06-LiDAR-Stand.md), [PR #8](https://github.com/ademragam/roomcue/pull/8), `environmental/lidar/lidar_test.py` |
| Fusionskern und Offline-Tests | [PR #10](https://github.com/ademragam/roomcue/pull/10), `pi/fusion.py`; `python3 -B -m unittest discover -s pi -p 'test_*.py'` |
| WLAN-Testnotiz | [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md), [gemergter PR #11](https://github.com/ademragam/roomcue/pull/11), Merge `9c07d71` |
| Rohaufnahmen | Pi `~/thermalguard`: `lidar-wlan-<Lauf-ID>.jsonl` und `wearable-wlan-<Lauf-ID>.csv`. Der positive Replay-Lauf `20261205-175910` und der frühe Liegelauf `20261205-170740` liegen auch auf dem ThinkPad in `~/lidar-probe/`. |

## Code und Veröffentlichung

- GitHub-`main` wurde bei `9c07d71` geprüft. WLAN-Firmware, LiDAR-Schwelle, Fusionskern und die erste WLAN-Testnotiz sind gemergt.
- Der Live-Runner und seine Doku liegen lokal auf `feat/pi-live-fusion`, Commit `1b14b20`, Worktree `/tmp/thermalguard-pi-live-fusion`. Der reguläre ThinkPad-Checkout steht auf `589c9d6`. Seine älteren Änderungen wurden lokal zusätzlich als `d2d68ce` auf `chore/local-lidar-snapshot` gesichert.
- Zum Stand 19:09 MEZ war der separate Demo-Runner auf dem Pi in `~/thermalguard-live/` installiert. Der geprüfte Stand ist über Berkans GitHub-Konto als [PR #13](https://github.com/ademragam/roomcue/pull/13) veröffentlicht. Der GitHub-Branch `feat/pi-live-fusion` steht bei `2ba07c3` und basiert auf `main` bei `9c07d71`. Der PR war zur damaligen Dokumentation für Adems Review offen.
- Die letzte geprüfte UDP-Zieladresse war `192.0.2.2:5005` im iPhone-Hotspot. Bei Netzwechsel die Pi-IP mit `hostname -I` prüfen.

## Demo starten

1. Wearable an der Powerbank und Pi im gleichen iPhone-Hotspot. Einen separaten UDP-Empfänger oder LiDAR-Plot vorher beenden. Im bestehenden Aufbau die gespeicherte Raumkarte und Testfläche verwenden.
2. Auf dem Pi starten:

```bash
cd ~/thermalguard && (
  python=python3
  if [ -x .venv/bin/python ]; then python=.venv/bin/python; fi
  if [ -x environmental/.venv/bin/python ]; then python=environmental/.venv/bin/python; fi
  area=environmental/lidar/area.json
  if [ ! -f "$area" ]; then area=lidar/area.json; fi
  "$python" -B pi/live_fusion.py --area-file "$area" --dashboard-port 8080
)
```

3. Ruhig in die Testfläche gehen, kontrolliert hinlegen und nach ein paar Sekunden den Arm kurz zur Seite strecken. Erwartet ist ein JSON-Ereignis mit `"status": "Sturzverdacht"`. Danach die Fläche verlassen, damit der LiDAR-Hinweis zurücksetzt. Sitzprobe mit ausgestreckten Beinen durchführen und Terminal auf einen weiteren Alarm prüfen.
4. Zum Beenden `Ctrl+C`. Für die Generalprobe beide Abläufe mit dem aufgebauten Demo-Setup wiederholen.

Replay, Live-Zeitstempel und Hotspot-Befund stehen in [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md). Die Live-Regel verwendet 3 g, ein 8-s-Fenster und höchstens eine Sekunde alte Streams. Das Dashboard ist auf `main` verfügbar. Der dokumentierte ältere Live-Test verwendete die Terminalausgabe.

### Dashboard öffnen und ML fortsetzen

- Dashboard im Pi-Browser unter `http://127.0.0.1:8080`. Per zweitem SSH-Terminal auf dem Pi kann `DISPLAY=:0 xdg-open 'http://127.0.0.1:8080'` das Fenster auf dem Pi-Display öffnen. Der Runner muss im ersten Terminal weiterlaufen.
- Aufnahmen mit `bash ~/lidar-probe/record-trial.sh train-sit`. Zuerst eine laufende Demo koordinieren und UDP 5005 für den Recorder freigeben. `ss -lunp 'sport = :5005'` zeigt den Beleger.
- Für den nächsten ML-Schritt Runde 2 mit Rückenlage nach [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md) starten. Die bestandene Probe und die Diagnose stehen in [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md). Die frühere Offline-Auswertung steht in [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md).

### Offline-Anforderung

Die Demo soll ohne externen Internetzugang laufen. Der Nano sendet lokal per WLAN und der LiDAR läuft per USB. Fusion und Dashboard verbleiben auf dem Pi. Der geplante Vergleich mit logistischer Regression wird offline auf dem ThinkPad gerechnet. Der End-to-End-Test bei unterbrochenem Internet-Uplink und weiterhin funktionierendem WLAN ist offen. Siehe [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md).

### Aktuell gewählter Aufnahmeumfang

Nach acht akzeptierten Läufen aus Runde 1 folgt das Mindestprogramm: je fünf Kernläufe in Runde 2 und Runde 3 mit Berkan sowie fünf separat zurückgehaltene Testläufe mit Adem. Runde 2 ist abgeschlossen. Nächster Lauf ist Rückenlage in Runde 3. Siehe [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md).

**Stand 2026-12-06 00:31 MEZ:** Berkans drei Runden sind vollständig (18 akzeptierte Läufe einschließlich der drei Zusatzaufnahmen). Offen sind Adems fünf separate Kernläufe für Runde P, beginnend mit Rückenlage. Siehe [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md).

**Lokaler Modellvergleich nach der Aufnahmeserie:** Alle 23 akzeptierten Läufe samt Markerdateien und Prüfprotokoll wurden auf dem ThinkPad eingelesen. Methoden, Ergebnisse je Person, Reproduktion und offene Demo-Abnahme stehen in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).
