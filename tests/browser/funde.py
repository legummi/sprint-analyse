"""Alle Personenfunde je Bild aufzeichnen (Kasten, Sicherheit, Farbe, Kameraschwenk), damit sich tracker.js ohne Browser abspielen lässt (tests/spur.mjs).
Gesucht wird wie in der App: Ausschnitt um die Zielperson laut Referenz (sonst letzte Lage) plus ganzes Bild in Kacheln.
  python tests/browser/funde.py CLIPORDNER AUSORDNER ID … [--gpu]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run_app import serve, ROOT
from playwright.sync_api import sync_playwright
JS = """async ([fps, n, tap, box]) => {
  const S = window.__sprint, P = await import('./personen.js'), erk = await P.ladeErkenner(), st = S.state, W = st.W, H = st.H, v = document.querySelector('video'), R = (a) => a.map((x) => +x.toFixed(1)); let vid = null;
  for (const e of document.querySelectorAll('video')) if (e.videoWidth) { vid = e; break; }
  const t = (k) => Math.min(st.duration - 0.001, (k + 0.5) / fps), kT = Math.round(tap[0] * fps - 0.5); await S.seekTo(t(kT)); const start = S.personAnStelle(erk, { x: tap[1], y: tap[2] }), farbe0 = start && erk.farbe(vid, start.box);
  const mk = (f) => Array.from(f, (x) => +x.toFixed(4)), aus = { W, H, fps, kT, start: start && { box: R(start.box), score: start.score, farbe: mk(farbe0) }, bilder: new Array(n).fill(null) };
  for (const dir of [1, -1]) { const sw = new P.Schwenk(); let letzte = start.box, lk = [start.box]; await S.seekTo(t(kT)); sw.messe(vid, W, H, lk);
    for (let k = kT; k >= 0 && k < n; k += dir) { await S.seekTo(t(k)); const s = k === kT ? [0, 0] : sw.messe(vid, W, H, lk), b = box[k] ? [box[k][0] * W, box[k][1] * H, box[k][2] * W, box[k][3] * H] : letzte; letzte = b;
      const h = b[3] - b[1], kl = Math.min(W, H), a = Math.min(Math.max(2.6 * h, 0.25 * kl), 1.4 * kl), bw = Math.min(a, W), bh = Math.min(a, H), x = (b[0] + b[2]) / 2, y = (b[1] + b[3]) / 2, reg = [Math.max(0, Math.min(W - bw, x - bw / 2)), Math.max(0, Math.min(H - bh, y - bh / 2)), bw, bh];
      const nah = P.doppelteWeg(erk.suche(vid, W, H, reg, 448).filter((q) => !q.rand)), L = P.doppelteWeg(nah.concat(erk.sucheUeberall(vid, W, H))); lk = L.map((q) => q.box);
      const e = L.map((q) => ({ box: R(q.box), score: +q.score.toFixed(3), farbe: mk(erk.farbe(vid, q.box)), nah: nah.includes(q) ? 1 : 0 })); if (dir === 1 || k !== kT) { aus.bilder[k] = { funde: e, vor: null, zur: null }; } aus.bilder[k][dir === 1 ? 'vor' : 'zur'] = R(s); } }
  return aus; }"""
def main():
    a = [x for x in sys.argv[1:] if x != '--gpu']; clips, aus, ids = a[0], a[1], a[2:]; os.makedirs(aus, exist_ok=True); serve(8791, ROOT)
    with sync_playwright() as p:
        args = ['--mute-audio'] + (['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=metal'] if '--gpu' in sys.argv else []); br = p.chromium.launch(headless=True, args=args, **({'executable_path': '/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {'channel': 'chromium'}))
        for i in ids:
            r = json.load(open(os.path.join(ROOT, 'tests', 'data', 'clips', i + '.ref.json'))); t = time.time(); pg = br.new_page(viewport={'width': 1200, 'height': 900}); pg.goto('http://127.0.0.1:8791/index.html'); pg.wait_for_function('window.__sprint && window.__sprint.state')
            pg.set_input_files('#file', os.path.join(clips, i + '.mp4')); pg.wait_for_function('window.__sprint.state.duration > 0', timeout=60000); time.sleep(4); pg.wait_for_function("!document.querySelector(\"#fsTools\") || !document.querySelector(\"#fsTools\").innerText.includes(\"Suche\")", timeout=120000); time.sleep(1); pg.set_default_timeout(1800000)
            d = pg.evaluate(JS, [r['fps'], r['frames'], r['tap'], r['box']]); json.dump(d, open(os.path.join(aus, i + '.funde.json'), 'w'), separators=(',', ':')); print(i, f'{time.time() - t:.0f} s', flush=True); pg.close()
        br.close()
main()
