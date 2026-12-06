---
title: SilentGuard · Kernaussagen und Antworten auf Jury-Fragen
erstellt: 2026-12-06 03:00 (Europe/Berlin)
tags: [hackathon, silentguard, pitch, jury]
---

# SilentGuard · Kernaussagen und Antworten auf Jury-Fragen

Zahlen aus [12-ML-Serienvergleich](12-ML-Serienvergleich.md) und [13-Live-ML-Stresstest-Pitch](13-Live-ML-Stresstest-Pitch.md). Platzhalter in eckigen Klammern **erst nach dem Test am Morgen** ausfüllen oder den Satz weglassen.

**Vorher entscheiden:** Repo und Dashboard heißen „Thermalguard“, Idee und Pitch „SilentGuard“, und eine Wärmekamera wird nicht genutzt. Ein Name für Folien, Dashboard und Gespräch.

## Kern in vier Sätzen

1. Eine einfache Schwellenregel erkennt langsames Zusammensinken nicht: **0 von 8** kontrollierten Liegeläufen.
2. Das LiDAR allein übersieht die gekrümmte Seitenlage: **0 von 3**.
3. Ein kleines Modell aus beiden Sensoren erkannte **6 von 6** Liegephasen in zurückgehaltenen Läufen, bei **2 Fehlalarmen in 9** Alltagsläufen. Mit nur einem Sensor waren es jeweils 6 von 9 Fehlalarmen.
4. Bei einer zweiten Person war es schlechter, weil jeder sein Handgelenk anders hält. Deshalb sind mehr Personen im Training und ein Sensor am Rumpf der nächste Schritt.

## Antworten

**Was macht die KI genau?** *(Stand 06.12. 10:10, mit Langlieger-Alarm)*
Sie erkennt auf dem Pi ein Liegemuster in der Bodenzone. Bleibt die erkannte Liegephase 15 s bestehen, schlägt der optionale Langlieger-Alarm an. Wer vorher aufsteht, löst diesen ML-Alarm nicht aus; die separate Aufprall-Regel kann weiterhin alarmieren. Einen Sturz von bewusstem Hinlegen unterscheidet das Modell nicht.

**Warum 15 Sekunden?**
15 s ist die Wartezeit unserer Demo. In unseren zurückgehaltenen Aufnahmen gab es damit keinen Langlieger-Alarm in 15 Alltagsläufen; die längste harmlose Episode dauerte etwa 10 s. Die Wartezeit ist nicht medizinisch validiert.

**Was löst noch Fehlalarme aus?**
Zwei Situationen kennen wir aus dem Live-Test: lange in der Zone stehen, mit dem Handy in der Hand, an der das Armband sitzt, und auf einem Stuhl in der Zone sitzen, die Hände auf den Oberschenkeln. Das 2D-LiDAR misst keine Höhe, und das Handgelenk liegt dann ähnlich wie im Liegen. Deshalb nehmen wir Sitzmöbel aus der Bodenzone aus, genau wie Bett und Sofa. Der nächste Schritt ist ein Sensor am Rumpf.

**Warum war es bei der zweiten Person schlechter?**
Die gemessene Handgelenk-Richtung unterschied sich. Eine andere Trageweise oder Armhaltung könnte das erklären. Liegen wurde trotzdem erkannt, Sitzen aber für Liegen gehalten. Lösung: eine kurze Kalibrierung beim Anlegen und mehr Personen im Training. Details: [16-Technik-Erklaerung-Auswertung](16-Technik-Erklaerung-Auswertung.md) §7.

**Braucht ihr das Armband überhaupt?**
Ja. Ohne die Handgelenk-Richtung steigen die Fehlalarme von 2 auf 6 von 9, genauso viele wie mit dem LiDAR allein.

**Was, wenn jemand mit den Füßen zum LiDAR liegt?**
Dann sieht das LiDAR nur die Füße, und das Armband muss entscheiden. Ein zweiter LiDAR aus einem anderen Winkel könnte die Verdeckung verringern.

**Lässt sich das mit mehr Daten verbessern?**
Zusätzliche Aufnahmen mit verschiedenen Sitzhaltungen könnten helfen. Beim Handy in der Hand können sich die Messwerte mit Liegehaltungen stark überlappen. Dort braucht es mehr Information: die Vorgeschichte, die Form am Boden oder einen Sensor am Rumpf.

**Warum nimmt die KI das Bett nicht als Liegen?**
Das Bett selbst wurde nicht getestet. In einer Offline-Gegenprobe wurden die LiDAR-Geometriemerkmale aus aufgezeichneten Liegefenstern entfernt; der Median-Score sank dabei von 0,99 auf 0,17. Das zeigt den Einfluss der Raummerkmale, ersetzt aber keinen Test mit Bett oder Sofa.

**Wo ist hier die KI, die Demo ist doch eine Regel?**
*(Ältere Antwort für die Konfiguration ohne `--ml-alarm-after`.)* Der Alarm ist bewusst regelbasiert, weil er verlässlich und erklärbar sein soll. Das gelernte Modell läuft daneben auf dem Pi im Schattenmodus und zeigt seinen Score live im Dashboard. Auf dem Pi 5 braucht es 0,3 ms pro 2-Sekunden-Fenster (Median, gemessen am 06.12. während die Demo lief, höchstens 0,6 ms). Ausgewertet haben wir es offline auf zurückgehaltenen Läufen: 6 von 6 Liegephasen gegenüber 0 von 6 bei der Regel.

