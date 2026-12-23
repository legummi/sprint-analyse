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
| 0 | Clips, KI-Referenz, Messung, Basiswerte | **27 Clips fertig** (17 Entwicklung, 10 Prüfset), davon 7 mit 400 m Hürden. Ziel 40 bis 60 |
| 1 | Personensuche | **fertig**: EfficientDet-Lite0 im Ausschnitt, bei Verlust ganzes Bild in Kacheln |
| 2 | Verfolgung mehrerer Personen | **wieder offen**: Neue Hürden-Clips zeigen unbemerkte Verwechslung nach Verdeckung, siehe „Nächste Schritte“ |
| 2b | „Neu antippen“ nach Verlust oder Verwechslung | **fertig** |
| 3 | Pose | RTMPose-m und angepasste Bereinigung **fertig auf dem Entwicklungsset**. Prüfset dafür noch nicht gemessen |
| 4 | Bodenkontakte: Zustandsmaschine parallel zur alten Erkennung | offen, **blockiert**: kein Referenzmaterial ab 120 fps |
| 5 | Kennwerte als Schätzung beschriften | offen |

## Aufbau (neu)

- `personen.js`: Personensuche, Farbbild je Person, Pose je Kasten, Kameraschwenk. Gibt 33 Punkte im MediaPipe-Format aus, die Auswertung bleibt in `analysis7.js`. Bilder mit Verfolgungs-Zustand bekommen dort eine schonendere Bereinigung, alte Läufe rechnen unverändert.
- `tracker.js`: Spuren, Zuordnung, Zustände aktiv/unsicher/verloren, Wiederaufnahme. Ohne Browser testbar.
- `app27.js`: `detectFramesNeu()` verbindet beides. Der alte Weg über MediaPipe läuft nur noch mit selbst geladenem Modell oder wenn die neuen Modelle nicht laden.
- `ort/`, `models/LIZENZEN.md`: Laufzeit und Lizenzen. Einmaliger Download etwa 50 MB (vorher 25). Das Pose-Modell liegt gepackt vor (`tests/tools/modell_halbieren.py`), `entpacken()` in `personen.js` baut es beim Laden zusammen.
- „Neu antippen“: `neuVerfolgen()` und `neuAntippen()` in `app27.js`, Leiste `#edTipp`. Ersetzt nie Stücke hinter einem schon selbst angetippten Bild.

## Bekannte Schwächen

- **Wichtigster Fehler:** `kanto_w1_ziel` springt nach einer Verdeckung unbemerkt auf eine andere Läuferin (166 von 300 Bildern falsch, 162 ohne Hinweis über alle Clips). `berlin_seite1` zeigt 25 Bilder lang einen fremden Läufer, obwohl die Zielperson gar nicht im Bild ist (immerhin als „unsicher“). Ursache: `wiederfinden()` in `tracker.js` verlangt nur ähnliche Farbe. War vorher kaum jemand anderes zu sehen, fehlt der Vergleich.
- Farbe allein trennt nicht genug: Bei einer Schwelle, die 80 % der Zielbilder behält, liegen noch 16 % der Fremden darunter. Farbe nur aus Rumpf und Hose nach Pose ist nicht besser (15 %).
- Lange Verdeckung (`enugu_100b`, `kanto_w2_ziel`, `kazan_start`): Person bleibt danach oft verloren. Gewollt vorsichtig, „Neu antippen“ füllt den Rest.
- Rechenzeit: RTMPose-m braucht im Browser gut das Doppelte von RTMPose-s. Auf dem M2 etwa 0,18 s je Bild. Auf dem iPhone nicht getestet, `index.html#selbsttest` misst es.
- Kontakte sind weiter nie gegen eine Referenz gemessen.

Erledigt: „Sauberer Lauf“ bei zu wenig Schritten. Der Aufruf des MediaPipe-Pakets an `odml.pa.googleapis.com` ist per Content-Security-Policy gesperrt.

## Nächste Schritte

1. Verfolgung: Wiederaufnahme zusätzlich an die mögliche Bewegung binden (Abstand zur vorhergesagten Lage in Körperhöhen je Sekunde, Kameraschwenk herausgerechnet) und nach Verlassen des Bildes über den Rand nur am selben Rand wieder zulassen. Zum schnellen Testen: `python tests/browser/funde.py` zeichnet Funde auf, `node tests/spur.mjs FUNDEORDNER --verlauf` spielt `tracker.js` damit ab. Auf dem Mac liegen schon Aufzeichnungen von fünf Clips in `ergebnisse/funde`, der Rest: `skripte/funde.sh`, je Clip ein eigener Browserstart (nach dem fünften Clip im selben Browser kam ein Fehler). Es gab eine Verbindungsunterbrechung, also zuerst nachsehen, was dort liegt.
2. Danach alle Entwicklungsclips in der App messen, dann einmal das Prüfset für Schritt 2 und 3. Alte App auf den neuen Prüfclips messen (`--root app_basis`).
3. Vergleichsvideos für die neuen Clips.
4. Kontakte, sobald Material da ist. Prüfseite für etwa 20 Kontakte des Nutzers noch nicht gebaut.
5. Vor `main` fragen.

YouTube: Kandidaten zum Anschreiben in `tests/youtube-kandidaten.md`. Nicht herunterladen, solange der Rechteinhaber es nicht erlaubt.

## Daten und Rechner

- Mac des Nutzers (M2), Ordner `~/Projekte/sprint-daten`: `videos/roh`, `videos/clips`, `ergebnisse/ref` (volle KI-Referenz), `ergebnisse/<lauf>`, `vergleich` (Vergleichsvideos), `repo` (Klon), `app_basis` (alter Stand), `wz` (zweiter Klon für Referenz und Werkzeuge; `repo` nicht aktualisieren, solange eine Messung läuft). Schreibende Befehle dort hat er am 23.12.2026 für diesen Ordner freigegeben.
- Messen: `sh skripte/mess.sh NAME VERGLEICHSLAUF` im Datenordner, etwa 15 Minuten für das Entwicklungsset (17 Clips). Die Verbindung zum Mac bricht nach 115 s ab, Längeres über `skripte/bg.py` starten.

## Datensätze

| Datensatz | Ergebnis |
| --- | --- |
| BioCV (Uni Bath) | 200 fps mit Kraftmessplatten, auch Laufen. **Beste Quelle für Kontakte.** Beantragt, Vorgang I26-0361037, Uni geschlossen bis 4.1.2027 |
| AthletePose3D | Laufvideos laut Paper mit 120 fps. Nur nichtkommerzielle Forschung, Herunterladen gilt als Zustimmung: Entscheidung des Nutzers |
| AthleticsPose | veröffentlicht keine Videos |
| VideoRun2D | kein Download gefunden, müsste man anfragen |
| SportsMOT | noch nicht geprüft |
| Pexels | weist automatischen Zugriff ab |
| Pixabay | noch nicht geprüft |

## Offene Fragen an den Nutzer

- [ ] AthletePose3D-Bedingungen annehmen oder ablehnen
- [ ] Tempo auf dem iPhone messen
- [ ] IMG_6246 im Datenordner ablegen; welcher Läufer ist er, A oder B?
