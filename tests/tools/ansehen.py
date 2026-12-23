"""Bögen zur Sichtprüfung der Referenz: Kästen mit Track-IDs, wahlweise nur ein Ausschnitt.

  python tests/tools/ansehen.py CLIP.mp4 REF.auto.json AUS.jpg [--n 12] [--von 0] [--bis 1e9] [--spalten 4] [--breite 480] [--track 3 (Ausschnitt mit Skelett)]
"""
import argparse, json, cv2, numpy as np
HALPE = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (11, 12), (5, 11), (6, 12), (11, 13), (13, 15), (12, 14), (14, 16), (15, 24), (15, 20), (20, 24), (16, 25), (16, 21), (21, 25)]
LINKS = {5, 7, 9, 11, 13, 15, 20, 24, 22}
def main():
    a = argparse.ArgumentParser(); a.add_argument('clip'); a.add_argument('ref'); a.add_argument('aus'); a.add_argument('--n', type=int, default=12); a.add_argument('--von', type=int, default=0); a.add_argument('--bis', type=int, default=10**9)
    a.add_argument('--spalten', type=int, default=4); a.add_argument('--breite', type=int, default=480); a.add_argument('--track', type=int); a.add_argument('--fuss', action='store_true'); a.add_argument('--ohne', action='store_true', help='ohne Skelett'); o = a.parse_args()
    d = json.load(open(o.ref)); T, P = d['tracks'], d['pose']; n = len(T); bis = min(o.bis, n - 1); idx = [i for i in np.unique(np.linspace(o.von, bis, min(o.n, bis - o.von + 1)).round().astype(int))]
    if o.track: idx = [i for i in idx if any(t[0] == o.track for t in T[i])]
    cap = cv2.VideoCapture(o.clip); K = []; want = set(idx); i = -1
    while i < max(idx):
        ok, im = cap.read(); i += 1
        if not ok: break
        if i not in want: continue
        if o.track:
            b = next(t[1:5] for t in T[i] if t[0] == o.track); h = b[3] - b[1]; p = P[i].get(str(o.track)); cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; s = h * 0.72
            if o.fuss and p: cy = b[1] + 0.8 * h; cx = (p[15][0] + p[16][0]) / 2; s = 0.38 * h
            s = max(s, 20); k = o.breite / (2 * s); M = np.array([[k, 0, o.breite / 2 - cx * k], [0, k, o.breite / 2 - cy * k]]); t = cv2.warpAffine(im, M, (o.breite, o.breite), flags=cv2.INTER_CUBIC)
            if p and not o.ohne:
                q = lambda j: (int(round(p[j][0] * k + M[0, 2])), int(round(p[j][1] * k + M[1, 2])))
                for u, v in HALPE:
                    if min(p[u][2], p[v][2]) > 0.25: cv2.line(t, q(u), q(v), (60, 90, 240) if u in LINKS else (240, 160, 40), 1 if o.fuss else 2, cv2.LINE_AA)
        else:
            k = o.breite / im.shape[1]; t = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            for tr in T[i]:
                x0, y0, x1, y1 = [int(v * k) for v in tr[1:5]]; c = tuple(int(v) for v in cv2.cvtColor(np.uint8([[[tr[0] * 47 % 180, 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]); cv2.rectangle(t, (x0, y0), (x1, y1), c, 1); cv2.putText(t, str(tr[0]), (x0, max(10, y0 - 2)), 0, .45, (0, 0, 0), 3); cv2.putText(t, str(tr[0]), (x0, max(10, y0 - 2)), 0, .45, c, 1)
        cv2.putText(t, str(i), (4, t.shape[0] - 6), 0, .5, (0, 0, 0), 3); cv2.putText(t, str(i), (4, t.shape[0] - 6), 0, .5, (0, 255, 255), 1); K.append(t)
    while len(K) % o.spalten: K.append(np.zeros_like(K[0]))
    cv2.imwrite(o.aus, np.vstack([np.hstack(K[j:j + o.spalten]) for j in range(0, len(K), o.spalten)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
main()
