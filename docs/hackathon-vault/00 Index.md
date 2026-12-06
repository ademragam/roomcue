---
title: KA:IGNITE Hackathon – Index
erstellt: 2026-12-04 21:05 (Europe/Berlin)
zuletzt_aktualisiert: 2026-12-06 02:12
tags: [hackathon, ka-ignite, edge-ai]
---

# KA:IGNITE Hardware-Hackathon

- **Termin:** 04.–06.12.2026
- **Ort:** KIT nova Makerspace, Wilhelm-Nusselt-Weg 4, Karlsruhe
- **Veranstalter:** HACK//OPS mit KAIRA (Karlsruhe Intelligent Robotics Association)
- **Format:** ca. 100 Teilnehmende, Hardware-Pflicht (nichts Software-only)
- **Track-Wahl:** bis Freitag 19:00 (siehe [03 Entscheidungslog](03%20Entscheidungslog.md))

**Aktueller Stand (2026-12-06 00:47 MEZ).** 23 akzeptierte Serienläufe sind übertragen und lokal ausgewertet. Die kombinierte Regression erkannte bei Berkan 6/6 Liegephasen und löste bei 2/9 harmlosen Kernläufen aus. Für Adems separaten Test, Grenzen und Reproduktion siehe [12-ML-Serienvergleich](12-ML-Serienvergleich.md). Die Hackathon-Demo bleibt regelbasiert.

## Notizen
- **[15-Ablauf-Sonntag-06-12](15-Ablauf-Sonntag-06-12.md): Sonntag hier starten.** Oben der aktuelle Stand (Demo mit Langlieger-Alarm 0,6 / 15 s, Live-Tests), §7 GitHub-Stand, danach Packliste, Aufbau, Pitch, Störungen
- [16-Technik-Erklaerung-Auswertung](16-Technik-Erklaerung-Auswertung.md): **Technik einfach erklärt** (LiDAR, Armband, Baseline, KI, Kombination), Auswertungstabelle inkl. Ablation, warum Sitzen, Halten und Adem Probleme machen, Verdeckung, Optimierungspotenzial
- [13-Live-ML-Stresstest-Pitch](13-Live-ML-Stresstest-Pitch.md): Nacht 06.12.: Live-ML im Schattenmodus (Branch, noch ungetestet auf Hardware), Replay-Backup, Stresstest p = 0,003, Pitch-Grafiken, Ablauf für morgen früh
- [14-Jury-Fragen](14-Jury-Fragen.md): Kern in vier Sätzen und ehrliche Antworten auf schwierige Fragen
- [12-ML-Serienvergleich](12-ML-Serienvergleich.md): 23 markierte Läufe, lokaler Modellvergleich und separater Test mit Adem; Nachanalyse: Übertragung scheitert v. a. an der Handgelenk-Lage Die optionale lokale ML-Vorschau für den Pi ist per Replay geprüft.
- [08-Agenten-Uebergabe](08-Agenten-Uebergabe.md): aktueller Stand, Zuständigkeiten und nächster Test
- [01 Idee SilentGuard](01%20Idee%20SilentGuard.md): die Projektidee
- [02 Stand und Hardware](02%20Stand%20und%20Hardware.md): was wir haben, was fehlt
- [03 Entscheidungslog](03%20Entscheidungslog.md): Entscheidungen mit Zeitstempel
- [04 ML-Plan](04%20ML-Plan.md): geplanter Ausbau und Modellvalidierung
- [09-ML-Datenerhebung-Auswertung](09-ML-Datenerhebung-Auswertung.md): acht Aufnahmen, Scores, Datenlücken und Reproduktion
- [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md): bestandener Probelauf, Wearable-Fehlersuche und Einstieg in Runde 1
- [10-Aufnahmeplan-markierte-Laeufe](10-Aufnahmeplan-markierte-Laeufe.md): Nacht 05./06.12.: Setup, Ablauf mit Markern, Runden, vorab festgelegte Auswertungsregeln
- [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md): Verkabelung, Netzwerk, Ablauf von Raum-Scan bis Alarm
- [06-LiDAR-Stand](06-LiDAR-Stand.md): Hardwaretest, LiDAR-Hinweis und Zeitstempel für die Fusion

- [07-Teststand-LiDAR-Wearable](07-Teststand-LiDAR-Wearable.md): bestätigter Gesamtstand und Zeitpunkte der Tests

## Die drei Challenges (laut Folien)
1. **Robotics:** eigene heikle Manipulationsaufgabe mit Roboterarm (HormaCore-Arme), Endeffektor/Greifer als Hauptbau. Bewertung: Task Definition, Manipulation, Perception & Control, Kreativität, Umsetzung.
2. **Edge AI:** KI lokal, Live-Demo ohne Internet (Mikrocontroller, Board oder lokaler Server). Bewertung: Relevanz des Problems, Lösungsqualität, Live-Demo, Hardware-Fit.
3. **Personal Companion:** physisches Gerät, das einen Alltagsmoment erleichtert, von Grund auf gebaut, senst und reagiert. Bewertung: Relevanz, Interaktion/Nutzen, Funktion, Kreativität, Umsetzung.

## Gewählt
**Track 2: Edge AI** ist offiziell eingereicht.

**Projekt:** SilentGuard (siehe [01 Idee SilentGuard](01%20Idee%20SilentGuard.md)). Workflow laut Whiteboard: [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md).

**Teamorganisation (Sa 09:17):** Berkan = linke Hälfte (Umgebungssensorik: Lidar, Wärmebild, räumliche Verarbeitung). Adem = rechte Hälfte (Wearable: LIS2DH, ESP32, Gehäuse, Bewegungsmerkmale). Pi-Fusion, ML und Ausgabe gemeinsam. Details: [05 Architektur und Workflow](05%20Architektur%20und%20Workflow.md).

**Stand 2026-12-06 00:31 MEZ:** Berkans drei Runden sind vollständig (18 akzeptierte Läufe einschließlich der drei Zusatzaufnahmen). Offen sind Adems fünf separate Kernläufe für Runde P, beginnend mit Rückenlage. Siehe [11-Probelauf-Wearable-Diagnose](11-Probelauf-Wearable-Diagnose.md).

**Lokaler Modellvergleich nach der Aufnahmeserie:** Alle 23 akzeptierten Läufe samt Markerdateien und Prüfprotokoll wurden auf dem ThinkPad eingelesen. Methoden, Ergebnisse je Person, Reproduktion und offene Demo-Abnahme stehen in [12-ML-Serienvergleich](12-ML-Serienvergleich.md).
