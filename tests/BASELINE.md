# Messergebnisse

Gemessen mit `tests/messen.mjs` gegen die geprüfte Referenz in `tests/data/clips/`. Rohwerte je Lauf: `tests/data/laeufe/`.

## Stand 24.12.2026 abends: mehrere Läufer (`adb1ca9`)

Anlass: „wenn ich mehrere Läufer hab, klappt es gar nicht“. Vergleich gegen `dd5bce4` (Abschnitt darunter).

| | vorher | jetzt |
| --- | --- | --- |
| **Prüfset (10)**, richtige Person, Mittel der Clips | 94,0 % | **94,9 %** |
| Prüfset, richtige Person, alle Bilder | 97,1 % | **93,8 %** (schlechter) |
| Prüfset, falsche Person / ohne Warnung | 0,5 % / 3 Bilder | 0,5 % / 2 Bilder |
| Prüfset, fremde Person, obwohl Ziel nicht im Bild | 3 Bilder | 10 Bilder (schlechter, `berlin_hoch`) |
| Entwicklung (17), Mittel, Zwischenstand `7af898b` | 86,8 % | 91,6 %, falsch 0,2 % |
| 34 weitere Läufer in Entwicklungsclips, Zwischenstand `a9b12c7` | 81,1 %, falsch 6,1 % (live `ba17190`: 74,9 %, 5,5 %) | 84,2 %, falsch 5,1 % |

**Einschränkung:** Das Prüfset wurde an diesem Abend viermal gemessen (`293a532`, `54bab77`, `7af898b`, `adb1ca9`). Eingestellt wurde nur auf Entwicklungsclips, aber dass zwei Prüfclips mehr Ausfälle hatten, war beim letzten Schritt bekannt. Der Wert ist damit nicht mehr ganz unabhängig. Für das nächste Urteil neue Prüfclips anlegen.

Referenz der 34 weiteren Läufer ungeprüft; einige Ausreißer sind Fehler der Referenz (Zuschauerkopf, Spurwechsel).

Einzelne Clips: `enugu_100b` 36,4 → 81,8 %, `kanto_w2_ziel` 30,4 → 62,5 %, `enugu_200g` 88,1 → 97,8 %, `kazan_start` 56,8 → 86,4 %. Schlechter: `kanto_m1_ziel` 99,0 → 78,0 % (mehr „verloren“, keine falsche Person). Weiter schwach: `kanto_w1_ziel` 38,3 % (fast gleich gekleidete Läuferinnen).

| Änderung | Wirkung | Entscheidung |
| --- | --- | --- |
| Mehrere Personen im Bild: Rahmen zeigen, ohne Antippen keine Auswertung | keine Auswertung der falschen Person | behalten |
| Trikot am Skelett prüfen statt nur Kastenfarbe | Überholen in `enugu_200g`: Skelett bleibt nicht mehr auf dem Falschen | behalten |
| Vier Streifen (Schulter, Brust, Bauch, Hose) statt eines Rumpfwerts | bei 1 % Verwechslung 25 → 58 % der echten Bilder erkannt (`kleidung_vergleichen.py`) | behalten |
| Wiederaufnahme nur über das Trikot, nicht über die Kastenfarbe | `kanto_w1_ziel` falsch 52 → 0,7 % | behalten |
| Größe vor der Verdeckung statt des letzten, halb verdeckten Kastens | Voraussetzung für `enugu_100b`, `kanto_w2_ziel` | behalten |
| Auch an derselben Stelle im Bild suchen, wenn die Kamera schwenkt | `enugu_100b` | behalten, ohne Schwenk-Bedingung 50 Bilder mit Fremden in `berlin_*` |
| Ablehnen nur, wenn ein Tausch möglich war | `kanto_w2_start` 76,7 → 100 % | behalten |
| Kastenbreite bestrafen, Sprung der Farbähnlichkeit | schadet | verworfen |

## Stand 24.12.2026: Verfolgung, Pose und Schwenk zusammen

Alte App (1cf83c2) gegen `dd5bce4`, alle 27 Clips, in der echten App auf dem Mac M2. Das Prüfset wurde für diesen Stand genau einmal gemessen.

