---
title: SilentGuard · Ablauf Sonntag 06.12. am Pi
erstellt: 2026-12-06 03:00 (Europe/Berlin)
tags: [hackathon, silentguard, ablauf, demo, pitch]
---

# SilentGuard · Ablauf Sonntag 06.12. am Pi

> [!important] Stand 06.12. ca. 10:10: Demo-Konfiguration mit Langlieger-Alarm
> **Startbefehl (Pi):**
> ```bash
> cd ~/thermalguard-ml && python3 -B pi/live_fusion.py --area-file environmental/lidar/area.json --dashboard-port 8080 --ml-model pi/models/silentguard-logreg-20261206.json --ml-threshold 0.6 --ml-alarm-after 15
> ```
> Für den Lautsprecher `--gpio-alarm` anhängen. **Seit 11:10 auf dem Pi:** 8 laute Pieptöne mit 2 kHz, etwa 5 s, **nur beim 15-s-KI-Alarm**. Der Regel-Alarm erscheint dann nur im Dashboard. Auf GitHub als [PR #31](https://github.com/ademragam/roomcue/pull/31) offen.
>
> **Logik:**
> - Die KI meldet **„On floor“**, sobald 3 Fenster hintereinander ≥ 0,6 sind.
> - Liegt die Person danach **15 s** weiter, gibt es einen **echten Alarm**: Dashboard, Terminal-Zeile „Person liegt am Boden“ und mit `--gpio-alarm` den Ton.
> - Wer vorher aufsteht, löst nichts aus. Als aufgestanden gilt die Person nach 2 Fenstern unter der Schwelle. Einzelne Ausreißer und WLAN-Aussetzer setzen die Uhr nicht zurück.
> - Die Aufprall-Regel (3 g + LiDAR) bleibt unverändert als zweiter Alarmweg.
>
> **Live getestet (09:58–10:09):**
>
> | Test | Ergebnis |
> |---|---|
> | Stehen, Arme hängen | 0 % (bei 0,5 und breitbeinig vorher knapp: 45–62 %) |
> | Hinlegen, nach 10 s aufstehen | „On floor“, kein Alarm |
> | Rückenlage 25 s | Alarm nach 15 s (94 %) |
> | Seitenlage 20 s | Alarm nach 15 s (100 %, LiDAR 1,47 m) |
> | **Stehen mit Handy in der Armband-Hand** | **Fehlalarm**: Das Handgelenk ist gedreht wie in der Seitenlage |
> | **Stuhl, Hände auf den Oberschenkeln** | **Fehlalarm**: Handgelenk und LiDAR wie in der Rückenlage, 78 % zu Beginn |
>
> **Regeln für die Demo:**
> 1. Das Armband kommt an die Hand, die nichts hält, also nicht an die Hand mit Mikro, Clicker oder Handy.
> 2. In der Fläche nicht herumstehen: reingehen, hinlegen, aufstehen, rausgehen. Geredet wird außerhalb.
> 3. Der Stuhl kommt aus der Fläche, Sitzmöbel liegen außerhalb der Bodenzone.
> 4. Berkan macht die Demo und trägt das Armband genau wie bei den Aufnahmen (gleiche Hand, gleiche Ausrichtung).
> 5. **Quer zum LiDAR hinlegen**, mit der Körperseite zum Sensor. Liegt man längs, sieht das LiDAR nur Füße oder Schultern, siehe [16-Technik-Erklaerung-Auswertung](16-Technik-Erklaerung-Auswertung.md) §2.
> 6. Die Powerbank voll laden und eine Ersatz-Powerbank bereitlegen. Das iPhone bleibt entsperrt, mit der Hotspot-Seite offen.
>
> **Generalprobe 10:21–10:23 bestanden:** Beim Gehen und Aufheben blieb der Wert bei 0 %. Hinlegen mit Aufstehen nach 8 s löste keinen Alarm aus. Beim Liegenbleiben kam der Alarm um 10:22:37, genau 15 s nach „On floor“. Die Regel wurde beim Aufstehen kurz scharf gestellt und lief nach 8 s ohne Alarm ab.
>
> **Powerbank:** Um 10:27 war die Powerbank vom Armband leer. Vorher kamen schon wiederholt kurze Aussetzer (10:17, 10:26), und dadurch kam „On floor“ zu spät. **Vor dem Pitch die Powerbank voll laden und eine zweite als Ersatz bereitlegen.**
>
> **Display vom ThinkPad aus (Pi nutzt Wayland/labwc):** erst den Runner starten, dann:
> ```bash
> ssh pi-user@192.0.2.2 'export WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/$(id -u); nohup chromium --ozone-platform=wayland --kiosk --noerrdialogs --disable-infobars http://127.0.0.1:8080 >/tmp/chromium.log 2>&1 &'
> ```
> Schließen: `ssh pi-user@192.0.2.2 'pkill chromium'`. Ein leeres Display heißt meistens, dass der Runner nicht läuft.
>
> **Ablauf der Demo:** hinlegen, „On floor“ erscheint nach 2–3 s, der Zähler läuft, nach 15 s kommt der Alarm. Optional vorher einmal hinlegen und nach 8 s aufstehen: Dann gibt es keinen Alarm. Das zeigt, dass niemand alarmiert wird, der selbst wieder aufsteht.
>
> **Warum 0,6 und 15 s:**
> - 0,6 liegt im Raster des Stresstests: Alle 6 Liegeläufe wurden in jeder Einstellung erkannt, bei 0,6 gab es 0–2 von 9 Fehlalarme.
> - 15 s: Mit dem Live-Code auf den zurückgehaltenen Aufnahmen gab es 0 von 15 Fehlalarmen. Die längste harmlose Episode dauerte 10 s, mit 15 s bleiben also 5 s Abstand. Skript: [langlieger-20261206.py](ml-auswertung/langlieger-20261206.py).
> - Berichtet bleiben die vorab festgelegten Zahlen (0,5 / 3 Fenster).
>
> **Code:** Die KI-Basis ist auf GitHub-`main` (PR #24/#25, von Adem gemergt). Der Langlieger-Alarm und `--ml-threshold` sind nach Review über [PR #27](https://github.com/ademragam/roomcue/pull/27) auf `main`. Details in §7. Der zusammengeführte Pi-Code besteht 26/26 lokale Tests. Live- und Offline-Score waren im ursprünglichen Replay in allen 661 Fenstern gleich; das private Replay wurde beim Review nicht erneut ausgeführt.

**Hier morgen starten und von oben nach unten abarbeiten.** Alle Befehle sind kopierfertig. Hintergrund zu Live-KI, Stresstest und Grafiken: [13-Live-ML-Stresstest-Pitch](13-Live-ML-Stresstest-Pitch.md). Antworten für die Jury: [14-Jury-Fragen](14-Jury-Fragen.md).

## Ziel des Tages

Track 2 (Edge AI) wird bewertet nach **Relevanz des Problems, Lösungsqualität, Live-Demo und Hardware-Fit**. Laut Folien gilt außerdem: **„KI lokal, Live-Demo ohne Internet“**.

1. **Die Regel-Demo muss sicher laufen.** Das ist das Fundament.
2. **Die KI soll live auf dem Pi laufen.** Das schließt die größte Lücke für den Track. Heute löst eine Regel den Alarm aus, und die KI lief bisher nur offline auf dem ThinkPad. Fragt die Jury „Wo ist hier die Edge AI?“, braucht ihr die KI-Zeile auf dem Pi.
3. **Pitch:** gemessene Ergebnisse plus ehrliche Grenzen.

**Grundregel:** Die KI läuft nur im Schattenmodus. Sie zeigt ihren Score an, löst aber nie den Alarm aus und kann die Demo nicht verschlechtern. **Um 10:30 wird entschieden** (Schritt 3h), danach keine Fehlersuche mehr.

## Zeitplan

| Zeit | Schritt | Dauer |
|---|---|---|
| vor dem Losgehen | 0. Packen | 5 min |
| Ankunft | 1. Aufbau wie bei den Aufnahmen | 15 min |
| danach | 2. Alte Demo prüfen (Pflicht) | 10 min |
| bis spätestens 10:30 | 3. KI auf den Pi und testen | 20–30 min |
| optional | 4. Test ohne Internet | 5 min |
| ab 10:30 | 6. Pitch vorbereiten, Demo zweimal proben | Rest |
| ca. Mittag | Stand einfrieren, nur noch Demo und Pitch | — |

Pitch-Zeit: ________ (vor Ort eintragen)

## 0. Vor dem Losgehen: Packliste

- [ ] **ThinkPad mit Ladekabel.** Der KI-Code liegt in `~/thermalguard-ml-score`, inzwischen auch auf dem Pi und auf GitHub (siehe §7).
- [ ] Optional als Sicherung: den Ordner `~/thermalguard-ml-score` auf einen USB-Stick kopieren.
- [ ] Pi 5 mit Netzteil und Waveshare-Display
- [ ] RPLIDAR C1 mit USB-Kabel und Halter
- [ ] Armband (Nano ESP32 + LIS2DH) und **voll geladene** Sandberg-Powerbank
- [ ] iPhone für den Hotspot, geladen
- [ ] Am Armband ist die Trage-Richtung markiert (Pfeil Richtung Finger). Falls nicht, mit Tape nachholen.

## 1. Aufbau (ca. 15 min)

Baut alles **genau so auf wie bei den Aufnahmen in der Nacht**. Das Modell hat nur diesen Aufbau gesehen.

1. **LiDAR:** gleiche Position und gleiche Höhe (ca. 30–40 cm). Hat sich etwas verschoben, oder stehen in der Testfläche andere Möbel, dann müssen Raumkarte und Rechteck neu aufgenommen werden. Das Vorgehen steht in [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md) §1, die Hinweise in [06-LiDAR-Stand](06-LiDAR-Stand.md). Danach Schritt 3b wiederholen.
   - Achtung: Mit neuer Position können die KI-Werte anders ausfallen als in der Nacht.
2. **Armband:** dasselbe Handgelenk, dieselbe Richtung wie bei den Aufnahmen. **Für die KI ist das wichtig**, weil ihr Score stark an der Lage des Handgelenks hängt.
3. **Netz:** Pi, iPhone und Armband im iPhone-Hotspot. Pi und iPhone höchstens 2 m von der Testfläche entfernt, iPhone entsperrt, Hotspot-Seite offen.
4. **Pi-Adresse prüfen** (auf dem Pi): `hostname -I`. Erwartet wird `192.0.2.2`. Kommt eine andere Adresse, in allen Befehlen unten ersetzen. Das Armband sendet fest an `192.0.2.2:5005`, siehe [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md).
5. **SSH vom ThinkPad testen:** `ssh pi-user@192.0.2.2`. Das Passwort ist das vom Pi.
6. Kabel aus dem Bereich räumen, in dem ihr euch hinlegt.

## 2. Alte Demo prüfen (Pflicht, ca. 10 min)

Das ist der bewährte Stand. Wenn hier etwas nicht geht, hat er Vorrang vor allem anderen.

Vorher prüfen, ob noch ein anderes Programm UDP 5005 oder den LiDAR belegt: `ss -lunp 'sport = :5005'`. Läuft dort etwas, im zugehörigen Terminal mit `Ctrl+C` beenden.

Auf dem Pi starten (Befehl aus [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md)):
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

Dashboard auf dem Pi-Display öffnen, in einem **zweiten** SSH-Terminal:
```bash
DISPLAY=:0 xdg-open 'http://127.0.0.1:8080'
```

- [ ] Wearable und LiDAR werden im Dashboard als live angezeigt.
- [ ] Ruhig in die Fläche gehen, hinlegen, nach ein paar Sekunden den Arm kurz zur Seite schlagen. Erwartet: **„Sturzverdacht“** im Dashboard und eine JSON-Zeile im Terminal.
- [ ] Die Fläche verlassen. Auf den Boden setzen, Beine ausgestreckt: **kein** neuer Alarm.
- [ ] Mit `Ctrl+C` beenden.

## 3. KI auf den Pi (ca. 20–30 min, spätestens 10:30 entscheiden)

Die KI-Variante kommt in einen **eigenen Ordner** `~/thermalguard-ml`. `~/thermalguard` bleibt unverändert, ihr könnt also jederzeit zurück.

**a) Code kopieren** (auf dem **ThinkPad**, fragt einmal nach dem Pi-Passwort):
```bash
tar --exclude=.git --exclude=__pycache__ -czf - -C ~/thermalguard-ml-score . | ssh pi-user@192.0.2.2 'mkdir -p ~/thermalguard-ml && tar -xzf - -C ~/thermalguard-ml'
```
Das sind etwa 430 KB und 68 Dateien. In der Nacht getestet: Aus der entpackten Kopie laufen Benchmark und Start.

**b) Raumkarte und Testfläche übernehmen** (auf dem **Pi**). Diese Dateien liegen nicht im Repository:
```bash
cd ~/thermalguard && for f in room_map.npz area.json; do cp environmental/lidar/$f ~/thermalguard-ml/environmental/lidar/ 2>/dev/null || cp lidar/$f ~/thermalguard-ml/environmental/lidar/; done; ls ~/thermalguard-ml/environmental/lidar/
```
- [ ] In der Ausgabe stehen `room_map.npz` **und** `area.json`. Fehlt eine Datei: `find ~/thermalguard -name room_map.npz -o -name area.json` und die Datei von Hand nach `~/thermalguard-ml/environmental/lidar/` kopieren.

