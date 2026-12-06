# Auftrag für den Wearable-Agenten – LIS2DH kabellos zum Raspberry Pi

> **Historische Übergabe.** Aktueller Einstieg: [08-Agenten-Uebergabe](../08-Agenten-Uebergabe.md). WLAN-Firmware und LiDAR-Schwelle sind auf `main`. Die Live-Demo auf dem Pi hat im kontrollierten Liegeversuch nach 5,29 s einen Terminalalarm ausgegeben. Die Details und der Startbefehl stehen in der aktuellen Übergabe.

## Ziel

Der Arduino Nano ESP32 liest den vorhandenen LIS2DH am Handgelenk aus und sendet die Beschleunigungswerte per WLAN an den Raspberry Pi 5. Für den kabellosen Test bekommt der Nano Strom über eine USB-Powerbank. Am Ende soll der Pi die Daten empfangen, speichern und zeitlich mit seinem LiDAR-Stream vergleichen können.

Repository: [ademragam/roomcue](https://github.com/ademragam/roomcue). Lies zuerst die aktuelle `AGENTS.md` sowie die vorhandene Wearable-Firmware und Dokumentation. Einstiegspunkte: [Firmware](https://github.com/ademragam/roomcue/blob/main/wearable/src/main.cpp), [Wearable-Datenformat](https://github.com/ademragam/roomcue/blob/main/docs/wearable-to-pi.md), [Pi-Recorder](https://github.com/ademragam/roomcue/blob/main/pi/record_wearable.py).

## Bestätigter Ausgangspunkt

- Der LIS2DH (DFRobot SEN0224) ist per I²C an den Nano ESP32 angeschlossen. Der Sensor wurde an Adresse `0x18` erkannt. Die Firmware läuft mit ±8 g und nominal 50 Hz.
- Im USB-Test am Pi schrieb der Recorder in 15 Sekunden **754 Samples**. Es gab 0 geclippte Samples, 0 fehlerhafte Zeilen und 1 gemeldeten Sample-Überlauf.
- Der Pi liest den RPLIDAR über USB und gibt den LiDAR-Status pro Scan als JSON aus. Das gespeicherte Rechteck und der Präsenzwechsel wurden am Pi geprüft.
- Die aktuelle Firmware wartet beim Start mit `while (!Serial)` auf USB-Serial. Für den Powerbank-Betrieb muss der Nano auch ohne angeschlossenen seriellen Host starten.
- Es gibt einen gemeinsamen Nano. Berkan braucht ihn zunächst mit der funktionierenden USB-Firmware für die parallele Aufzeichnung von Wearable und LiDAR.

## Arbeitsteilung und Zeitplan

| Verantwortlich | Jetzt parallel | Sobald der gemeinsame Nano frei ist |
| --- | --- | --- |
| Wearable-Agent und Teampartner | WLAN-Versand auf dem eigenen Laptop entwickeln, bauen und dokumentieren | Firmware nach Absprache aufspielen, Nano an die Powerbank hängen und WLAN-Versand prüfen |
| Berkan | Beide Sensoren am Pi per USB aufzeichnen und den UDP-Empfang mit Pi-Zeitstempeln vorbereiten | Empfang und Aufzeichnung am Pi gemeinsam mit dem Wearable testen |

Beginne auf einem eigenen Branch von der aktuellen `main`, zum Beispiel `feat/wearable-wifi-udp`. Baue den Stand zuerst auf dem Laptop. Warte mit dem Flashen oder Umstecken, bis Berkan die USB-Aufnahme beendet und den Nano freigegeben hat.

## Implementierung im Wearable

1. **Sensorpfad wiederverwenden.** Behalte die bestehende I²C-Initialisierung, die Identitätsprüfung, die Ausleserate, die Umrechnung in m/s² und die Qualitätsflags. Verwende für USB und UDP denselben erzeugten Messwert.
2. **Autonomen Start ermöglichen.** Entferne die blockierende USB-Wartebedingung. Gib USB-Diagnosen nur aus, wenn eine serielle Verbindung verfügbar ist. Die bisherige CSV-Ausgabe über USB soll für weitere kabelgebundene Tests nutzbar bleiben.
3. **WLAN einrichten.** Mache SSID, WLAN-Passwort, Pi-Zieladresse und UDP-Port lokal konfigurierbar. Nutze als Startwert für den Port `5005` und stimme ihn mit Berkan ab. Das Passwort gehört in die lokale Konfiguration. Gib im Repo eine Beispielkonfiguration oder eine kurze Setup-Anleitung an.
4. **UDP senden.** Sobald das WLAN verbunden ist, sende pro gültigem Sample ein Datagramm an den Pi. Begrenze Wartezeiten beim Verbindungsaufbau und beim Wiederverbinden, damit die Sensorabfrage und die serielle Diagnose bedienbar bleiben. Prüfe, dass der Versand wieder anläuft, wenn die WLAN-Verbindung kurz unterbrochen wurde.
5. **Status sichtbar machen.** USB-Diagnosen können Start, WLAN-Verbindung, eigene IP und Zieladresse melden. Verwende eine vorhandene LED nur dann als Statusanzeige, wenn sie den Test ohne USB erleichtert.

## Vereinbarter UDP-Datenvertrag

- **Transport:** UDP im selben lokalen WLAN. Für den ersten Test kann das bestehende WLAN dienen, sofern sich die Geräte dort direkt erreichen. Für die Offline-Demo ist ein lokaler Pi-Hotspot vorgesehen.
- **Ziel:** erreichbare WLAN-IP des Pi und zunächst Port `5005`. Der Empfänger verwendet denselben Port.
- **Framing:** genau eine ASCII-CSV-Datenzeile ohne Kopfzeile oder Diagnose pro Datagramm. Ein optionaler Zeilenumbruch am Ende ist in Ordnung.
- **Felder in Reihenfolge:** `t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun`.
- **Zeit und Einheiten:** `t_ms` ist die Laufzeit des Nano in Millisekunden. Die Achsenwerte sind in m/s². `clipped` und `overrun` sind jeweils `0` oder `1`. Das vorhandene `overrun`-Flag beschreibt den Sensor, daher ermittelt der Pi die empfangene Rate zusätzlich aus der Zahl gültiger Pakete pro Zeit.
- **Beispielpaket:** `12340,0.120,-0.340,9.780,0,0`.
- **Pi-Zeitstempel:** Der Pi ergänzt beim Empfang `t_monotonic_s` mit `time.monotonic()`. Dieser Zeitstempel dient als gemeinsame Zeitbasis für LiDAR und Wearable. Der Nano-Zeitstempel bleibt für Reihenfolge und Diagnose erhalten. USB- und WLAN-Pufferung können die Empfangszeit gegenüber dem tatsächlichen Messzeitpunkt verschieben.

## Abnahmetest am gemeinsamen Aufbau

1. **Vor dem Flashen:** Firmware für den vorhandenen Nano-ESP32-PlatformIO-Build kompilieren. Lokal bestätigen, welche WLAN-Konfiguration, Pi-IP und welcher Port verwendet werden.
2. **Nach der Übergabe:** Firmware aufspielen. Den Pi-Empfänger starten. Das USB-Datenkabel zwischen Nano und Pi abziehen und den Nano nur über die Powerbank versorgen.
3. **Empfang prüfen:** Für rund 15 Sekunden sowohl ruhige als auch bewegte Phasen aufzeichnen. Erwartet sind ungefähr 50 gültige Datagramme pro Sekunde, sechs parsebare Felder je Paket, endliche Achsenwerte und nachvollziehbare Änderungen beim Bewegen.
4. **Neustart prüfen:** Nano über die Powerbank neu starten. Der Pi soll wieder Daten empfangen, ohne dass jemand einen seriellen Monitor öffnet. Wenn Zeit bleibt, zusätzlich eine kurze WLAN-Unterbrechung testen.
5. **Gemeinsame Aufnahme:** LiDAR und Wearable auf demselben Pi parallel laufen lassen. Prüfen, ob ein eindeutig ausgeführter Bewegungsablauf in beiden Streams zeitlich nachvollziehbar ist. Für diesen Schritt genügt eine reproduzierbare Aufnahme mit beiden Zeitreihen.

## Übergabe

Öffne nach dem lokalen Build einen PR mit der Firmware-Änderung und der WLAN-Setup-Anleitung. Gib Berkan Branch oder Commit, erwartetes Paketformat, Zielport und den tatsächlichen Stand der Hardwaretests. Wenn der Nano noch für die USB-Aufnahme gebraucht wird, markiere den Powerbank- und Empfangstest als offen. Die Fusion und die Alarmentscheidung bleiben ein eigener gemeinsamer Arbeitsschritt.
