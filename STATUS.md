# Stand der Überarbeitung (Tracking, Pose, Bodenkontakte)

Zuletzt aktualisiert: 23.12.2026. Neue Session: diese Datei zuerst lesen, dann `tests/BASELINE.md` und `tests/README.md`.

## Arbeitsweise (vom Nutzer festgelegt)

- Arbeit auf Branch `tracking-v2`. Nach `main` erst nach seinem Okay. Zuletzt am 23.12.2026 auf seinen Wunsch nach `main` übernommen (Stand 13c5cef, davor live: 1cf83c2). Schritte 2 bis 5 sind freigegeben, nicht nach jedem Schritt warten.
- Oberfläche und Funktionen erhalten: Personenauswahl, Kontakt-Editor, Export, gespeicherte Läufe.
- Die ausgewählte Person nie automatisch durch eine andere ersetzen. Lieber „Tracking verloren“.
- Bei Unsicherheit warnen statt raten. Schätzungen nie als Messung beschriften.
- Je Änderung eine Sache, alle Entwicklungsclips messen, nur behalten wenn es hilft. Prüfset nur am Ende eines Schritts. Keine Sonderregeln für einzelne Videos.
- Antworten auf Deutsch, knapp und konkret.

## Fahrplan

| # | Schritt | Status |
| --- | --- | --- |
| 0 | Clips, KI-Referenz, Messung, Basiswerte | erste 12 Clips **fertig**, Ziel 40 bis 60 |
| 1 | Personensuche | **fertig**: EfficientDet-Lite0 im Ausschnitt, bei Verlust ganzes Bild in Kacheln |
| 2 | Verfolgung mehrerer Personen | **fertig, Ziel verfehlt**: Prüfset 82 % statt 95 % |
| 3 | Pose | Modell gewechselt (RTMPose-s). Offen: Ausreißer, Fußgeometrie, Links/Rechts |
| 4 | Bodenkontakte: Zustandsmaschine parallel zur alten Erkennung | offen, **blockiert**: kein Referenzmaterial ab 120 fps |
| 5 | Kennwerte als Schätzung beschriften | offen |

## Aufbau (neu)

- `personen.js`: Personensuche, Farbbild je Person, Pose je Kasten, Kameraschwenk. Gibt 33 Punkte im MediaPipe-Format aus, die Auswertung in `analysis7.js` ist unverändert.
- `tracker.js`: Spuren, Zuordnung, Zustände aktiv/unsicher/verloren, Wiederaufnahme. Ohne Browser testbar.
- `app27.js`: `detectFramesNeu()` verbindet beides. Der alte Weg über MediaPipe läuft nur noch mit selbst geladenem Modell oder wenn die neuen Modelle nicht laden.
- `ort/`, `models/LIZENZEN.md`: Laufzeit und Lizenzen. Einmaliger Download etwa 45 MB (vorher 25).

## Bekannte Schwächen

- Lange Verdeckung (`enugu_100b`, `kazan_start`): Person bleibt danach oft verloren. Gewollt vorsichtig, aber es fehlt ein „neu antippen“ für den Rest des Videos.
- Einzelne Bilder liegen direkt vor einer Verdeckung noch ohne Hinweis auf der verdeckenden Person (4 Bilder je Set).
- Gleiche Kleidung im Kreuzen ist kaum getestet.
- Die Bewertung zeigt auch bei nur einem ausgewerteten Schritt „Sauberer Lauf“. Das ist irreführend (alt, noch nicht geändert).
- Auf dem iPhone noch nicht getestet. Dafür misst `index.html#selbsttest` jetzt das Tempo je Bild.
- Das MediaPipe-Paket versucht, einen Aufruf an `odml.pa.googleapis.com/v1/log` zu senden. Das Paket ist unverändert, Inhalt des Aufrufs nicht untersucht. Vor `main` klären, weil die App „läuft komplett im Browser“ verspricht.

## Nächste Schritte

1. Weitere Clips, Rohvideos liegen schon bereit: 400 m Hürden (`kanto_400h_*`: Start etwa 87 bis 94 s, Zielgerade etwa 136 bis 149 s), Laufband-Sprints `plos_laufband_s005` bis `s010`, Hindernislauf und 400 m `gps_*`, Marathon hochkant `berlin23_hoch`, seitlich `berlin22_*`.
2. „Neu antippen“ nach einem Verlust, dann Pose-Nachbearbeitung.
3. Kontakte, sobald Material da ist. Prüfseite für etwa 20 Kontakte des Nutzers noch nicht gebaut.
4. Linkliste mit YouTube-Videos noch nicht begonnen.

## Daten und Rechner

- Mac des Nutzers (M2), Ordner `~/Projekte/sprint-daten`: `videos/roh`, `videos/clips`, `ergebnisse/ref` (volle KI-Referenz), `ergebnisse/<lauf>`, `vergleich` (Vergleichsvideos), `repo` (Klon), `app_basis` (alter Stand). Schreibende Befehle dort hat er am 23.12.2026 für diesen Ordner freigegeben.
- Messen: `sh skripte/mess.sh NAME VERGLEICHSLAUF` im Datenordner, etwa 4 Minuten für das Entwicklungsset. Die Verbindung zum Mac bricht nach 115 s ab, Längeres über `skripte/bg.py` starten.

## Datensätze

| Datensatz | Ergebnis |
| --- | --- |
| BioCV (Uni Bath) | 200 fps mit Kraftmessplatten, auch Laufen. **Beste Quelle für Kontakte.** Nur auf Antrag beim Research Data Service |
| AthletePose3D | Laufvideos laut Paper mit 120 fps. Nur nichtkommerzielle Forschung, Herunterladen gilt als Zustimmung: Entscheidung des Nutzers |
| AthleticsPose | veröffentlicht keine Videos |
| VideoRun2D | kein Download gefunden, müsste man anfragen |
| SportsMOT | noch nicht geprüft |
| Pexels | weist automatischen Zugriff ab |
| Pixabay | noch nicht geprüft |

## Offene Fragen an den Nutzer

- [ ] BioCV beantragen, AthletePose3D-Bedingungen annehmen oder ablehnen
- [ ] Tempo auf dem iPhone messen
- [ ] IMG_6246 im Datenordner ablegen; welcher Läufer ist er, A oder B?