**c) Rechenzeit auf dem Pi messen** (Pi, etwa 10 s):
```bash
cd ~/thermalguard-ml && python3 -B pi/bench_ml_score.py pi/models/silentguard-logreg-20261206.json
```
- [x] **Pi, 06.12. ca. 09:37:** 0,32 ms Median, 0,62 ms Maximum pro Fenster, gemessen während die alte Demo lief (ThinkPad: 0,20 ms Median, 0,47 ms Maximum).
- [x] In [14-Jury-Fragen](14-Jury-Fragen.md) eingetragen. **Das ist euer Beleg für „KI läuft auf dem Gerät“.**

**d) Port freimachen:** Die alte Demo muss beendet sein, siehe Schritt 2. Mit `ss -lunp 'sport = :5005'` prüfen: Die Ausgabe darf keinen Prozess mehr zeigen.

**e) Demo mit KI starten** (Pi):
```bash
cd ~/thermalguard-ml && (
  python=python3
  for v in ~/thermalguard/.venv/bin/python ~/thermalguard/environmental/.venv/bin/python; do [ -x "$v" ] && python=$v; done
  "$python" -B pi/live_fusion.py --area-file environmental/lidar/area.json --dashboard-port 8080 \
    --ml-model pi/models/silentguard-logreg-20261206.json
)
```
Für den Lautsprecher an GPIO 18 `--gpio-alarm` anhängen, für die Sprachausgabe `--alarm-audio-dir …`. Beides zusammen geht nicht. **Stand 09:35:** Der Branch liegt auf dem aktuellen `main` (RoomCue, GPIO-Alarm). Nach dem Rebase stimmen Live- und Offline-Score in allen 661 Fenstern überein, und alle 18 Tests laufen durch.

