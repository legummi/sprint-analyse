"""Sitzt das Skelett der App auf der richtigen Person? Trikotfarbe im Rumpf des Skeletts gegen die eigenen sicheren Bilder nahe dem Antippen.
  python tests/tools/trikot_pruefen.py ERGEBNISORDNER CLIPORDNER ID …"""
import json, os, sys, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from farbe_pruefen import viereck
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'clips'); A, B = [], []
def rumpf(lab, f, W, H):
    p = np.array([[f[k][0] * W, f[k][1] * H, f[k][2] if len(f[k]) > 2 else 1] for k in (11, 12, 23, 24)]); 
    if p[:, 2].min() < .35: return None
    s, u = p[:2, :2].copy(), p[2:, :2].copy(); h = np.hypot(*(s.mean(0) - u.mean(0))); b = .32 * h
    if h < 8: return None
    for a in (s, u):
        if np.hypot(*(a[0] - a[1])) < b: c = a.mean(0); a[0] = c - [b / 2, 0]; a[1] = c + [b / 2, 0]
    q = viereck(lab, [s[0], s[1], u[1], u[0]]); return None if q is None else np.median(q, 0)
for cid in sys.argv[3:]:
    d = json.load(open(f'{sys.argv[1]}/{cid}.diag.json')); r = json.load(open(f'{R}/{cid}.ref.json')); W, H = r['W'], r['H']; cap = cv2.VideoCapture(f'{sys.argv[2]}/{cid}.mp4'); M = {}
    for i in range(r['frames']):
        ok, im = cap.read()
        if i < len(d['frames']) and d['frames'][i]:
            m = rumpf(cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(float), d['frames'][i], W, H)
            if m is not None: M[i] = m
    kt = round(r['tap'][0] * r['fps'] - .5); nah = sorted([i for i in M if d['states'][i] == 'aktiv'], key=lambda i: abs(i - kt))[:15]; ref = np.median([M[i] for i in nah], 0); dE = lambda m: float(np.sqrt((.3 * (m[0] - ref[0])) ** 2 + (m[1] - ref[1]) ** 2 + (m[2] - ref[2]) ** 2))
    # wie in der App: vom Antippen aus nach vorn und hinten, Ansichten sammeln, nächste Ansicht zählt
    nd = lambda a, b: float(np.sqrt((.3 * (a[0] - b[0])) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)); An = [M[i] for i in nah[:1]]; NN = {}
    for folge in ([i for i in sorted(M) if i >= kt], [i for i in sorted(M, reverse=True) if i < kt]):
        for i in folge:
            NN[i] = min(nd(M[i], a) for a in An)
            if d['states'][i] == 'aktiv' and (len(An) < 5 or NN[i] <= 34) and (len(An) < 5 or NN[i] > 6) and len(An) < 24: An.append(M[i])
    P = {k: {round(q[0] * r['fps'] - .5): q for q in v if len(q) > 2} for k, v in r['persons'].items()}; g, f, z, g2, f2 = [], [], '', [], []
    for i, m in M.items():
        x, y = [(d['frames'][i][23][c] + d['frames'][i][24][c]) / 2 for c in (0, 1)]; D = {k: abs(L[i][1] - x) * W + abs(L[i][2] - y) * H for k, L in P.items() if i in L}
        if r['box'][i] and D and not any(a <= i <= b for a, b in r['unsicher']): (g if min(D, key=D.get) == 'Z' else f).append(dE(m)); (g2 if min(D, key=D.get) == 'Z' else f2).append(NN[i])
        z += f'{i}{d["states"][i][0]}{dE(m):.0f} ' if d['states'][i] != 'aktiv' else ''
    A += g; B += f; print(cid, 'richtig 50/90/98/max', np.round(np.percentile(g, [50, 90, 98, 100]), 0) if g else '-', 'falsch', np.round(sorted(f), 0), '\n   nächste Ansicht: richtig', np.round(np.percentile(g2, [50, 90, 98, 100]), 0) if g2 else '-', 'falsch', np.round(sorted(f2), 0), 'Ansichten', len(An), '| unsicher NN', ' '.join(f'{i}:{NN[i]:.0f}' for i in sorted(NN) if d['states'][i] != 'aktiv')[:500], flush=True)
print('gesamt richtig 95/98/99.5 %', np.round(np.percentile(A, [95, 98, 99.5]), 0), 'falsch', len(B))