| | Entwicklung (17) alt → neu | **Prüfset (10) alt → neu** | Ziel Prüfset |
| --- | --- | --- | --- |
| richtige Person, Mittel der Clips | 60,6 → 86,8 % | 65,8 → **94,0 %** | 95 % |
| richtige Person, alle Bilder | 62,9 → 86,8 % | 72,2 → **97,1 %** | 95 % |
| falsche Person | 22,2 → 0,3 % | 14,5 → **0,5 %** | |
| falsche Person ohne Warnung (Bilder) | 755 → 6 | 217 → **3** | 0 |
| fremde Person, obwohl Ziel nicht im Bild (Bilder) | 1 → 2 | 29 → **3** | 0 |
| Beinfehler bereinigt, Median / 90 % (Körperhöhe) | 16,8 / 42,9 → 1,1 / 2,9 % | 7,6 / 23,2 → **1,0 / 4,6 %** | |
| Links/Rechts vertauscht, bereinigt | 19,5 → 0,1 % | 12,0 → **0,4 %** | |
| Armpunkte grob falsch, bereinigt | 28,4 → 0,7 % | 11,7 → **0,3 %** | |

Schlechter als die alte App: `kanto_w1_ziel` (84,7 → 37,0 %, die alte hatte dort 15,3 % falsche Person) und minimal `berlin_seite4`, `gps_400_ziel`, `kanto_m1_ziel`, `plos_hinten`. Schwach bleiben lange Verdeckungen: `kanto_w2_ziel` 30,4 %, `enugu_100b` 36,4 %, `kazan_start` 56,8 %.

### Kameraschwenk
Gemessen gegen ORB + RANSAC auf dem großen Bild (3706 Bildpaare aus 10 Entwicklungsclips): Fehler über 40 Pixel **4,7 → 0,9 %**, 98 % der Fehler unter 79 → 12 Pixel. Behalten: nur senkrechte Kanten, Vergleich von Helligkeit und Kanten, Kosten für Sprünge gegenüber dem vorigen Schwenk. Verworfen: niedrigere Kappung (schlechter), quadratische Sprungkosten (bei ruckeliger Handkamera schlechter).

### Wiederaufnahme nach Verlust
| Änderung | Wirkung | Entscheidung |
| --- | --- | --- |
| nur in erreichbarer Entfernung, am selben Bildrand, danach „unsicher“ | `kanto_w1_ziel` falsch 55 → 0 %, `berlin_seite1` Fremde 25 → 0 | behalten |
| Folge: anderer Läufer über den normalen Weg (`enugu_200g` 34 % falsch) | nach 0,25 s Lücke zählt nur die ursprüngliche Kleidung: 2 % falsch | behalten |
| gerade woanders sichtbare Personen gelten nicht als Verwechslungsgefahr | `enugu_200g` 50,7 → 88,1 % | behalten |

## Schritt 3: Pose, nur Entwicklungsset (23.12.2026)

Prüfsetwerte stehen oben.

Acht alte Entwicklungsclips. Beinfehler in % der Körperhöhe, Mittel der Clips. „Bereinigt“ ist die Pose, aus der die App Winkel und Kontakte rechnet.

| | nach Schritt 2 | jetzt |
| --- | --- | --- |
| Rohpose: Median / 90 % | 1,3 / 4,8 | **1,1 / 3,4** |
| Rohpose: Links/Rechts-Tausch | 1,3 % | **0,1 %** |
| bereinigt: Median / 90 % / 98 % | 4,8 / 18,7 / 35,1 | **1,1 / 3,5 / 11,7** |
| bereinigt: Links/Rechts-Tausch | 29,5 % | **0,1 %** |
| bereinigt: vorhandene Beinpunkte | 83,4 % | **100 %** |

Die alte Bereinigung hat die gute neue Pose also verschlechtert: Sie tauschte Beine nach dem Schrittrhythmus, auch wo die Pose stimmte.