**f) Dashboard öffnen** (zweites SSH-Terminal): `DISPLAY=:0 xdg-open 'http://127.0.0.1:8080'`. Das Fenster einmal neu laden, damit die neue Seite angezeigt wird.

**g) Testen und Ergebnis eintragen**

So sieht die KI-Zeile aus: Unter „On-device AI (shadow mode, does not raise the alarm)“ stehen ein Balken, ein Wert und ein Text.

| Test | Erwartet | Ergebnis |
|---|---|---|
| Start, wenige Sekunden warten | Wert springt von „–“ auf eine Prozentzahl. Text: „Lying-pattern score, 0/3 windows above 50 %“ | |
| In der Fläche ruhig stehen, 15 s | niedriger Wert, deutlich unter 50 %, kein „Fall pattern“ | 0 % |
| Rückenlage, langsam hinlegen, 15 s liegen (09:32, Pi-Zeit) | nach etwa 2–8 s Wert „**Fall pattern**“, Text „Score above 50 % in 3 windows in a row“, im Terminal eine Zeile `ml_status … ML-Verdacht (Schattenmodus)`. Die Regel löst **ohne** Armausschlag **nicht** aus. | „Fall pattern“ nach 4 s, Regel still |
| Seitenlage, Knie angezogen, 15 s | wie Rückenlage | „Fall pattern“ nach 3 s (94–98 %), Regel still |
| Liegen plus Armausschlag | Regel: „**Sturzverdacht**“ wie bisher. **Armausschlag direkt beim Ankommen am Boden, dann ruhig liegen.** Die Regel braucht nach dem Ausschlag ein neues „liegt ruhig“ vom LiDAR innerhalb von 8 s. Wer erst 5 s liegt und dann ausschlägt, bekommt keinen Alarm. | 2 von 3 ausgelöst, jeweils 7 s nach dem Ausschlag. Der Fehlversuch hatte den Ausschlag vermutlich vor dem Hinlegen. |
| Aufstehen, Fläche verlassen | Wert fällt wieder ab | |
| Stuhl, Hände auf den Oberschenkeln, 15 s | **Fehlalarm möglich** (bekannte Schwäche, bei Berkan 2 von 9). Nur notieren, nichts ändern. | |
| Boden-Sitzen, Beine ausgestreckt | eher kein „Fall pattern“ | |

