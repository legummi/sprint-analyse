"""Welches Farbmaß trennt Läufer am besten? Alle Personenspuren der Referenz (AUTO) in den Entwicklungsclips: Ansichten aus einer Sekunde merken,
dann dieselbe Person zu anderer Zeit (echt) und alle anderen Personen (fremd) dagegen halten.
  python tests/tools/kleidung_vergleichen.py AUTOORDNER CLIPORDNER ID …"""
import json, os, sys, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from farbe_pruefen import viereck
def ueber(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]); return w * h / ((a[2] - a[0]) * (a[3] - a[1])) if w > 0 and h > 0 else 0
def merkmale(lab, p):
    p = np.array(p); 
    if p[[5, 6, 11, 12], 2].min() < .5: return None
    s, u = p[[5, 6], :2].copy(), p[[11, 12], :2].copy(); h = np.hypot(*(s.mean(0) - u.mean(0)))
    if h < 14: return None
    for a in (s, u):
        if np.hypot(*(a[0] - a[1])) < .32 * h: c = a.mean(0); a[0] = c - [.16 * h, 0]; a[1] = c + [.16 * h, 0]
    st = lambda t: (s[0] + t * (u[0] - s[0]), s[1] + t * (u[1] - s[1])); O = {}
    for n, a, b in (('rumpf', 0, 1), ('oben', .05, .38), ('mitte', .35, .7), ('unten', .7, 1)):
        q = viereck(lab, [st(a)[0], st(a)[1], st(b)[1], st(b)[0]]); 
        if q is None or len(q) < 6: return None
        O[n] = np.median(q, 0)
    H = []  # Hose: obere 35 % beider Oberschenkel
    for k, kn in ((0, 13), (1, 14)):
        if p[kn, 2] < .4: continue
        a, b = p[11 + k, :2], p[11 + k, :2] + .4 * (p[kn, :2] - p[11 + k, :2]); q = viereck(lab, [a - [.09 * h, 0], a + [.09 * h, 0], b + [.09 * h, 0], b - [.09 * h, 0]])
        if q is not None and len(q) > 5: H.append(q)
    if not H: return None
    O['hose'] = np.median(np.vstack(H), 0); return O
nd = lambda a, b: float(np.sqrt((.3 * (a[0] - b[0])) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))
T = ('rumpf', 'oben', 'mitte', 'unten', 'hose')
M = {'rumpf (App)': lambda d: d[0], 'oben': lambda d: d[1], 'hose': lambda d: d[4], 'max(oben,hose)': lambda d: max(d[1], d[4]), 'max(rumpf,hose)': lambda d: max(d[0], d[4]), 'wurzel(oben,hose)': lambda d: np.hypot(d[1], d[4]), 'wurzel(alle Streifen)': lambda d: np.sqrt((d[1:] ** 2).sum() / 4), 'max(alle Streifen)': lambda d: d[1:].max(), 'mittel(alle Streifen)': lambda d: d[1:].mean()}
E, F = {m: [] for m in M}, {m: [] for m in M}
for cid in sys.argv[3:]:
    d = json.load(open(f'{sys.argv[1]}/{cid}.auto.json')); W, H = d['W'], d['H']; cap = cv2.VideoCapture(f'{sys.argv[2]}/{cid}.mp4'); P = {}; fps = d['fps']
    for i, L in enumerate(d['tracks']):
        ok, im = cap.read()
        if not ok or i % 2: continue
        lab = None
        for q in L:
            if q[4] - q[2] < .1 * H or max([ueber(q[1:5], o[1:5]) for o in L if o[0] != q[0]] or [0]) > .2 or str(q[0]) not in (d['pose'][i] or {}): continue
            if lab is None: lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(float)
            m = merkmale(lab, d['pose'][i][str(q[0])])
            if m: P.setdefault(q[0], {})[i] = np.array([m[k] for k in T])
    P = {k: v for k, v in P.items() if len(v) >= 12}; e, f = {m: [] for m in M}, {m: [] for m in M}
    for t, V in P.items():
        ks = sorted(V)
        for j0 in range(0, len(ks), 8):
            G = [k for k in ks if ks[j0] <= k < ks[j0] + fps]
            if len(G) < 5: continue
            A = np.array([V[k] for k in G]); weg = lambda k: k < G[0] - .3 * fps or k > G[-1] + .3 * fps
            def ab(x, fn): D = A - x; D = np.sqrt((.3 * D[..., 0]) ** 2 + D[..., 1] ** 2 + D[..., 2] ** 2); return min(fn(r) for r in D)
            for m, fn in M.items():
                e[m] += [ab(V[k], fn) for k in ks if weg(k)][::3]
                for t2, V2 in P.items():
                    if t2 != t: f[m] += [ab(x, fn) for x in list(V2.values())[::4]]
    print(f'{cid}: {len(P)} Personen', ' | '.join(f'{m}: fremd unter 80 % der echten {100 * np.mean(np.array(f[m]) < np.percentile(e[m], 80)):.1f} %' for m in M) if e['oben'] and f['oben'] else '', flush=True)
    for m in M: E[m] += e[m]; F[m] += f[m]
for m in M:
    e, f = np.array(E[m]), np.array(F[m]); print(f'{m:24s} echt 50/80/90/98 %: {np.round(np.percentile(e, [50, 80, 90, 98]))}  fremd 1/2/5/10 %: {np.round(np.percentile(f, [1, 2, 5, 10]))}  echt gefunden bei 1 % fremd: {100 * np.mean(e < np.percentile(f, 1)):.0f} %, bei 2 %: {100 * np.mean(e < np.percentile(f, 2)):.0f} %, bei 5 %: {100 * np.mean(e < np.percentile(f, 5)):.0f} %')