**Warum schlagt ihr in der Demo mit dem Arm aus?**
Wir simulieren den Aufprall, weil wir uns auf der Bühne nicht wirklich fallen lassen. Unsere eigenen Daten zeigen die Grenze der Regel: Ohne Aufprall löst sie bei langsamem Hinlegen nie aus (0 von 23 Läufen). Genau dafür haben wir das Modell trainiert.

**Wie viele Daten habt ihr?**
23 markierte Läufe à 35 s, dazu 8 frühere. Zwei Personen, ein Raum, kein echter Sturz. Positiv ist kontrolliertes Liegen am Boden. Wir behaupten keine validierte Sturzerkennung.

**Ist das nicht überangepasst?**
Getestet wurde immer auf Runden, die das Modell nicht gesehen hat, und die Regeln standen vor der Aufnahme fest. In einem exakten Permutationstest mit 1.000 zufälligen Labelzuordnungen schnitten nur 3 so gut ab wie die echte, also p = 0,003. Die Erkennung blieb in allen 27 geprüften Einstellungen bei 6 von 6. Ehrlich bleibt aber: Bei einer zweiten Person gab es 2 von 3 Fehlalarmen, und das liegt nicht an der Schwelle. Die Übertragung auf neue Personen ist offen.

**Wie sicher ist „6 von 6“?**
Bei so wenigen Läufen reicht das 95-%-Intervall von 54 bis 100 %. Es zeigt, dass der Ansatz in diesem Aufbau funktioniert, ist aber keine Erkennungsrate.

**Wie unterscheidet ihr einen Sturz vom bewussten Hinlegen?**
Heute gar nicht. Wir erkennen „Person liegt nach einer Bewegung am Boden“. Zwei Wege dahin: kontrollierte Stürze auf einer Matte aufnehmen, damit der Aufprall als Merkmal lernbar wird, und eine Rückfrage per Sprache („Alles in Ordnung?“) mit Bestätigung, bevor alarmiert wird.

**Warum reicht keine Smartwatch?**
In unseren Daten löste das Modell nur mit dem Handgelenk in 6 von 9 harmlosen Läufen Alarm aus, mit beiden Sensoren in 2 von 9. Studien finden ebenfalls, dass Geräte nur am Handgelenk schlechter erkennen als Geräte am Rumpf und mehr Fehlalarme geben.

**Warum keine Kamera?**
Das LiDAR sieht nur Abstände in einer Ebene knapp über dem Boden. Es gibt keine Bilder und keine Gesichter. Alles wird auf dem Pi verarbeitet, keine Sensordaten verlassen die Wohnung.

**Läuft das ohne Internet?**
Ja. Das WLAN verbindet nur Armband und Pi. [Nach dem Test: „Wir haben auf dem Pi die Internet-Route entfernt, und die Demo lief weiter.“] Im Einsatz würde nur der Alarm das Haus verlassen.

**Wie schnell kommt der Alarm?**
Die Regel löste im früheren Live-Test 5,29 s nach der Wearable-Spitze aus. Das Modell löste in Berkans zurückgehaltenen Läufen 2,3 bis 8,2 s nach dem Hinlegen aus, also nach drei Fenstern über der Schwelle.

**Was ist mit Fehlalarmen beim Sitzen?**
Die bekannte Schwäche: 2 von 9 bei Berkan, beide Male auf dem Stuhl. Die Ursache ist die Lage des Handgelenks, die beim Sitzen ähnlich sein kann wie beim Liegen. Abhilfen: ein Sensor am Rumpf, eine kurze Kalibrierung beim Einrichten und die Rückfrage vor dem Alarm.

**Zwei Personen im Raum, Haustiere?**
Nicht getestet. Das LiDAR verfolgt den größten Cluster in der Testfläche. Mehrere Personen und Tiere sind offene Punkte.

**Akku, Tragbarkeit?**
Nicht gemessen, in der Demo hängt das Armband an einer Powerbank. Der nächste Schritt wäre, Ereignisse direkt auf dem ESP32 zu erkennen und nur bei Verdacht zu senden. Das spart Energie und übersteht WLAN-Aussetzer.

**Warum kein Deep Learning?**
Mit 20 Kernläufen wäre ein großes Netz nicht seriös prüfbar. Rohe LiDAR-Scans haben wir noch nicht gespeichert. Deshalb ein kleines, erklärbares Modell. Mit mehr Daten wäre der nächste Schritt ein vortrainiertes Handgelenk-Modell (Oxford, 700.000 Personentage) plus ein kleines Netz auf dem LiDAR-Bild.

**Was kommt als Nächstes?**
1. Mehr Personen und kontrollierte Stürze auf einer Matte, getestet an Personen, die das Modell nie gesehen hat.
2. Mehr Information pro Sensor: Form statt nur Länge aus dem LiDAR, Ereignisfolge und Kalibrierung am Wearable.
3. Rückfrage statt Sofortalarm, Erkennung des Aufpralls schon auf dem ESP32.
