"""Mehrere Läufer je Video prüfen: weitere gut sichtbare Personen antippen und gegen die Referenz-Spuren (AUTO, nicht von Hand geprüft) vergleichen.
Nur Entwicklungsclips. Spuren der Referenz können selbst die Person wechseln: auffällige Fälle am Bild nachsehen.
  python tests/browser/mehrere.py CLIPORDNER AUTOORDNER AUSORDNER [--je 3] [--root ORDNER] [--nur ID …] [--gpu]"""
import argparse, csv, json, os, subprocess, sys
HIER = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HIER, '..', '..')
def ueber(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]); return w * h / ((a[2] - a[0]) * (a[3] - a[1])) if w > 0 and h > 0 else 0
def waehle(d, ziel, je):
    T, H, n, fps = d['tracks'], d['H'], len(d['tracks']), d['fps']; S = {}
    for i, L in enumerate(T):
        for q in L: S.setdefault(q[0], {})[i] = q[1:5]
    K = []
    for t, B in S.items():
        if t in ziel or len(B) < 1.2 * fps: continue
        h = sorted(b[3] - b[1] for b in B.values())[len(B) // 2]
        if h < 0.13 * H: continue
        frei = [i for i, b in B.items() if max([ueber(b, q[1:5]) for q in T[i] if q[0] != t] or [0]) < 0.15 and b[0] > 5 and b[2] < d['W'] - 5]
        if len(frei) < 5: continue
        m = sorted(B)[len(B) // 2]; tb = min(frei, key=lambda i: abs(i - m)); K.append((len(B) * h ** 0.5, t, tb, B))
    return sorted(K, key=lambda k: -k[0])[:je]
def werte(diag, d, t, B):
    W, H, T = d['W'], d['H'], d['tracks']; v = ''; r = f = a = 0
    for i in range(len(T)):
        lm = diag['frames'][i] if i < len(diag['frames']) else None; st = (diag.get('states') or ['aktiv'] * 9999)[i]
        if i not in B: v += '.' if not lm else 'o'; continue   # Spur hat hier keine Angabe: nicht werten
        if not lm: a += 1; v += '-'; continue
        x, y = (lm[23][0] + lm[24][0]) / 2 * W, (lm[23][1] + lm[24][1]) / 2 * H; dist = lambda q: ((x - (q[0] + q[2]) / 2) ** 2 + (y - q[1] - .53 * (q[3] - q[1])) ** 2) ** .5 / (q[3] - q[1]); z = dist(B[i])
        if z < 0.2 or z <= min([dist(q[1:5]) for q in T[i] if q[0] != t] or [9]) and z < 0.4: r += 1; v += '#'
        else: f += 1; v += 'x' if st == 'aktiv' else 'u'
    return r, f, a, v
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('clips'); ap.add_argument('auto'); ap.add_argument('aus'); ap.add_argument('--je', type=int, default=3); ap.add_argument('--root', default=REPO); ap.add_argument('--nur', nargs='*'); ap.add_argument('--gpu', action='store_true'); a = ap.parse_args(); os.makedirs(a.aus, exist_ok=True)
    pr = json.load(open(os.path.join(REPO, 'tests/data/clips/pruefung.json'))); S = [0, 0, 0]; M = []
    for z in csv.DictReader(open(os.path.join(REPO, 'tests/videos.csv'))):
        i = z['id']
        if z['set'] != 'entw' or (a.nur and i not in a.nur) or not os.path.exists(f'{a.auto}/{i}.auto.json'): continue
        d = json.load(open(f'{a.auto}/{i}.auto.json')); ziel = {t for t, _, _ in pr[i]['ziel']}
        for _, t, tb, B in waehle(d, ziel, a.je):
            b = B[tb]; tap = [(tb + .5) / d['fps'], (b[0] + b[2]) / 2 / d['W'], (b[1] + .35 * (b[3] - b[1])) / d['H']]; out = f'{a.aus}/{i}__{t}.diag.json'
            if not os.path.exists(out): subprocess.run([sys.executable, os.path.join(HIER, 'run_app.py'), f'{a.clips}/{i}.mp4', '--fps', str(d['fps']), '--tap', *map(str, tap), '--camera', 'fixed' if z['kamera'].startswith('Stativ') else 'pan', '--root', a.root, '--out', out] + (['--gpu'] if a.gpu else []), check=False, stdout=subprocess.DEVNULL)
            if not os.path.exists(out): print(i, t, 'FEHLER'); continue
            r, f, w, v = werte(json.load(open(out)), d, t, B); n = r + f + w; S = [S[0] + r, S[1] + f, S[2] + w]; M.append(100 * r / n); print(f'{i} Spur {t} (Bild {tb}): richtig {100 * r / n:.0f} %, falsch {f}, weg {w} von {n}\n{v}', flush=True)
    n = max(1, sum(S)); print(f'GESAMT {len(M)} Läufer: Mittel {sum(M) / max(1, len(M)):.1f} %, Bilder richtig {100 * S[0] / n:.1f} %, falsch {100 * S[1] / n:.1f} %, weg {100 * S[2] / n:.1f} %')
if __name__ == '__main__': main()
