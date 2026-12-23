"""Sammellauf: die App auf allen Clips aus tests/videos.csv, die eine geprüfte Referenz haben. Fertige Ergebnisse werden zwischengespeichert.

  python tests/browser/run_all.py CLIPORDNER AUSGABEORDNER [--root APPSTAND] [--set entw|pruef] [--nur ID …] [--gpu]

Zwischenspeicher: Schlüssel aus App-Dateien, Clip und Antippstelle. Geänderter Code rechnet also neu, unveränderter nicht.
Der Antipp-Punkt (tap) steht in tests/data/clips/ID.ref.json.
"""
import argparse, csv, glob, hashlib, json, os, shutil, subprocess, sys, time
HIER = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HIER, '..', '..'))
ap = argparse.ArgumentParser(); ap.add_argument('clips'); ap.add_argument('aus'); ap.add_argument('--root', default=REPO); ap.add_argument('--set'); ap.add_argument('--nur', nargs='*'); ap.add_argument('--gpu', action='store_true'); ap.add_argument('--nachtippen', type=int, default=0); a = ap.parse_args()
def sha(paths, extra=''):
    h = hashlib.sha256(extra.encode())
    for p in paths: h.update(open(p, 'rb').read())
    return h.hexdigest()[:16]
app = sorted(glob.glob(os.path.join(a.root, '*.js')) + glob.glob(os.path.join(a.root, '*.mjs')) + glob.glob(os.path.join(a.root, 'index.html')) + glob.glob(os.path.join(a.root, 'models', '*')) + glob.glob(os.path.join(a.root, 'ort', '*')))
ha = sha(app); cache = os.path.join(a.aus, '.cache'); os.makedirs(cache, exist_ok=True); print('App-Stand', ha)
for z in csv.DictReader(open(os.path.join(REPO, 'tests', 'videos.csv'), encoding='utf-8')):
    i = z['id']; ref = os.path.join(REPO, 'tests', 'data', 'clips', i + '.ref.json'); clip = os.path.join(a.clips, i + '.mp4')
    if (a.set and z['set'] != a.set) or (a.nur and i not in a.nur) or not os.path.exists(clip): continue
    if not os.path.exists(ref): print(i, 'keine Referenz, übersprungen'); continue
    r = json.load(open(ref)); tap = [str(v) for v in r['tap']]; cam = 'fixed' if z['kamera'].startswith('Stativ') else 'pan'
    ck = os.path.join(cache, sha([clip], ha + '|'.join(tap) + cam + (f'|n{a.nachtippen}' + sha([ref]) if a.nachtippen else '')) + '.json'); out = os.path.join(a.aus, i + '.diag.json')
    if not os.path.exists(ck):
        t = time.time(); q = subprocess.run([sys.executable, os.path.join(HIER, 'run_app.py'), clip, '--fps', str(r['fps']), '--tap', *tap, '--camera', cam, '--root', a.root, *(['--nachtippen', str(a.nachtippen), '--ref', ref] if a.nachtippen else []), '--out', ck + '.neu'] + (['--gpu'] if a.gpu else []), capture_output=True, text=True)
        if q.returncode: print(i, 'FEHLER', (q.stderr or q.stdout)[-400:], flush=True); continue
        os.replace(ck + '.neu', ck); print(i, q.stdout.strip().split(' ->')[0], f'({time.time() - t:.0f} s)', flush=True)
    else: print(i, 'aus Zwischenspeicher', flush=True)
    shutil.copyfile(ck, out)