**h) Entscheidung um 10:30**

- **Grün, KI live zeigen:** Programm läuft stabil, Rücken- und Seitenlage zeigen beide „Fall pattern“, Stehen nicht, und die Regel-Demo funktioniert weiter. Dann läuft die Demo aus `~/thermalguard-ml`.
- **Sonst:** Die Live-Demo läuft wie bisher aus `~/thermalguard` (Schritt 2). Die KI zeigt ihr per Replay (Schritt 5) oder mit der Zeitverlauf-Grafik. Den Benchmark aus 3c könnt ihr trotzdem nennen.
- **Nicht tun:** Schwellen verstellen, nachtrainieren, Code ändern. Liefert die KI im neuen Aufbau schlechtere Werte, ist das ein ehrlicher Befund und kein Bug.

## 4. Optional: Test ohne Internet (5 min)

Damit lässt sich der Satz „läuft ohne Internet“ belegen. Bisher ist er nicht getestet. Die Demo mit KI läuft dabei weiter.

Auf dem Pi:
```bash
ip route | grep default            # Zeile notieren, z. B. "default via 192.0.2.1 dev wlan0 ..."
sudo ip route del default          # Internet-Route entfernen, das lokale Hotspot-Netz bleibt
ping -c 2 -W 2 1.1.1.1             # muss jetzt fehlschlagen
```
- [ ] Dashboard und Armband laufen weiter, ein Hinlegen-Test mit Armausschlag löst weiterhin aus.
- [ ] Danach wiederherstellen: `sudo ip route add default via 192.0.2.1` (Adresse aus der notierten Zeile), oder das WLAN am Pi einmal neu verbinden.
- [ ] In [14-Jury-Fragen](14-Jury-Fragen.md) den Platzhalter bei „Läuft das ohne Internet?“ durch den echten Satz ersetzen.

