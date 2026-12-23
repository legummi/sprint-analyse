// Verfolgung ohne Browser abspielen: aufgezeichnete Personenfunde (tests/browser/funde.py) durch tracker.js schicken und mit der Referenz vergleichen.
//   node tests/spur.mjs FUNDEORDNER [ID …] [--verlauf] [--tracker DATEI]
import { readFileSync, readdirSync } from 'node:fs'; import { dirname, join, resolve } from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const HIER = dirname(fileURLToPath(import.meta.url)), A = process.argv.slice(2), opt = (k) => { const i = A.indexOf(k); return i < 0 ? null : A.splice(i, 2)[1]; };
const tf = opt('--tracker') || join(HIER, '..', 'tracker.js'), verlauf = A.includes('--verlauf'), [dir, ...ids] = A.filter((x) => x !== '--verlauf');
const { Verfolger, iou } = await import(pathToFileURL(resolve(tf)).href);
const ueber = (a, b) => { const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]); return w > 0 && h > 0 ? w * h / Math.min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) : 0; };
// Start: der Fund im Antippbild, der am besten zur Referenz passt (die Suche beim Aufzeichnen traf teils noch das vorige Videobild)
export function abspielen(D, zb) {
  const { W, H, fps, kT, bilder } = D, start = bilder[kT].funde.reduce((m, q) => (!m || iou(q.box, zb) > iou(m.box, zb) ? q : m), null) || D.start, n = bilder.length, out = new Array(n).fill(null);
  for (const d of [1, -1]) {
    const V = new Verfolger(fps, W, H), Z = V.setzeZiel(start.box, 0, start.farbe); for (const q of bilder[kT].funde) if (q.score >= 0.4 && !(ueber(q.box, start.box) > 0.5)) V.neu(q.box, 0, q.farbe); if (d === 1) out[kT] = { zustand: 'aktiv', box: start.box };
    for (let k = kT + d, f = 1; k >= 0 && k < n; k += d, f++) {
      const fehlt = f - 1 - Z.f, s = bilder[k][d === 1 ? 'vor' : 'zur'] || [0, 0]; let F = [];
      if (fehlt < 3 * fps || f % 10 < 5) { F = bilder[k].funde; if (fehlt <= 2) { const kl = Math.min(W, H), a = Math.min(Math.max(2.6 * Z.h, 0.25 * kl) * (1 + 0.1 * Math.min(fehlt, 12)), 1.4 * kl), x = Z.x + Z.v[0] + s[0], y = Z.y + Z.v[1] + s[1], bw = Math.min(a, W), bh = Math.min(a, H), x0 = Math.max(0, Math.min(W - bw, x - bw / 2)), y0 = Math.max(0, Math.min(H - bh, y - bh / 2));
        F = F.filter((q) => q.box[0] >= x0 - 2 && q.box[1] >= y0 - 2 && q.box[2] <= x0 + bw + 2 && q.box[3] <= y0 + bh + 2); } }
      out[k] = V.schritt(F.map((q) => ({ ...q })), f, s); if (!out[k].box && V.kandidaten) out[k].kandidaten = V.kandidaten;
    }
  }
  return out;
}
const S = { richtig: 0, falsch: 0, aus: 0, phantom: 0, unbemerkt: 0, mittel: [] };
for (const fn of readdirSync(dir).filter((x) => x.endsWith('.funde.json')).sort()) {
  const id = fn.replace('.funde.json', ''); if (ids.length && !ids.includes(id)) continue;
  const D = JSON.parse(readFileSync(join(dir, fn))), R = JSON.parse(readFileSync(join(HIER, 'data', 'clips', id + '.ref.json'))), b0 = R.box[D.kT], out = abspielen(D, [b0[0] * D.W, b0[1] * D.H, b0[2] * D.W, b0[3] * D.H]); let v = '', c = { r: 0, f: 0, a: 0, p: 0, u: 0 };
  for (let i = 0; i < R.frames; i++) {
    const o = out[i], b = R.box[i]; if ((R.unsicher || []).some(([x, y]) => i >= x && i <= y)) { v += '~'; continue; }
    if (!b) { if (o && o.box) { c.p++; if (o.zustand === 'aktiv') c.u++; v += 'p'; } else v += '.'; continue; }
    if (!o || !o.box) { c.a++; v += '-'; continue; } const q = [b[0] * D.W, b[1] * D.H, b[2] * D.W, b[3] * D.H], h = q[3] - q[1], ok = iou(q, o.box) > 0.3 || Math.hypot((q[0] + q[2] - o.box[0] - o.box[2]) / 2, (q[1] + q[3] - o.box[1] - o.box[3]) / 2) < 0.2 * h;
    if (ok) { c.r++; v += '#'; } else { c.f++; if (o.zustand === 'aktiv') c.u++; v += 'x'; }
  }
  const g = c.r + c.f + c.a; S.richtig += c.r; S.falsch += c.f; S.aus += c.a; S.phantom += c.p; S.unbemerkt += c.u; S.mittel.push(100 * c.r / g);
  console.log(id.padEnd(20), `richtig ${(100 * c.r / g).toFixed(1).padStart(5)} %  falsch ${String(c.f).padStart(3)}  Ausfall ${String(c.a).padStart(3)}  Phantom ${String(c.p).padStart(3)}  unbemerkt ${String(c.u).padStart(3)}` + (verlauf ? '\n' + v : ''));
}
console.log('GESAMT'.padEnd(20), `Mittel ${(S.mittel.reduce((a, b) => a + b, 0) / S.mittel.length).toFixed(1)} %  falsch ${S.falsch}  Ausfall ${S.aus}  Phantom ${S.phantom}  unbemerkt ${S.unbemerkt}`);
