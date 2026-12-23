# Messergebnisse

Gemessen mit `tests/messen.mjs` gegen die geprüfte Referenz in `tests/data/clips/`. Rohwerte je Lauf: `tests/data/laeufe/`.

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