| Änderung | bereinigt 90 % | Entscheidung |
| --- | --- | --- |
| kein Beintausch nach Schrittrhythmus | 18,7 → 5,6 | behalten |
| keine starren Knochenlängen (bei Zoom falsch) | 5,6 → 4,2 | behalten |
| alle Stücke statt nur das längste | 4,2 → 4,4, dafür 85,9 → 100 % der Punkte | behalten |
| RTMPose-m statt RTMPose-s | 4,4 → 3,5 | behalten |
| Bild-zu-Bild-Tauschprüfung auch abschalten | schlechter | verworfen |
| Knochenlängen mit mitwachsendem Maßstab | keine Verbesserung | verworfen |
| Glättung nach Punktsicherheit, unsichere Punkte weglassen, robuste Wiederholung | keine Verbesserung | verworfen |
| RTMPose-s: gespiegelt mitteln, engerer/weiterer Kasten, zweiter Durchgang | höchstens 5,3 → 4,9 roh, bei doppelter Zeit | verworfen |

### Arme (neu gemessen, bereinigte Pose, 12 Läufe, davon 7 noch mit RTMPose-s)

| | Median / 90 % / 98 % | grob falsch (über 10 % Körperhöhe) |
| --- | --- | --- |
| Rohpose | 1,2 / 4,1 / 9,5 | 2,2 % |
| Bereinigung bisher | 1,4 / 4,9 / 9,7 | 3,0 % |
| ohne Armtausch von Bild zu Bild (**behalten**) | 1,3 / 4,2 / 8,8 | 2,1 % |

Der Armtausch blieb nach einem Fehlgriff auf der falschen Seite hängen (`plos_seite`: 5 → 17 % grob falsch). Bei den Beinen hilft dieselbe Regel weiter (Tausch 0,62 → 0,27 %).

### Idee des Nutzers: Bewegung muss zum eigenen Laufrhythmus passen
Umgesetzt als Vergleich jedes Punktes mit demselben Punkt einen und zwei Doppelschritte davor und danach, nur im eigenen Video. Abweichende Punkte verwerfen oder aus den eigenen Schritten ergänzen.
- Arme grob falsch 2,1 → 1,9 bis 2,0 %. Beine 98 % 11,2 → 10,7 bis 11,1. `enugu_200g` dabei schlechter (18,2 → 19 bis 21). Strengere Grenzen verschlechtern deutlich.
- **Noch nicht eingebaut**, weil der Gewinn zu klein ist. Mit RTMPose-m sind in fünf Läufen nur 12 von 2634 Beinpunkten grob falsch, in 9 davon ist auch die Referenz unsicher.
- Offen: nur als Warnung nutzen („dieser Schritt passt nicht zu deinen anderen“), und erneut prüfen auf Material ab 120 fps, dort ist die Bewegung zwischen zwei Bildern klein und die Prüfung schärfer.

## Neue Clips: Verfolgung auf 17 Entwicklungsclips

| | alte App | jetzt |
| --- | --- | --- |
| richtige Person, Mittel der Clips | 60,6 % | **86,4 %** |
| richtige Person, alle Bilder | 62,9 % | **86,9 %** |
| falsche Person (Bilder) | 22,2 % | 5,1 % |
| keine Pose (Bilder) | 14,9 % | 8,0 % |

| neuer Clip | richtige Person alt → jetzt | falsche Person jetzt | Beinfehler Median (90 %) jetzt |
| --- | --- | --- | --- |
| kanto_w1_start (400 m Hürden) | 100,0 → 73,0 % | 0,0 % | 0,9 (2,1) |
| kanto_w1_ziel (400 m Hürden) | 84,7 → **41,7 %** | **55,3 %** | 0,8 (2,2) |
| kanto_w2_start (400 m Hürden) | 78,9 → 100,0 % | 0,0 % | 1,3 (3,7) |
| kanto_w2_huerden (400 m Hürden) | 32,9 → 100,0 % | 0,0 % | 1,1 (2,7) |
| kanto_w2_ziel (400 m Hürden) | 5,4 → 39,7 % | 0,9 % | 0,9 (2,4) |
| berlin_seite1 | 96,7 → 96,7 % | 0,0 %, dazu 25 Bilder Fremder ohne Zielperson | 0,6 (1,6) |
| berlin_seite4 | 94,4 → 91,7 % | 0,0 % | 0,6 (1,3) |
| plos_seite_schnell | 43,1 → 100,0 % | 0,0 % | 1,0 (3,5) |
| plos_prothese | 2,0 → 100,0 % | 0,0 % | nicht gewertet, Referenz beim Prothesenbein falsch |

