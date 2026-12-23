"""Aus CLIP.auto.json (KI) und der Sichtprüfung (tests/data/clips/pruefung.json) die Referenz ID.ref.json erzeugen.

  python tests/tools/referenz_fertig.py REFORDNER [ID …]

pruefung.json je Clip:
  ziel      Track-IDs, die zusammen die Zielperson sind, je als [ID, von_bild, bis_bild]
  gleich    weitere Personen aus mehreren Tracks: [[8, 120], …]
  tapBild   Bild, in dem angetippt wird
  unsicher  [[von, bis], …] Bilder, in denen die Zielperson nicht sicher erkennbar ist (zählt nicht)
  poseUnsicher  [[von, bis], …] Lage stimmt, Pose nicht prüfbar
  kontakte  von Hand bestimmte Kontakte {seite, td, to, sicher} in Bildern
Format ist abwärtskompatibel zu tests/README.md (persons, contacts, target).
"""
import json, os, sys
import numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); DATEN = os.path.join(HIER, '..', 'data', 'clips'); ref = sys.argv[1]; nur = sys.argv[2:]
PR = json.load(open(os.path.join(DATEN, 'pruefung.json'), encoding='utf-8'))
for cid, p in PR.items():
    if nur and cid not in nur: continue
    f = os.path.join(ref, cid + '.auto.json')
    if not os.path.exists(f): print(cid, 'fehlt'); continue
    d = json.load(open(f)); fps, W, H, T, P = d['fps'], d['W'], d['H'], d['tracks'], d['pose']; n = len(T)
    vit = json.load(open(os.path.join(ref, cid + '.vit.json')))['pose'] if os.path.exists(os.path.join(ref, cid + '.vit.json')) else None
    name = {}
    for k, g in enumerate(p.get('gleich', [])):
        for t in g: name[t] = f'P{g[0]}'
    def ziel(i): return next((t for t, a, b in p['ziel'] if a <= i <= b and any(q[0] == t for q in T[i])), None)
    bad = lambda key, i: any(a <= i <= b for a, b in p.get(key, []))
    pers, pose, box = {}, [None] * n, [None] * n; ab, anz = 0, 0
    for i in range(n):
        z = ziel(i); zt = {t for t, a, b in p['ziel']}
        for q in T[i]:
            t = q[0]
            if t in p.get('ignorieren', []): continue
            nm = 'Z' if t == z else (f'P{t}' if t in zt else name.get(t, f'P{t}'))
            k = P[i].get(str(t))
            if k and min(k[11][2], k[12][2]) > 0.3: x, y = (k[11][0] + k[12][0]) / 2, (k[11][1] + k[12][1]) / 2
            else: x, y = (q[1] + q[3]) / 2, q[2] + 0.53 * (q[4] - q[2])
            pers.setdefault(nm, {})[i] = [round((i + 0.5) / fps, 4), round(x / W, 4), round(y / H, 4), round((q[4] - q[2]) / H, 4)]
        if z is not None:
            q = next(q for q in T[i] if q[0] == z); box[i] = [round(q[1] / W, 4), round(q[2] / H, 4), round(q[3] / W, 4), round(q[4] / H, 4)]
            k = P[i].get(str(z))
            if k:
                k = [list(v) for v in k]
                if vit:  # COCO-25 (easy_ViTPose): 15/16 Knöchel, 19-21 linker, 22-24 rechter Fuß (Großzeh, Kleinzeh, Ferse) verschoben um den Hals/Hüftpunkt
                    v = vit[i].get(str(z)); h = q[4] - q[2]
                    if v:
                        m = {5: 'LS', 6: 'RS', 7: 'LE', 8: 'RE', 9: 'LW', 10: 'RW', 11: 'LH', 12: 'RH', 13: 'LK', 14: 'RK', 15: 'LA', 16: 'RA', 20: 'LT', 21: 'RT', 24: 'LF', 25: 'RF'}; V = json.load(open(os.path.join(HIER, 'vit25.json')))
                        for j, nn in m.items():
                            w = v[V[nn]]; e = np.hypot(k[j][0] - w[0], k[j][1] - w[1]) / h; anz += 1
                            if e > 0.06: k[j][2] = min(k[j][2], 0.2); ab += 1   # Modelle widersprechen sich: niedrige Sicherheit, zählt nicht
                pose[i] = None if bad('poseUnsicher', i) else [[round(a / W, 5), round(b / H, 5), round(c, 2)] for a, b, c in k]
    # Lücken der Zielperson zwischen erstem und letztem Auftreten = verdeckt oder nicht gefunden: nicht bewerten
    da = [i for i in range(n) if box[i]]; luecken = []
    for i in range(da[0], da[-1] + 1):
        if box[i] is None:
            if luecken and luecken[-1][1] == i - 1: luecken[-1][1] = i
            else: luecken.append([i, i])
    lst = {}
    for nm, z in pers.items():
        L, last = [], None
        for i in sorted(z):
            if last is not None and i > last + 1: L.append([None])
            L.append(z[i][:3] if nm != 'Z' else z[i][:3]); last = i
        lst[nm] = L
    tb = p['tapBild']; k = P[tb][str(ziel(tb))]; tap = [round((tb + 0.5) / fps, 4), round((k[5][0] + k[6][0] + k[11][0] + k[12][0]) / 4 / W, 4), round((k[5][1] + k[6][1] + k[11][1] + k[12][1]) / 4 / H, 4)]
    out = dict(video=cid, fps=round(fps, 3), W=W, H=H, frames=n, target='Z', tap=tap, method=d['method'] + (' + ViTPose-L Vergleich' if vit else '') + ' + Sichtprüfung', persons=lst, box=box, poseFormat='halpe26 [x,y,sicherheit], unter 0,4 zählt nicht', pose=pose, unsicher=p.get('unsicher', []) + luecken, notiz=p.get('notiz', ''))
    if p.get('kontakte'): out['contacts'] = [dict(side=c['seite'], td=round(c['td'] / p.get('echteFps', fps), 5), to=round(c['to'] / p.get('echteFps', fps), 5), sicher=c.get('sicher', 'hoch')) for c in p['kontakte']]
    json.dump(out, open(os.path.join(DATEN, cid + '.ref.json'), 'w'), separators=(',', ':'))
    print(cid, n, 'Bilder, Ziel sichtbar', sum(b is not None for b in box), '| Personen', len(lst), f'| Modelle uneins {ab}/{anz}' if vit else '')