## 5. Replay als Notfall-Backup

Falls die Hardware zur Pitch-Zeit streikt. Ein aufgenommener Lauf läuft durch dieselbe Fusion und dasselbe Dashboard. Oben rechts steht „Replay of recorded run …“, damit niemand es für live hält. Das funktioniert auf dem Pi oder dem ThinkPad, solange die Aufnahme dort in `~/lidar-probe/` liegt:
```bash
cd ~/thermalguard-ml && python3 -B pi/replay_dashboard.py ~/lidar-probe/m-liegen_seite-teilnehmer-lauf \
  --dashboard-port 8080 --ml-model pi/models/silentguard-logreg-20261206.json --loop
```
Auf dem ThinkPad heißt der Ordner `~/thermalguard-ml-score` statt `~/thermalguard-ml`. Dashboard: `http://127.0.0.1:8080`. In diesem Lauf schweigt die Regel, die KI zeigt „Fall pattern“. **Beim Zeigen sagen, dass es eine Aufnahme ist.**

## 6. Pitch vorbereiten (ab 10:30)

**Vorher entscheiden:**
- [ ] **Name:** „Thermalguard“ (Repo, Dashboard) oder „SilentGuard“ (Idee, Notizen). Überall denselben verwenden.
- [ ] **Rollen:** Wer spricht: ______ · Wer macht die Demo: ______ (empfohlen Berkan, weil ihn das Modell am besten kennt) · Wer beantwortet Technikfragen: ______ (liest vorher [14-Jury-Fragen](14-Jury-Fragen.md))

