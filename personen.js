// Personensuche (EfficientDet-Lite0 über MediaPipe) und Pose je Kasten (RTMPose-m, 26 Punkte mit Ferse und Fußspitze, über ONNX Runtime Web).
// Alles läuft lokal im Browser. Ausgabe im MediaPipe-Format mit 33 Punkten, damit Auswertung, Anzeige und Export unverändert bleiben.
const B = 192, H = 256; // Eingang des Pose-Modells
// MediaPipe-Punkt -> Halpe26-Punkt (Finger gibt es in Halpe26 nicht, dort steht das Handgelenk)
const VON = [0, 1, 1, 1, 2, 2, 2, 3, 4, 0, 0, 5, 6, 7, 8, 9, 10, 9, 10, 9, 10, 9, 10, 11, 12, 13, 14, 15, 16, 24, 25, 20, 21];
const M = [123.675, 116.28, 103.53], S = [58.395, 57.12, 57.375];
let laden = null;
export function ladeErkenner(meldung = () => {}) { if (!laden) { laden = bauen(meldung); laden.catch(() => { laden = null; }); } return laden; }
async function holen(pfad) { const r = await fetch(new URL(pfad, location.href).href); if (!r.ok) throw new Error(`${pfad} nicht gefunden (${r.status})`); return new Uint8Array(await r.arrayBuffer()); }
// Gepacktes Modell (Gewichte als float16, siehe tests/tools/modell_halbieren.py) wieder zur ONNX-Datei machen
export function entpacken(b) {
  if (b[0] !== 72 || b[1] !== 66 || b[2] !== 49 || b[3] !== 54) return b; // nicht gepackt
  const D = new DataView(b.buffer, b.byteOffset, b.byteLength), n = D.getUint32(4, true), aus = new Uint8Array(D.getUint32(8, true)), A = new DataView(aus.buffer), T = new Uint32Array(65536), f = new Float32Array(1), u = new Uint32Array(f.buffer);
  for (let i = 0; i < 65536; i++) { const e = (i >> 10) & 31, m = i & 1023; f[0] = (i & 32768 ? -1 : 1) * (e ? (1 + m / 1024) * 2 ** (e - 15) : m / 1024 * 2 ** -14); T[i] = u[0]; }
  let q = 12 + 8 * n; for (let i = 0; i < n; i++) { const o = D.getUint32(12 + 8 * i, true), c = D.getUint32(16 + 8 * i, true); for (let j = 0; j < c; j++, q += 2) A.setUint32(o + 4 * j, T[D.getUint16(q, true)], true); }
  let p = 0; for (let i = 0; i <= n; i++) { const o = i < n ? D.getUint32(12 + 8 * i, true) : aus.length; aus.set(b.subarray(q, q + o - p), p); q += o - p; if (i < n) p = o + 4 * D.getUint32(16 + 8 * i, true); }
  return aus;
}
async function bauen(meldung) {
  const [V, ort] = await Promise.all([import('./vision_bundle.mjs'), import('./ort/ort.wasm.min.mjs')]);
  ort.env.wasm.wasmPaths = new URL('ort/', location.href).href; ort.env.wasm.numThreads = globalThis.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1; ort.env.logLevel = 'error';
  const fs = { wasmLoaderPath: new URL('wasm/vision_wasm_internal.js', location.href).href, wasmBinaryPath: new URL('wasm/vision_wasm_internal.wasm', location.href).href };
  meldung('Lade Personensuche und Pose-Modell (einmalig etwa 50 MB)');
  const [det, pose] = await Promise.all([holen('models/efficientdet_lite0.tflite'), holen('models/rtmpose_m_halpe26.bin')]);
  const o = (delegate) => ({ baseOptions: { modelAssetBuffer: det.slice(), delegate }, runningMode: 'IMAGE', scoreThreshold: 0.2, maxResults: 30, categoryAllowlist: ['person'] });
  let finder; try { if (globalThis.__forceCPU) throw 0; finder = await V.ObjectDetector.createFromOptions(fs, o('GPU')); } catch { meldung('Grafikbeschleunigung nicht verfügbar, nutze CPU (langsamer)'); finder = await V.ObjectDetector.createFromOptions(fs, o('CPU')); }
  return new Erkenner(finder, await ort.InferenceSession.create(entpacken(pose), { executionProviders: ['wasm'], graphOptimizationLevel: 'all' }), ort);
}
export class Erkenner {
  constructor(finder, pose, ort) { Object.assign(this, { finder, sess: pose, ort }); this.cv = document.createElement('canvas'); this.cx = this.cv.getContext('2d'); this.pv = document.createElement('canvas'); this.pv.width = B; this.pv.height = H; this.px = this.pv.getContext('2d', { willReadFrequently: true }); this.fv = document.createElement('canvas'); this.fv.width = 12; this.fv.height = 24; this.fx = this.fv.getContext('2d', { willReadFrequently: true }); this.ein = new Float32Array(3 * B * H); }
  // Personen in einem Bildausschnitt [x0, y0, Breite, Höhe] in Pixeln
  suche(bild, W, Hh, reg, ziel = 512) {
    const [x0, y0, w, h] = reg || [0, 0, W, Hh], s = Math.min(ziel / Math.max(w, h), 3), c = this.cv; c.width = Math.max(16, Math.round(w * s)); c.height = Math.max(16, Math.round(h * s));
    this.cx.fillStyle = '#727272'; this.cx.fillRect(0, 0, c.width, c.height);
    const a = Math.max(0, x0), b = Math.max(0, y0), e = Math.min(W, x0 + w), g = Math.min(Hh, y0 + h); if (e - a < 4 || g - b < 4) return [];
    this.cx.drawImage(bild, a, b, e - a, g - b, (a - x0) * s, (b - y0) * s, (e - a) * s, (g - b) * s);
    return this.finder.detect(c).detections.map((d) => { const q = d.boundingBox, box = [x0 + q.originX / s, y0 + q.originY / s, x0 + (q.originX + q.width) / s, y0 + (q.originY + q.height) / s]; return { box: [Math.max(0, box[0]), Math.max(0, box[1]), Math.min(W, box[2]), Math.min(Hh, box[3])], score: d.categories[0].score, rand: (q.originX < 3 && x0 > 0) || (q.originY < 3 && y0 > 0) || (q.originX + q.width > c.width - 3 && x0 + w < W) || (q.originY + q.height > c.height - 3 && y0 + h < Hh) }; }).filter((q) => q.box[3] - q.box[1] > 10 && q.box[2] - q.box[0] > 3);
  }
  // Ganzes Bild in überlappenden Kacheln: findet auch kleine Personen
  sucheUeberall(bild, W, Hh) {
    const k = Math.min(W, Hh), l = Math.max(W, Hh), n = l / k > 1.15 ? Math.ceil((l - k) / (0.6 * k)) + 1 : 1; let L = this.suche(bild, W, Hh, null, 640);
    if (n > 1) for (let i = 0; i < n; i++) { const o = (l - k) * i / (n - 1); L.push(...this.suche(bild, W, Hh, W > Hh ? [o, 0, k, k] : [0, o, k, k]).filter((q) => !q.rand)); }
    return doppelteWeg(L);
  }
  // Farbbild der Person: Histogramm von Oberkörper und Hose (Farbton × Sättigung/Helligkeit), jeweils Summe 1
  farbe(bild, b) {
    const w = b[2] - b[0], h = b[3] - b[1]; this.fx.drawImage(bild, b[0] + 0.28 * w, b[1] + 0.18 * h, 0.44 * w, 0.5 * h, 0, 0, 12, 24); const d = this.fx.getImageData(0, 0, 12, 24).data, out = new Array(2 * 24).fill(0);
    for (let y = 0; y < 24; y++) for (let x = 0; x < 12; x++) { const i = (y * 12 + x) * 4, r = d[i], g = d[i + 1], u = d[i + 2], mx = Math.max(r, g, u), mn = Math.min(r, g, u), sat = mx ? (mx - mn) / mx : 0; let k;
      if (mx < 50) k = 0; else if (sat < 0.22) k = mx < 100 ? 1 : mx < 150 ? 2 : mx < 205 ? 3 : 4; else { const dl = mx - mn; let hu = mx === r ? ((g - u) / dl + 6) % 6 : mx === g ? (u - r) / dl + 2 : (r - g) / dl + 4; k = 6 + Math.floor(hu * 1.5) * 2 + (mx > 140 ? 1 : 0); }
      out[(y < 13 ? 0 : 24) + Math.min(23, k)] += y < 13 ? 1 / 156 : 1 / 132; }
    return out;
  }
  // Pose im Kasten -> 33 Punkte { x, y, visibility } normiert
  async pose(bild, W, Hh, b) {
    let bw = (b[2] - b[0]) * 1.25, bh = (b[3] - b[1]) * 1.25; if (bw > bh * B / H) bh = bw * H / B; else bw = bh * B / H; const x0 = (b[0] + b[2]) / 2 - bw / 2, y0 = (b[1] + b[3]) / 2 - bh / 2, k = bw / B;
    this.px.fillStyle = '#000'; this.px.fillRect(0, 0, B, H); const a = Math.max(0, x0), c = Math.max(0, y0), e = Math.min(W, x0 + bw), g = Math.min(Hh, y0 + bh); this.px.imageSmoothingQuality = 'high'; this.px.drawImage(bild, a, c, e - a, g - c, (a - x0) / k, (c - y0) / k, (e - a) / k, (g - c) / k);
    const d = this.px.getImageData(0, 0, B, H).data, t = this.ein, n = B * H; for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) t[j * n + i] = (d[i * 4 + j] - M[j]) / S[j];
    const r = await this.sess.run({ [this.sess.inputNames[0]]: new this.ort.Tensor('float32', t, [1, 3, H, B]) }), X = r[this.sess.outputNames[0]], Y = r[this.sess.outputNames[1]], P = [];
    const spitze = (T, j) => { const m = T.dims[2], q = T.data, o = j * m; let bi = 0, bv = -Infinity; for (let i = 0; i < m; i++) if (q[o + i] > bv) { bv = q[o + i]; bi = i; } let u = bi; if (bi > 0 && bi < m - 1) { const l = q[o + bi - 1], z = q[o + bi + 1], w = l - 2 * bv + z; if (w < 0) u += Math.max(-0.5, Math.min(0.5, 0.5 * (l - z) / w)); } return [u / 2, bv]; };
    for (let j = 0; j < 26; j++) { const [px, vx] = spitze(X, j), [py, vy] = spitze(Y, j); P.push({ x: (x0 + px * k) / W, y: (y0 + py * k) / Hh, z: 0, visibility: Math.max(0, Math.min(1, Math.min(vx, vy) * 1.25)) }); }
    return VON.map((j) => ({ ...P[j] }));
  }
}
export function doppelteWeg(L) {
  L = L.slice().sort((a, b) => b.score - a.score); const out = [];
  for (const q of L) { const A = (q.box[2] - q.box[0]) * (q.box[3] - q.box[1]); if (!out.some((o) => { const w = Math.min(o.box[2], q.box[2]) - Math.max(o.box[0], q.box[0]), h = Math.min(o.box[3], q.box[3]) - Math.max(o.box[1], q.box[1]); if (w <= 0 || h <= 0) return false; const i = w * h, B2 = (o.box[2] - o.box[0]) * (o.box[3] - o.box[1]); return i / (A + B2 - i) > 0.6 || i / A > 0.88; })) out.push(q); }
  return out;
}
// Bildverschiebung durch den Kameraschwenk: Blockvergleich zweier kleiner Graubilder, die Personen werden ausgespart
export class Schwenk {
  constructor() { this.cv = document.createElement('canvas'); this.cx = this.cv.getContext('2d', { willReadFrequently: true }); this.alt = null; this.vor = [0, 0]; }
  // Nur Punkte mit senkrechten Kanten zählen (Bahnlinien verraten nichts über seitliche Bewegung), verglichen werden Helligkeit und Kanten,
  // und Sprünge gegenüber dem vorigen Schwenk kosten extra. Gemessen gegen ORB + RANSAC auf dem großen Bild, siehe tests/BASELINE.md.
  messe(bild, W, Hh, kaesten = []) { const r = this.schaetze(bild, W, Hh, kaesten); this.vor = r || [this.vor[0] * 0.9, this.vor[1] * 0.9]; return this.vor.slice(); }
  schaetze(bild, W, Hh, kaesten) {
    const s = 160 / Math.max(W, Hh), w = Math.round(W * s), h = Math.round(Hh * s); if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; this.alt = null; }
    this.cx.drawImage(bild, 0, 0, w, h); const d = this.cx.getImageData(0, 0, w, h).data, g = new Int16Array(w * h); for (let i = 0; i < g.length; i++) g[i] = (d[i * 4] * 77 + d[i * 4 + 1] * 150 + d[i * 4 + 2] * 29) >> 8;
    const alt = this.alt; this.alt = g; if (!alt) return [0, 0];
    const pts = []; for (let y = 6; y < h - 6; y += 3) for (let x = 3; x < w - 3; x += 3) { const X = x / s, Y = y / s; if (Math.abs(alt[y * w + x + 1] - alt[y * w + x - 1]) > 12 && !kaesten.some((b) => X > b[0] && X < b[2] && Y > b[1] && Y < b[3])) pts.push(x, y); }
    if (pts.length < 60) return null; const vx = this.vor[0] * s, vy = this.vor[1] * s;
    const kost = (dx, dy) => { let c = 0, n = 0; for (let i = 0; i < pts.length; i += 2) { const x = pts[i] + dx, y = pts[i + 1] + dy; if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) continue; const a = y * w + x, b = pts[i + 1] * w + pts[i]; c += Math.min(150, 0.5 * Math.abs(g[a] - alt[b]) + 0.5 * Math.abs(g[a + 1] - g[a - 1] - alt[b + 1] + alt[b - 1]) + 0.25 * Math.abs(g[a + w] - g[a - w] - alt[b + w] + alt[b - w])); n++; } return n > pts.length / 5 ? c / n + 1.0 * Math.hypot(dx - vx, dy - vy) : 999; };
    let best = [0, 0, kost(0, 0)]; for (let dy = -6; dy <= 6; dy += 2) for (let dx = -30; dx <= 30; dx += 2) { const c = kost(dx, dy); if (c < best[2]) best = [dx, dy, c]; }
    const [bx, by] = best; for (let dy = by - 1; dy <= by + 1; dy++) for (let dx = bx - 1; dx <= bx + 1; dx++) { const c = kost(dx, dy); if (c < best[2]) best = [dx, dy, c]; }
    const l = kost(best[0] - 1, best[1]), r = kost(best[0] + 1, best[1]), q = l - 2 * best[2] + r; return [(best[0] + (q > 0 ? Math.max(-0.5, Math.min(0.5, 0.5 * (l - r) / q)) : 0)) / s, best[1] / s];
  }
}
