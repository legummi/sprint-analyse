"""Wie gut trennt Kleidung Personen? Vergleicht Farbmaße (Kasten wie bisher, Rumpf/Hose nach Pose) auf den Referenz-Tracks.
  python tests/tools/farbe_pruefen.py REFORDNER CLIPORDNER ID …   (im Datenordner)"""
import json, os, sys, cv2, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); PR = json.load(open(os.path.join(HIER, '..', 'data', 'clips', 'pruefung.json')))
def hist(im):  # wie personen.js farbe()
    p = cv2.resize(im, (12, 24), interpolation=cv2.INTER_AREA).astype(float); out = np.zeros(48)
    for y in range(24):
        for x in range(12):
            u, g, r = p[y, x]; mx, mn = max(r, g, u), min(r, g, u); sat = (mx - mn) / mx if mx else 0
            if mx < 50: k = 0
            elif sat < .22: k = 1 if mx < 100 else 2 if mx < 150 else 3 if mx < 205 else 4
            else:
                dl = mx - mn; hu = ((g - u) / dl + 6) % 6 if mx == r else (u - r) / dl + 2 if mx == g else (r - g) / dl + 4; k = 6 + int(hu * 1.5) * 2 + (mx > 140)
            out[(0 if y < 13 else 24) + min(23, k)] += 1 / 156 if y < 13 else 1 / 132
    return out
def viereck(lab, P, rand=0.18):  # Pixel im Viereck, etwas nach innen
    P = np.array(P, float); m = P.mean(0); P = m + (P - m) * (1 - rand); x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int) + 1; x0, y0 = max(0, x0), max(0, y0); sub = lab[y0:y1, x0:x1]
    if sub.size == 0: return None
    M = np.zeros(sub.shape[:2], np.uint8); cv2.fillConvexPoly(M, cv2.convexHull(np.round(P - [x0, y0]).astype(np.int32)), 1); q = sub[M > 0]; return q if len(q) >= 12 else None
def merkmal(lab, k):
    k = np.array(k); h = np.hypot(*(k[[5, 6], :2].mean(0) - k[[11, 12], :2].mean(0)))
    if k[[5, 6, 11, 12], 2].min() < .35 or h < 8: return None
    s, u = k[[5, 6], :2].copy(), k[[11, 12], :2].copy(); b = .32 * h
    for a in (s, u):  # von der Seite ist der Rumpf im Bild schmal: Mindestbreite
        if np.hypot(*(a[0] - a[1])) < b: c = a.mean(0); a[0] = c - [b / 2, 0]; a[1] = c + [b / 2, 0]
    T = viereck(lab, [s[0], s[1], u[1], u[0]]); kn = (k[[13, 14], :2] * .4 + u * .6); H = [viereck(lab, [u[i] + [-.12 * h, 0], u[i] + [.12 * h, 0], kn[i] + [.1 * h, 0], kn[i] + [-.1 * h, 0]]) for i in (0, 1) if k[13 + i, 2] > .3]; H = [q for q in H if q is not None]
    if T is None or not H: return None
    f = lambda q: np.concatenate([np.median(q, 0), np.percentile(q[:, 0], [20, 80])]); return np.concatenate([f(T), f(np.vstack(H))])
def dE(a, b):  # Farbton zählt mehr als Helligkeit (Schatten)
    g = np.array([.35, 1, 1, .2, .2]); d = lambda i: np.sqrt(((a[i:i + 5] - b[i:i + 5]) ** 2 * g).sum()); return .65 * d(0) + .35 * d(5)
if __name__ == '__main__':
    alle = {'kasten': ([], []), 'pose': ([], [])}
    for cid in sys.argv[3:]:
        d = json.load(open(f'{sys.argv[1]}/{cid}.auto.json')); p = PR[cid]; T, P = d['tracks'], d['pose']; cap = cv2.VideoCapture(f'{sys.argv[2]}/{cid}.mp4'); Z, A = [], []
        st = max(1, len(T) // 80); uns = p.get('unsicher', []) + p.get('poseUnsicher', []); gleich = set()
        for i in range(len(T)):
            ok, im = cap.read()
            if not ok: break
            if i % st: continue
            lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(float); z = next((t for t, a, b in p['ziel'] if a <= i <= b and any(q[0] == t for q in T[i])), None); zh = next((q[4] - q[2] for q in T[i] if q[0] == z), None)
            for q in T[i]:
                h = q[4] - q[2]; k = P[i].get(str(q[0]))
                if h < 110 or not k or any(t == q[0] for t, _, _ in p['ziel']) and q[0] != z: continue
                if q[0] == z and any(a <= i <= b for a, b in uns): continue
                x0, y0, x1, y1 = q[1:5]; w = x1 - x0; c = im[int(max(0, y0 + .18 * h)):int(y0 + .68 * h), int(max(0, x0 + .28 * w)):int(x0 + .72 * w)]
                if c.size == 0: continue
                m = merkmal(lab, k); (Z if q[0] == z else A).append((i, q[0], hist(c), m))
        if len(Z) < 6: print(cid, 'zu wenig'); continue
        tb = p['tapBild']; Z.sort(key=lambda q: abs(q[0] - tb)); R = Z[:max(4, len(Z) // 5)]; Zr = Z[len(R):]; r0 = np.mean([q[2] for q in R[:1]], 0); RM = [q[3] for q in R if q[3] is not None]
        kd = lambda q: np.abs(r0 - q[2]).sum() / 4; pd = lambda q: None if q[3] is None or not RM else float(np.median([dE(m, q[3]) for m in RM]))
        zeile = [cid]
        for name, fn in (('kasten', kd), ('pose', pd)):
            z, a = [v for v in map(fn, Zr) if v is not None], [v for v in map(fn, A) if v is not None]; alle[name][0].extend(z); alle[name][1].extend(a)
            auc = np.mean([[x < y for y in a] for x in z]) if z and a else float('nan'); zeile.append(f'{name}: AUC {auc:.3f}  Ziel 50/90/98 % {np.round(np.percentile(z, [50, 90, 98]), 2)}  andere 2/10/50 % {np.round(np.percentile(a, [2, 10, 50]), 2) if a else "-"}  n {len(z)}/{len(Zr)},{len(a)}/{len(A)}')
        print('\n   '.join(zeile), flush=True)
    for n, (z, a) in alle.items(): z, a = np.array(z), np.array(a); print(n, 'gesamt', ' '.join(f'bei {q}% Ziel erkannt: Schwelle {np.percentile(z, q):.2f}, Fremde darunter {100 * (a < np.percentile(z, q)).mean():.1f} %' for q in (80, 90, 95)))