**Rückschritt:** Bei `kanto_w1_ziel` und `kanto_w1_start` war die alte App besser. Bei `kanto_w1_ziel` bleibt die neue nach einer Verdeckung unbemerkt auf einer anderen Läuferin. 162 falsche Bilder ohne Hinweis im ganzen Set, Ziel ist 0.

## Neu antippen (vier Gruppenclips, richtige Person im Mittel)

| ohne | einmal | zweimal |
| --- | --- | --- |
| 81,5 % | 93,3 % | 95,3 % |

Simuliert: getippt wird in die Mitte der längsten Lücke. Fast der ganze Gewinn kommt von `enugu_100b` (36,4 → 83,5 → 91,7 %). Der zweite Tipp brachte dort auch 5 % falsche Bilder, weil er mitten in einer Überdeckung lag.

## Schritte 1 und 2: Personensuche und Verfolgung (23.12.2026)

| | Entwicklung vorher | nachher | Prüfset vorher | nachher | Ziel |
| --- | --- | --- | --- | --- | --- |
| richtige Person, Mittel der Clips | 61,6 % | **90,7 %** | 57,2 % | **82,3 %** | 95 % |
| richtige Person, alle Bilder | 76,3 % | 94,8 % | 59,1 % | 89,2 % | 95 % |
| falsche Person (Bilder) | 7,8 % | 0,5 % | 26,6 % | 1,1 % | |
| falsche Person ohne Hinweis (Bilder) | 135 | 4 | 98 | 4 | 0 |
| Personenwechsel | 56 | 6 | 26 | 7 | |
| keine Pose (Bilder) | 15,9 % | 4,8 % | 14,4 % | 9,8 % | |
| Beinfehler Median / 90 % (% Körperhöhe) | 3,3 / 16,6 | 1,3 / 4,8 | 9,4 / 23,2 | 1,3 / 4,2 | |
| Links/Rechts-Tausch | 5,0 % | 1,3 % | 4,9 % | 0,0 % | |
| Rechenzeit gesamt (Apple M2) | 113 s | 179 s | 39 s | 62 s | |

**Ziel noch nicht erreicht.** Stark verfehlt: `kazan_start` und `enugu_100b`, beide mit langer Verdeckung.

### Entwicklung
| Clip | richtige Person vorher → nachher | falsche Person | Beinfehler Median (90 %) in % Körperhöhe |
| --- | --- | --- | --- |
| enugu_100b | 0,0 → **36,4 %** | 39,7 → 0,0 % | – (–) → 1,4 (2,9) |
| enugu_100g | 6,6 → **96,7 %** | 18,9 → 3,3 % | 3,3 (15,1) → 1,2 (4,7) |
| enugu_200g | 17,9 → **94,8 %** | 31,3 → 3,0 % | 3,2 (19,3) → 1,1 (4,2) |
| plos_seite | 81,2 → **100,0 %** | 4,3 → 0,0 % | 5,2 (22,4) → 1,0 (3,7) |
| enugu_200b | 87,5 → **98,1 %** | 9,6 → 0,0 % | 3,2 (20,2) → 1,2 (4,9) |
| kurve_zeitlupe | 99,7 → **100,0 %** | 0,2 → 0,0 % | 3,2 (17,7) → 1,5 (5,8) |
| plos_hinten | 100,0 → **100,0 %** | 0,0 → 0,0 % | 2,5 (8,6) → 1,1 (3,2) |
| zugwiderstand | 100,0 → **100,0 %** | 0,0 → 0,0 % | 2,4 (12,6) → 1,8 (8,9) |

### Prüfset
| Clip | richtige Person vorher → nachher | falsche Person | Beinfehler Median (90 %) in % Körperhöhe |
| --- | --- | --- | --- |
| kazan_gerade | 8,3 → **88,4 %** | 81,0 → 2,5 % | 5,0 (38,4) → 1,9 (7,3) |
| kazan_start | 27,3 → **40,9 %** | 0,0 → 2,3 % | 30,5 (48,6) → 1,5 (5,6) |
| strasse_gruppe | 93,3 → **100,0 %** | 0,0 → 0,0 % | 1,1 (2,6) → 0,7 (2,0) |
| strasse_einzeln | 100,0 → **100,0 %** | 0,0 → 0,0 % | 1,2 (3,5) → 0,9 (2,1) |

