"""Kandidaten sichten: Zeitbasis prüfen (echte Bildabstände, doppelte Bilder) und Übersichtsbögen erzeugen.

  python tests/tools/sichten.py AUSGABEORDNER VIDEO [VIDEO …]

Doppelte Bilder = mittlere Änderung zum Vorbild unter 12 % des Medians: Hinweis auf hochgerechnete Bildraten.
"""
import os, sys
import cv2, numpy as np

def analyse(path, out, tiles=16, max_frames=4000):
    cap = cv2.VideoCapture(path)
    fps, W, H = cap.get(5), int(cap.get(3)), int(cap.get(4))
    diffs, cuts, thumbs, ts, prev, n = [], [], [], [], None, 0
    while n < max_frames:
        ok, f = cap.read()
        if not ok: break
        ts.append(cap.get(cv2.CAP_PROP_POS_MSEC))
        g = cv2.cvtColor(cv2.resize(f, (160, max(2, int(160 * H / W)))), cv2.COLOR_BGR2GRAY)
        if prev is not None: diffs.append(float(cv2.absdiff(g, prev).mean()))
        prev = g; thumbs.append(cv2.resize(f, (480, int(480 * H / W))) if W >= H else cv2.resize(f, (270, int(270 * H / W))))
        if len(thumbs) > 1200: thumbs[-1] = thumbs[-1] if n % 4 == 0 else None
        n += 1
    if n < 3: return print(os.path.basename(path), 'nicht lesbar')
    d = np.array(diffs); med = np.median(d) + 1e-6
    dup = float((d < 0.12 * med).mean()); cuts = [i + 1 for i in range(len(d)) if d[i] > 25 and d[i] > 5 * med]
    dt = np.diff(ts); name = os.path.splitext(os.path.basename(path))[0]
    print(f'{name}: {W}x{H} Datei-fps {fps:.3f}, {n} Bilder, dt-Median {np.median(dt):.2f} ms (min {dt.min():.1f} max {dt.max():.1f}), doppelt {dup:.0%}, Schnitte {[f"{c / fps:.1f}s" for c in cuts][:15]}', flush=True)
    idx = np.linspace(0, n - 1, tiles).astype(int); row = []
    for i in idx:
        while thumbs[i] is None: i -= 1
        t = thumbs[i].copy(); cv2.putText(t, f'{i} / {i / fps:.2f}s', (6, 24), 0, .7, (0, 0, 0), 4); cv2.putText(t, f'{i} / {i / fps:.2f}s', (6, 24), 0, .7, (0, 255, 255), 2); row.append(t)
    c = 4 if W >= H else 8
    sheet = np.vstack([np.hstack(row[k:k + c]) for k in range(0, len(row) - len(row) % c, c)])
    cv2.imwrite(os.path.join(out, name + '.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 80])

if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for v in sys.argv[2:]:
        try: analyse(v, sys.argv[1])
        except Exception as e: print(v, 'Fehler', e)