**Aufbau des Pitch:**
1. **Problem:** Wer allein lebt und stürzt, liegt oft lange, bis jemand kommt. Kameras will niemand in der Wohnung.
2. **Lösung:** LiDAR knapp über dem Boden und ein Armband. Alles läuft lokal auf dem Pi, ohne Kamera und ohne Cloud.
3. **Live-Demo**, Ablauf unten.
4. **Was wir gemessen haben:** Grafik [Vergleich der Verfahren](ml-auswertung/grafiken/vergleich-verfahren.svg) (SVG im selben Ordner). Die Regel erkennt 0 von 6 Liegeläufen. Die KI mit beiden Sensoren erkennt 6 von 6, bei 2 Fehlalarmen in 9 Alltagsläufen. Mit nur einem Sensor sind es 6 von 9 Fehlalarmen.
   - Optional dazu: [Zeitverlauf Seitenlage](ml-auswertung/grafiken/zeitverlauf-seitenlage.svg).
5. **Ehrliche Grenzen und nächste Schritte:** zwei Personen, ein Raum, kein echter Sturz, Fehlalarme beim Sitzen auf dem Stuhl. Als Nächstes mehr Personen, ein Sensor am Rumpf und eine Rückfrage vor dem Alarm.

**Kernsatz:** „Die Regel braucht einen Aufprall. Unsere KI erkennt das Liegen auch ohne, direkt auf dem Pi, in unter einer Millisekunde, ohne Internet. Und wir haben es mit zurückgehaltenen Testläufen gemessen.“

**Ablauf der Live-Demo** (bei Grün in 3h):
1. Dashboard sichtbar, die KI-Zeile zeigt einen niedrigen Wert.
2. Berkan geht in die Fläche und legt sich langsam hin, **ohne Armausschlag**. Die KI-Zeile steigt, nach 3–4 s steht dort „Fall pattern“. Die Regel schweigt. (Am Pi bestätigt, 09:32 und 09:33.)
3. Dazu sagen: „Ohne Aufprall schweigt die Regel. Die KI auf dem Pi hat das Liegen trotzdem erkannt.“
4. Armausschlag: Die Regel löst „Sturzverdacht“ aus. **Wichtig:** Der Ausschlag muss direkt beim Ankommen am Boden kommen, danach ruhig liegen. Liegt man schon über 5 s still, löst die Regel nicht mehr aus. Der Ablauf für die Demo wird gerade am Pi getestet, siehe §9.
5. Nicht auf den Stuhl setzen, das ist die bekannte Schwäche. Sie steht aber auf der Folie zu den Grenzen.

**Proben:**
- [ ] Die Demo vor Ort mindestens **zweimal** komplett durchspielen.
- [ ] Den Pitch einmal mit Stoppuhr sprechen.

**Was ihr sagen dürft und was nicht:**
- Ja: „erkennt, wenn jemand am Boden liegt und nach 15 s nicht aufgestanden ist“, „erkennt Liegen am Boden in unseren Testläufen“, „läuft lokal auf dem Pi“, „6 von 6 in zurückgehaltenen Läufen“.
- Nein: „erkennt Stürze zuverlässig“, „xx % Genauigkeit“, „funktioniert bei jedem“. Der Score ist **keine** Sturzwahrscheinlichkeit, sondern zeigt, wie sehr die Lage den Liegebeispielen aus dem Training ähnelt.

## 7. GitHub (Stand 06.12. 11:50)