### Grenzen der Messung
- 12 Clips aus 6 Quellen, Prüfset nur 4 Clips aus 2 Quellen. Ein einzelner Clip verschiebt das Mittel um bis zu 25 Punkte.
- Die Pose-Referenz kommt von RTMPose-x, die App nutzt jetzt RTMPose-s. Der Beinfehler ist dadurch zu günstig. Punkte, bei denen ViTPose-L um mehr als 6 % widerspricht, zählen nicht. Direkt gegen ViTPose-L liegt RTMPose-s im Median bei 1,7 bis 2,0 % (90 %: 4,6 bis 17,9 %).
- Bilder mit Verdeckung sind als unsicher ausgenommen. In `enugu_200g`, Bild 68 bis 71, lag auch die Referenz auf dem falschen Läufer. Aufgefallen nur beim Ansehen des Vergleichsvideos.
- Kontakte: weiterhin **nicht** gemessen, es fehlt Material ab 120 fps mit belegter Zeitbasis.
- IMG_6246 liegt nicht vor und wurde nicht neu gemessen.

### Ursachenanalyse (Ausschnitt genau um die Referenzperson, vier Gruppen-Clips)
| Verfahren | richtige Person | Beine unter 5 % Fehler |
| --- | --- | --- |
| EfficientDet-Lite0, nur Suche | 92 bis 100 % | |
| MediaPipe Pose, bester Ausschnitt | 26 bis 89 % | 15 bis 43 % |
| MediaPipe Pose, Nachbarn ausgeblendet | 63 bis 88 % | 26 bis 49 % |
| RTMPose-s | 100 % | 91 bis 100 % |

### Verworfen
- MediaPipe im Einzelbild- statt Video-Modus: Gruppen-Clips im Mittel 28 → 22 %.

## IMG_6246: Basiswerte vor dem Umbau (Commit 4ef1f35, Stand nach Schritt 1)

Video IMG_6246: hochkant 1080×1920, 60 fps, 6,5 s, Kamera schwenkt mit. Zwei Läufer mit schwarzen Shirts (A schwarze Hose, B graue Hose), dahinter eine Frau (W). Angetippt jeweils bei 3,5 s. Echte App-Pipeline im Headless-Chrome (CPU), MediaPipe Full.

| Messgröße | Ziel A | Ziel B |
| --- | --- | --- |
| Bilder mit Pose | 383 von 389 | 115 von 389 |
| davon richtige Person | 171 (44 %) | 16 (4 %) |
| falsche Person | 151 Bilder | 61 Bilder |
| nicht entscheidbar (Überdeckung) | 61 | 38 |
| Identitätswechsel | 10 | 7 |
| längster Ausfall | 33 ms | 2583 ms |
| Fußspitze: Sprünge > 15 cm/Bild relativ zur Hüfte | 14,7 % | 25,3 % |
| Bodenkontakte erkannt | 2 | 7 (Kontaktzeit-Median 42 ms, unplausibel) |
| Laufzeit (CPU) | 702 s | 996 s |

Verlauf für Ziel A (je 0,1 s, `-` = keine Pose):
`???BBBBBBBBBBBBBBBBBB?WAAA????AAAAAWB-?BBB?BBBBAAAAAAAAAAAAAAAAAA`
Bis 2,0 s wird B verfolgt, kurz die Frau, ab 3,6 s wieder B, erst ab 4,7 s A.

Verlauf für Ziel B:
`-------------------B-?WAAA????AAAAABBW?--------------------------`
Nur am Antipp-Bild auf B, sonst A oder die Frau, ab 3,8 s verloren.

Weitere Befunde:
- MediaPipe findet im Vollbild (1080×1920) bis 2,5 s gar keine Person und danach immer nur eine, obwohl zwei bis drei zu sehen sind. Der Personendetektor ist für kleine Personen im Hochkantbild zu grob. Ein Vollbild-Tracker aller Personen (Schritt 3) braucht deshalb eine Suche in Kacheln oder einen anderen Detektor.
- Kontaktzeiten gegen manuelle Referenz sind noch nicht gemessen (Referenz fehlt).

Nachrechnen: `node tests/run-analysis.mjs tests/data/IMG_6246_A.base.diag.json tests/data/IMG_6246.ref.json --target A`
