"""Echte App-Pipeline im Headless-Chrome laufen lassen und den Diagnose-Export (v2) speichern.

Aufruf:
  python3 tests/browser/run_app.py VIDEO.mp4 --fps 60 --tap 3.5 0.60 0.55 --out tests/data/lauf.diag.json [--camera pan]

Das Video muss H.264 sein (Chrome unter Linux spielt kein HEVC):
  ffmpeg -i IMG.mov -an -c:v libx264 -crf 16 -pix_fmt yuv420p -r 60 IMG.mp4
"""
import argparse, functools, http.server, json, os, sys, threading, time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

def serve(port, root=ROOT):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Quiet, directory=root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--out', required=True)
    ap.add_argument('--fps', type=float, required=True)
    ap.add_argument('--tap', nargs=3, type=float, metavar=('T', 'X', 'Y'), help='Person antippen: Zeit in s, x und y normiert')
    ap.add_argument('--start', type=float, default=0); ap.add_argument('--end', type=float, default=None)
    ap.add_argument('--camera', default='pan', choices=['pan', 'fixed'])
    ap.add_argument('--height', type=float, default=180)
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--chrome', default='/usr/bin/google-chrome', help='Pfad zu Chrome; fehlt er, wird das Chromium von Playwright benutzt')
    ap.add_argument('--root', default=ROOT, help='Ordner der App (z. B. ein anderer Stand zum Vergleich)')
    ap.add_argument('--gpu', action='store_true', help='Grafikkarte benutzen')
    ap.add_argument('--nachtippen', type=int, default=0, help='so oft nach einem Verlust neu antippen (Stelle aus --ref, Mitte der längsten Lücke)')
    ap.add_argument('--ref', help='Referenz ID.ref.json für --nachtippen')
    a = ap.parse_args()
    serve(a.port, os.path.abspath(a.root))
    with sync_playwright() as p:
        args = ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] + (['--enable-gpu', '--ignore-gpu-blocklist'] + (['--use-angle=metal'] if sys.platform == 'darwin' else []) if a.gpu else [])
        kw = {'executable_path': a.chrome} if os.path.exists(a.chrome) else {'channel': 'chromium'}
        br = p.chromium.launch(headless=True, args=args, **kw)
        pg = br.new_page(viewport={'width': 1200, 'height': 900})
        pg.on('pageerror', lambda e: print('pageerror:', e))
        pg.goto(f'http://127.0.0.1:{a.port}/index.html')
        pg.wait_for_function('window.__sprint && window.__sprint.state')
        pg.set_input_files('#file', a.video)
        pg.wait_for_function('window.__sprint.state.duration > 0', timeout=60000)
        time.sleep(4)  # automatische Ausschnittsuche abwarten, danach überschreiben wir sie
        pg.evaluate("""([a]) => { const s = window.__sprint.state;
            s.fileFps = a.fps; const sel = document.getElementById('fps');
            if (![...sel.options].some((o) => +o.value === a.fps)) sel.add(new Option(String(a.fps), String(a.fps)));
            sel.value = String(a.fps); document.getElementById('height').value = String(a.height);
            s.camera = a.camera; s.start = a.start; s.end = a.end ?? s.duration;
            s.personPt = a.tap ? { x: a.tap[1], y: a.tap[2] } : null; s.personT = a.tap ? a.tap[0] : null; s.personPose = null; }""", [vars(a)])
        t0 = time.time()
        pg.evaluate('window.__sprint.runAnalysis().catch((e) => { window.__runErr = String(e); })')
        pg.wait_for_function('window.__runErr || (window.__sprint.state.result && !document.getElementById("s-progress").classList.contains("on"))', timeout=30 * 60 * 1000, polling=1000)
        err = pg.evaluate('window.__runErr || null')
        if err: raise SystemExit('Analyse fehlgeschlagen: ' + err)
        secs = time.time() - t0; tipps = []
        if a.nachtippen:
            ref = json.load(open(a.ref)); uns = [any(x <= i <= y for x, y in ref['unsicher']) for i in range(ref['frames'])]
            for _ in range(a.nachtippen):
                da = pg.evaluate('window.__sprint.state.frames.map((f) => !!f.lm)'); L, i = [], 0
                while i < len(da):  # Lücken, in denen die Person laut Referenz gut zu sehen ist
                    if not da[i] and ref['box'][i] and not uns[i]:
                        j = i
                        while j + 1 < len(da) and not da[j + 1] and ref['box'][j + 1] and not uns[j + 1]: j += 1
                        L.append((j - i + 1, i, j)); i = j
                    i += 1
                L = [q for q in L if q[0] >= 3 and not any(q[1] <= t <= q[2] for t in tipps)]
                if not L: break
                _, x, y = max(L); k = (x + y) // 2; b = ref['box'][k]; pg.evaluate('([k, x, y]) => { const s = window.__sprint; s.ed.frame = k; return s.neuAntippen({ x, y }); }', [k, (b[0] + b[2]) / 2, b[1] + 0.35 * (b[3] - b[1])]); tipps.append(k)
        pg.evaluate("document.getElementById('diagBtn').click()")
        data = json.loads(pg.eval_on_selector('#exportBox', 'e => e.value'))
        data['harness'] = {'video': os.path.basename(a.video), 'tap': a.tap, 'camera': a.camera, 'seconds': round(secs, 1), 'nachgetippt': tipps, 'gpu': pg.evaluate("(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return null; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'webgl2'; })()")}
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, 'w') as f: json.dump(data, f)
        print(f'fertig in {secs:.0f} s, {sum(1 for x in data["frames"] if x)} von {len(data["frames"])} Bildern mit Pose, {len(data["contacts"])} Kontakte -> {a.out}')
        br.close()

if __name__ == '__main__':
    main()
