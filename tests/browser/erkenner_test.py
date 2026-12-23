"""Ursachenanalyse ohne Tracker: Was leisten Personensuche und Pose-Modell einzeln, im Browser, auf den Entwicklungsclips?

  python tests/browser/erkenner_test.py CLIPORDNER MODELLORDNER [ID …]

Suche: Anteil der Bilder, in denen ein Kasten die Zielperson trifft (IoU >= 0,5), für Vollbild, Kacheln und Ausschnitt um die Person.
Pose:  Anteil richtiger Posen, wenn der Ausschnitt genau um die Referenzperson liegt (Obergrenze für jeden Tracker).
"""
import csv, functools, glob, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
HIER = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HIER, '..', '..')); clips, modelle, nur = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
    def translate_path(s, p):
        p = p.split('?')[0]
        for pre, d in (('/clips/', clips), ('/modelle/', modelle)):
            if p.startswith(pre): return os.path.join(d, p[len(pre):])
        return os.path.join(REPO, p.lstrip('/'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8790), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
JS = r'''async ({ id, ref, dets }) => {
  const V = await import('/vision_bundle.mjs'), fs = { wasmLoaderPath: '/wasm/vision_wasm_internal.js', wasmBinaryPath: '/wasm/vision_wasm_internal.wasm' };
  const buf = async (u) => new Uint8Array(await (await fetch(u)).arrayBuffer()); window.__m ??= {};
  const pose = window.__m.pose ??= await V.PoseLandmarker.createFromOptions(fs, { baseOptions: { modelAssetBuffer: await buf('/models/pose_model.wasm'), delegate: 'GPU' }, runningMode: 'IMAGE', numPoses: 3, minPoseDetectionConfidence: 0.3, minPosePresenceConfidence: 0.3 });
  for (const d of dets) window.__m[d] ??= await V.ObjectDetector.createFromOptions(fs, { baseOptions: { modelAssetBuffer: await buf('/modelle/' + d), delegate: 'GPU' }, runningMode: 'IMAGE', scoreThreshold: 0.2, maxResults: 40, categoryAllowlist: ['person'] });
  const v = document.createElement('video'); v.muted = true; v.src = URL.createObjectURL(await (await fetch('/clips/' + id + '.mp4')).blob()); /* als Blob: der Testserver kann nicht springen (kein Range), sonst bliebe es bei Bild 0 */ await new Promise((r) => { v.onloadeddata = r; });
  const W = ref.W, H = ref.H, c = document.createElement('canvas'), x = c.getContext('2d'), out = { n: 0 }; const T = {}, add = (k, ok, ms) => { const o = out[k] ??= { ok: 0, ms: 0 }; o.ok += ok; o.ms += ms; };
  const iou = (a, b) => { const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]); if (w <= 0 || h <= 0) return 0; const i = w * h; return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i); };
  const uns = (i) => ref.unsicher.some(([a, b]) => i >= a && i <= b);
  const crop = (x0, y0, w, h, s) => { c.width = Math.round(w * s); c.height = Math.round(h * s); x.fillStyle = '#727272'; x.fillRect(0, 0, c.width, c.height); x.drawImage(v, -x0 * s, -y0 * s, W * s, H * s); return c; };
  for (let i = 0; i < ref.frames; i += 3) {
    const b = ref.box[i]; if (!b || uns(i)) continue; out.n++; const B = [b[0] * W, b[1] * H, b[2] * W, b[3] * H];
    await new Promise((r) => { v.onseeked = r; v.currentTime = (i + 0.5) / ref.fps; }); if (Math.abs(v.currentTime - (i + 0.5) / ref.fps) > 0.02) throw new Error('Springen im Video klappt nicht');
    for (const d of dets) {
      const run = (x0, y0, w, h, s) => window.__m[d].detect(crop(x0, y0, w, h, s)).detections.map((q) => { const g = q.boundingBox; return [x0 + g.originX / s, y0 + g.originY / s, x0 + (g.originX + g.width) / s, y0 + (g.originY + g.height) / s]; });
      let t = performance.now(), L = run(0, 0, W, H, Math.min(1, 640 / Math.max(W, H))); add(d + ' voll', L.some((q) => iou(q, B) >= 0.5), performance.now() - t);
      t = performance.now(); const k = Math.min(W, H), lg = Math.max(W, H), m = Math.ceil((lg - k) / (0.6 * k)) + 1; L = []; for (let j = 0; j < m; j++) { const o = m > 1 ? (lg - k) * j / (m - 1) : 0; L.push(...(W > H ? run(o, 0, k, k, 512 / k) : run(0, o, k, k, 512 / k))); } add(d + ' kacheln', L.some((q) => iou(q, B) >= 0.5), performance.now() - t);
      t = performance.now(); const s = 2.5 * (B[3] - B[1]), cx = (B[0] + B[2]) / 2 + 0.15 * (B[3] - B[1]), cy = (B[1] + B[3]) / 2; L = run(cx - s / 2, cy - s / 2, s, s, 448 / s); add(d + ' ausschnitt', L.some((q) => iou(q, B) >= 0.5), performance.now() - t);
    }
    const R = ref.pose[i]; if (!R) continue; out.np = (out.np || 0) + 1;
    for (const f of [1.25, 1.6, 2.0, 'maske 1.6', 'maske 2.2']) { const mk = typeof f === 'string', F = mk ? +f.split(' ')[1] : f, h = B[3] - B[1], s = F * Math.max(h, B[2] - B[0]), x0 = (B[0] + B[2]) / 2 - s / 2, y0 = (B[1] + B[3]) / 2 - s / 2, sc = 512 / s, t = performance.now(), cv = crop(x0, y0, s, s, sc);
      if (mk) { const m = 0.06 * h, a = [(B[0] - m - x0) * sc, (B[1] - m - y0) * sc, (B[2] + m - x0) * sc, (B[3] + m - y0) * sc]; x.fillStyle = '#727272'; x.fillRect(0, 0, 512, a[1]); x.fillRect(0, a[3], 512, 512); x.fillRect(0, 0, a[0], 512); x.fillRect(a[2], 0, 512, 512); }
      const P = pose.detect(cv).landmarks, ms = performance.now() - t;
      let best = 9, leg = 9; for (const p of P) { const e = [], g = []; for (const [a, z] of [[11, 5], [12, 6], [23, 11], [24, 12], [25, 13], [26, 14], [27, 15], [28, 16]]) if (R[z][2] >= 0.4) { const q = Math.hypot(x0 + p[a].x * s - R[z][0] * W, y0 + p[a].y * s - R[z][1] * H) / h; e.push(q); if (a > 24) g.push(q); } const m = e.sort((a, b) => a - b)[e.length >> 1] ?? 9; if (m < best) { best = m; leg = g.sort((a, b) => a - b)[g.length >> 1] ?? 9; } }
      add('pose ×' + f + ' (richtige Person dabei)', best < 0.1, ms); add('pose ×' + f + ' (Beine < 5 %)', leg < 0.05, 0); }
  }
  return out; }'''
dets = sorted(os.path.basename(f) for f in glob.glob(os.path.join(modelle, 'efficientdet*.tflite')))
with sync_playwright() as p:
    br = p.chromium.launch(headless=True, channel='chromium', args=['--mute-audio', '--enable-gpu', '--ignore-gpu-blocklist'] + (['--use-angle=metal'] if sys.platform == 'darwin' else [])); pg = br.new_page(); pg.on('pageerror', lambda e: print('pageerror', e)); pg.goto('http://127.0.0.1:8790/tests/README.md')
    for z in csv.DictReader(open(os.path.join(REPO, 'tests', 'videos.csv'), encoding='utf-8')):
        f = os.path.join(REPO, 'tests', 'data', 'clips', z['id'] + '.ref.json')
        if z['set'] != 'entw' or (nur and z['id'] not in nur) or not os.path.exists(f): continue
        r = pg.evaluate(JS, dict(id=z['id'], ref=json.load(open(f)), dets=dets)); n = r.pop('n'); np_ = r.pop('np', 1)
        print(f"\n{z['id']} ({n} Bilder)"); [print(f"  {k:52s} {100 * v['ok'] / (np_ if k.startswith('pose') else n):5.1f} %  {v['ms'] / n:5.0f} ms") for k, v in r.items()]; sys.stdout.flush()
    br.close()