**Schon auf `main` (gemergt von Adem, 09:49–09:53 Uhr):**
- [PR #24](https://github.com/ademragam/roomcue/pull/24) `feat(lidar): expose geometry for local ML scoring` (LiDAR-Felder)
- [PR #25](https://github.com/ademragam/roomcue/pull/25) `feat(pi): add on-device shadow ML scoring and replay` (KI im Schattenmodus, Replay, Modell)
- [PR #23](https://github.com/ademragam/roomcue/pull/23) Hackathon-Übergabe: Vault-Kopie in `docs/hackathon-vault/`, Stand von etwa 09:45
- [PR #26](https://github.com/ademragam/roomcue/pull/26) README mit Live-Demo-Ergebnissen
- PR #25 enthält außerdem Adems Fix `6ebd4df fix(pi): validate ML timestamps and bound startup buffers`.

**Langlieger-Alarm als PR (06.12. ca. 10:25, nach OK von Berkan):**
- [PR #27](https://github.com/ademragam/roomcue/pull/27) `feat(pi): raise a long-lie alarm from the on-device ML score`, Branch `feat/pi-ml-long-lie-alarm`, Commit `6626efe`.
- Er ist nach Adems Freigabe **gemergt**. Review-Fix `c88a4c5` prüft endliche Alarmdauern und aktualisiert die ML-Dokumentation und README-Links.
- Inhalt: Langlieger-Alarm (`--ml-alarm-after`), Schwellen-Schalter (`--ml-threshold`), „On floor“ im Dashboard, Tests und Dokumentation mit den bekannten Fehlalarmen. Shared Pi und zugehörige README, 26/26 lokale Tests auf `main`.
- [PR #28](https://github.com/ademragam/roomcue/pull/28) bringt die Vault-Kopie in `docs/hackathon-vault/` auf diesen Stand. Er ist anonymisiert wie die erste Kopie.

**Pi (Stand 11:10):** In `~/thermalguard-ml` liegt jetzt der Stand von PR #27 plus dem neuen Ton (`02d6fe5`), einschließlich Adems Fix `6ebd4df`. Die Tests auf dem Pi laufen durch.

**Ton-Änderung:** [PR #31](https://github.com/ademragam/roomcue/pull/31) `feat(pi): sound a longer, louder alarm only for a long lie` (Branch `feat/pi-louder-long-lie-alarm`), offen, Merge durch Adem. Notizen 14–16 kommen als eigener Docs-PR in die Repo-Kopie.

## 8. Störungen

| Was ihr seht | Ursache | Was tun |
|---|---|---|
| KI-Zeile dauerhaft „No valid 2-second window right now“ | Keine Daten vom Armband | Wearable-Zeile im Dashboard prüfen, Powerbank, Hotspot, Pi-IP (Schritt 1.4) |
| „LiDAR geometry fields missing, score disabled“ | Es läuft die alte `lidar_test.py` | Start aus `~/thermalguard-ml`? Schritt 3a wiederholen |
| Start bricht ab, Port belegt („Address already in use“) | Alte Demo oder Recorder läuft noch | `ss -lunp 'sport = :5005'`, dort `Ctrl+C` |
| LiDAR liefert nichts | `/dev/ttyUSB0` ist von einem anderen LiDAR-Programm belegt, oder das Kabel ist ab | anderes Programm beenden, USB neu stecken |
| Fehler, dass `room_map.npz` oder `area.json` fehlt | Schritt 3b fehlt | 3b wiederholen |
| Dashboard zeigt noch die alte Seite ohne KI-Zeile | Browser-Cache | Seite neu laden |
| KI zeigt beim Stehen „Fall pattern“ oder reagiert beim Liegen nicht | Aufbau oder Armband anders als bei den Aufnahmen | Armband-Richtung prüfen. Sonst nichts verstellen, Plan B nach 3h |
| SSH geht nicht | ThinkPad nicht im Hotspot oder andere IP | WLAN am ThinkPad prüfen, `hostname -I` am Pi |
| Armband ca. 10 s weg und kommt wieder | WLAN-Reconnect der Firmware (`kWifiRetryMs`) | iPhone näher hin, entsperrt lassen |

## 9. Notizen vom Tag (ausfüllen)

| Uhrzeit | Was | Ergebnis |
|---|---|---|
| 09:17–09:30 | Alte Demo (Schritt 2) | lief stabil, beide Streams live. Im Status-Log kein Regel-Alarm: Der Ausschlag kam nach der Anleitung „5 s warten“ zu spät, siehe 3g. |
| ca. 09:28 | Rechenzeit Pi (3c) | 0,32 ms Median, 0,62 ms Maximum pro Fenster, die Tests auf dem Pi laufen durch |
| 09:31–09:42 | KI-Tests (3g) | Stehen 0 %. Rücken- und Seitenlage ergeben „Fall pattern“ nach 3–4 s, die Regel bleibt still. Liegen plus sofortiger Ausschlag: KI und Regel lösen aus, die Regel nach 7 s. Zwei weitere Episoden mit „Fall pattern“ (09:34:27, 09:35:07), vermutlich Stuhl und Boden-Sitzen, noch bestätigen. |
| | Entscheidung 10:30 | Grün / Plan B |
| | Test ohne Internet (4) | |
| | Probe 1 / Probe 2 | |
