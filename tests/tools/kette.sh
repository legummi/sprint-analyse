#!/bin/sh
# Ganze Kette für alle Clips mit Eintrag in pruefung.json: zweites Pose-Modell, Referenz abschließen, App laufen lassen.
#   sh tests/tools/kette.sh DATENORDNER APPSTAND ERGEBNISNAME      (Python aus $PY)
D=$1; APP=$2; NAME=$3; R=$(cd "$(dirname "$0")/../.." && pwd); PY=${PY:-python3}
$PY - "$R" "$D" > "$D/.cache/zweit.txt" <<'P'
import json, sys, os
R, D = sys.argv[1:3]
for c, p in json.load(open(R + '/tests/data/clips/pruefung.json', encoding='utf-8')).items():
    if os.path.exists(f'{D}/ergebnisse/ref/{c}.auto.json') and not os.path.exists(f'{D}/ergebnisse/ref/{c}.vit.json'): print(c, ','.join(str(z[0]) for z in p['ziel']))
P
while read -r c ids; do $PY "$R/tests/tools/referenz.py" "$D/modelle" "$D/ergebnisse/ref" "$D/videos/clips/$c.mp4" --zweit "$ids"; done < "$D/.cache/zweit.txt"
$PY "$R/tests/tools/referenz_fertig.py" "$D/ergebnisse/ref"
[ -n "$NAME" ] && $PY "$R/tests/browser/run_all.py" "$D/videos/clips" "$D/ergebnisse/$NAME" --root "$APP" --gpu
