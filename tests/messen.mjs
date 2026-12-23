#!/usr/bin/env node
// Misst App-Ergebnisse (Diagnose-Export v2) gegen die geprüfte Referenz tests/data/clips/ID.ref.json.
//   node tests/messen.mjs ERGEBNISORDNER [--set entw|pruef] [--vergleich ANDERER_ORDNER] [--json aus.json]
//
// Tracking, je Bild mit sichtbarer Zielperson (ohne "unsicher"):
//   richtig  = Rumpfmitte der App näher als 0,22 Körperhöhen an der Zielperson und keine andere Person deutlich näher
//   falsch   = App zeigt eine Pose, die nicht auf der Zielperson liegt (andere Person oder Hintergrund)
//   ausfall  = App zeigt keine Pose
//   phantom  = Zielperson nicht im Bild, App zeigt trotzdem eine Pose
//   unbemerkt = falsch ohne Hinweis (Zustand der App nicht "unsicher"/"verloren")
// Pose, nur in richtigen Bildern und bei Referenzpunkten mit Sicherheit >= 0,4: Abstand in % der Körperhöhe.
//   L/R-Tausch = Beinpunkte passen vertauscht deutlich besser als unvertauscht (und liegen weit genug auseinander)
import { readFileSync, readdirSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { analyze, rotatePt } from '../analysis7.js';
const HIER = dirname(fileURLToPath(import.meta.url)), args = process.argv.slice(2), opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : null; };
const dir = args[0], set = opt('--set'), vgl = opt('--vergleich');
function csv(t) { const rows = []; let r = [], c = '', q = false; for (let i = 0; i < t.length; i++) { const ch = t[i]; if (q) { if (ch === '"') { if (t[i + 1] === '"') { c += '"'; i++; } else q = false; } else c += ch; } else if (ch === '"') q = true; else if (ch === ',') { r.push(c); c = ''; } else if (ch === '\n') { r.push(c.replace(/\r$/, '')); rows.push(r); r = []; c = ''; } else c += ch; } if (c || r.length) { r.push(c); rows.push(r); } const h = rows.shift(); const krumm = rows.filter((x) => x.length !== h.length && x.join('')); if (krumm.length) throw new Error('videos.csv: falsche Spaltenzahl bei ' + krumm.map((x) => x[0])); return rows.filter((x) => x.length === h.length).map((x) => Object.fromEntries(h.map((k, i) => [k, x[i]]))); }
const videos = csv(readFileSync(join(HIER, 'videos.csv'), 'utf8'));
const med = (a, q = 0.5) => { if (!a.length) return null; const s = a.slice().sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(q * s.length))]; };
const PAAR = { Schulter: [[11, 5], [12, 6]], Ellbogen: [[13, 7], [14, 8]], Handgelenk: [[15, 9], [16, 10]], Hüfte: [[23, 11], [24, 12]], Knie: [[25, 13], [26, 14]], Knöchel: [[27, 15], [28, 16]], Ferse: [[29, 24], [30, 25]], Fußspitze: [[31, 20], [32, 21]] };

// Bereinigte Pose, wie sie in Winkel und Kontakte eingeht (nach Seitentausch-Korrektur, Ausreißern, Glättung), zurück in Bildkoordinaten
export function bereinigt(diag) {
  const o = diag.opts, W = o.W, H = o.H; let r; try { r = analyze(diag.frames.map((lm, i) => ({ lm, zustand: diag.states ? diag.states[i] : undefined })), { ...o }); } catch (e) { return null; }
  const back = (p, i) => { let q = rotatePt(p, r.tilt, W, H, true); if (r.zoomK && Number.isFinite(r.zoomK[i])) q = [W / 2 + (q[0] - W / 2) / r.zoomK[i], H / 2 + (q[1] - H / 2) / r.zoomK[i]]; if (r.frameTilt && Number.isFinite(r.frameTilt[i])) q = rotatePt(q, r.frameTilt[i], W, H, true); return q; };
  return { r, frames: diag.frames.map((_, i) => r.smoothed.map((a) => { const q = a[i] && back(a[i], i); return q ? [q[0] / W, q[1] / H] : null; })) };
}
export function messe(diag, ref) {
  const W = ref.W, H = ref.H, n = ref.frames, fps = ref.fps, i0 = diag.i0Frame || 0;
  const pers = {}; // Person -> Bild -> [x,y] in Pixeln
  for (const [id, L] of Object.entries(ref.persons)) { pers[id] = new Map(); for (const p of L) if (p.length > 2) pers[id].set(Math.round(p[0] * fps - 0.5), [p[1] * W, p[2] * H]); }
  // Körperhöhe: gleitendes 90-%-Quantil der Kastenhöhe (gebückt oder angeschnitten zählt sonst zu klein)
  const hoehe = ref.box.map((_, i) => med(ref.box.slice(Math.max(0, i - Math.round(fps / 3)), i + Math.round(fps / 3) + 1).filter(Boolean).map((b) => (b[3] - b[1]) * H), 0.9));
  const uns = (i) => (ref.unsicher || []).some(([a, b]) => i >= a && i <= b);
  const t = { bilder: 0, richtig: 0, falsch: 0, ausfall: 0, phantom: 0, unbemerkt: 0, wechsel: 0, laengsterAusfallMs: 0, erstAbMs: null }; const err = Object.fromEntries(Object.keys(PAAR).map((k) => [k, []])); const B = bereinigt(diag), nErr = [], aErr = []; let nSoll = 0, nDa = 0, nSwapN = 0, nSwapT = 0; let swapN = 0, swapT = 0, last = null, lauf = 0; const verlauf = [];
  for (let i = 0; i < n; i++) {
    const f = diag.frames[i - i0], zust = diag.states && diag.states[i - i0]; const z = pers.Z.get(i);
    if (uns(i)) { verlauf.push('~'); continue; }
    if (!z) { if (f) { t.phantom++; verlauf.push('p'); } else verlauf.push('.'); continue; }
    t.bilder++;
    if (!f) { t.ausfall++; lauf++; t.laengsterAusfallMs = Math.max(t.laengsterAusfallMs, Math.round(lauf * 1000 / fps)); verlauf.push('-'); continue; } lauf = 0;
    const hip = [(f[23][0] + f[24][0]) / 2 * W, (f[23][1] + f[24][1]) / 2 * H], h = hoehe[i] || 1, d = (p) => Math.hypot(hip[0] - p[0], hip[1] - p[1]) / h, dz = d(z);
    let best = ['Z', dz]; for (const [id, m] of Object.entries(pers)) { const p = m.get(i); if (id !== 'Z' && p && d(p) < best[1]) best = [id, d(p)]; }
    let ok = dz < 0.22 && (best[0] === 'Z' || dz < best[1] + 0.06);
    const R = ref.pose[i];
    if (ok && best[0] !== 'Z' && R) { // knapp: über die ganze Pose entscheiden
      const e = []; for (const L of Object.values(PAAR)) for (const [a, b] of L) if (R[b][2] >= 0.4) e.push(Math.hypot((f[a][0] - R[b][0]) * W, (f[a][1] - R[b][1]) * H) / h); ok = e.length > 4 && med(e) < 0.12;
    }
    const wer = ok ? 'Z' : best[1] < 0.22 ? best[0] : 'H';
    if (last && wer !== last) t.wechsel++; last = wer;
    if (!ok) { t.falsch++; if (!zust || zust === 'aktiv') t.unbemerkt++; verlauf.push('x'); continue; }
    t.richtig++; verlauf.push('#');
    if (!R) continue;
    for (const [name, L] of Object.entries(PAAR)) for (const [a, b] of L) if (R[b][2] >= 0.4) err[name].push(Math.hypot((f[a][0] - R[b][0]) * W, (f[a][1] - R[b][1]) * H) / h * 100);
    if (B) for (const nm of ['Ellbogen', 'Handgelenk']) for (const [a, b] of PAAR[nm]) if (R[b][2] >= 0.4 && B.frames[i - i0][a]) aErr.push(Math.hypot((B.frames[i - i0][a][0] - R[b][0]) * W, (B.frames[i - i0][a][1] - R[b][1]) * H) / h * 100);
    if (B) { const nf = B.frames[i - i0]; let G = 0, V = 0, S = 0, C = 0; for (const nm of ['Knie', 'Knöchel', 'Ferse', 'Fußspitze']) { for (const [a, b] of PAAR[nm]) if (R[b][2] >= 0.4) { nSoll++; if (nf[a]) { nDa++; nErr.push(Math.hypot((nf[a][0] - R[b][0]) * W, (nf[a][1] - R[b][1]) * H) / h * 100); } }
      if (nm !== 'Knie' && nm !== 'Knöchel') continue; const [[al, bl], [ar, br]] = PAAR[nm]; if (!nf[al] || !nf[ar] || R[bl][2] < 0.4 || R[br][2] < 0.4) continue; const D = (a, b) => Math.hypot((nf[a][0] - R[b][0]) * W, (nf[a][1] - R[b][1]) * H) / h; G += D(al, bl) + D(ar, br); V += D(al, br) + D(ar, bl); S += Math.hypot((R[bl][0] - R[br][0]) * W, (R[bl][1] - R[br][1]) * H) / h; C++; } if (C && S / C > 0.08) { nSwapN++; if (V < 0.6 * G) nSwapT++; } }
    let g = 0, v = 0, sep = 0, c = 0; for (const nm of ['Knie', 'Knöchel']) { const [[al, bl], [ar, br]] = PAAR[nm]; if (R[bl][2] < 0.4 || R[br][2] < 0.4) continue; const D = (a, b) => Math.hypot((f[a][0] - R[b][0]) * W, (f[a][1] - R[b][1]) * H) / h; g += D(al, bl) + D(ar, br); v += D(al, br) + D(ar, bl); sep += Math.hypot((R[bl][0] - R[br][0]) * W, (R[bl][1] - R[br][1]) * H) / h; c++; }
    if (c && sep / c > 0.08) { swapN++; if (v < 0.6 * g) swapT++; }
  }
  const alle = Object.values(err).flat(), beine = ['Knie', 'Knöchel', 'Ferse', 'Fußspitze'].flatMap((k) => err[k]);
  return { ...t, pctRichtig: 100 * t.richtig / (t.bilder || 1), poseMed: med(alle), pose90: med(alle, 0.9), beinMed: med(beine), bein90: med(beine, 0.9), gelenke: Object.fromEntries(Object.entries(err).map(([k, v]) => [k, v.length ? [+med(v).toFixed(1), +med(v, 0.9).toFixed(1)] : null])), swapPct: swapN ? 100 * swapT / swapN : null, armGrob: aErr.length ? 100 * aErr.filter((e) => e > 10).length / aErr.length : null, arm90: med(aErr, 0.9), nMed: med(nErr), n90: med(nErr, 0.9), n98: med(nErr, 0.98), nDaPct: nSoll ? 100 * nDa / nSoll : null, nSwap: nSwapN ? 100 * nSwapT / nSwapN : null, sek: diag.harness ? diag.harness.seconds : null, verlauf: verlauf.join('') };
}
const r1 = (v) => (v == null ? '–' : v.toFixed(1));
function alles(d) { const out = []; for (const z of videos) { if (set && z.set !== set) continue; const rf = join(HIER, 'data', 'clips', z.id + '.ref.json'), df = join(d, z.id + '.diag.json'); if (!existsSync(rf) || !existsSync(df)) continue; out.push({ id: z.id, set: z.set, z, m: messe(JSON.parse(readFileSync(df)), JSON.parse(readFileSync(rf))) }); } return out; }
const summe = (L) => { const s = (k) => L.reduce((a, x) => a + (x.m[k] || 0), 0), mw = (k) => { const v = L.map((x) => x.m[k]).filter((x) => x != null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; }; return { clips: L.length, richtigMittel: mw('pctRichtig'), richtigBilder: 100 * s('richtig') / (s('bilder') || 1), falsch: 100 * s('falsch') / (s('bilder') || 1), ausfall: 100 * s('ausfall') / (s('bilder') || 1), unbemerkt: s('unbemerkt'), phantom: s('phantom'), wechsel: s('wechsel'), beinMed: mw('beinMed'), bein90: mw('bein90'), swap: mw('swapPct'), armGrob: mw('armGrob'), arm90: mw('arm90'), nMed: mw('nMed'), n90: mw('n90'), n98: mw('n98'), nDa: mw('nDaPct'), nSwap: mw('nSwap'), sek: s('sek') }; };
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const A = alles(dir), B = vgl ? Object.fromEntries(alles(vgl).map((x) => [x.id, x.m])) : null;
  console.log('| Clip | Set | Bilder | richtig % | falsch % | Ausfall % | Phantom | Wechsel | Bein-Fehler Median / 90 % (% Körperhöhe) | L/R-Tausch % | bereinigt: Bein Median / 90 % / 98 % | vorhanden % | Tausch % | s |' + (B ? ' vorher richtig % |' : '') + '\n|' + ' --- |'.repeat(B ? 15 : 14));
  for (const x of A.sort((a, b) => a.m.pctRichtig - b.m.pctRichtig)) { const m = x.m; console.log(`| ${x.id} | ${x.set} | ${m.bilder} | ${r1(m.pctRichtig)} | ${r1(100 * m.falsch / m.bilder)} | ${r1(100 * m.ausfall / m.bilder)} | ${m.phantom} | ${m.wechsel} | ${r1(m.beinMed)} / ${r1(m.bein90)} | ${r1(m.swapPct)} | ${r1(m.nMed)} / ${r1(m.n90)} / ${r1(m.n98)} | ${r1(m.nDaPct)} | ${r1(m.nSwap)} | ${r1(m.sek)} |` + (B ? ` ${B[x.id] ? r1(B[x.id].pctRichtig) : '–'} |` : '')); }
  for (const s of ['entw', 'pruef']) { const L = A.filter((x) => x.set === s); if (L.length) console.log(`\n${s}:`, JSON.stringify(summe(L), (k, v) => (typeof v === 'number' ? +v.toFixed(1) : v))); }
  if (args.includes('--verlauf')) for (const x of A) console.log('\n' + x.id + '\n' + x.m.verlauf);
  for (const sp of ['perspektive', 'kamera', 'personen']) if (args.includes('--kategorien')) { const g = {}; for (const x of A) (g[sp === 'personen' ? (+x.z[sp] > 1 ? 'mehrere' : 'einzeln') : x.z[sp]] ??= []).push(x); console.log('\n' + sp + ': ' + Object.entries(g).map(([k, L]) => `${k} ${r1(summe(L).richtigMittel)} % (${L.length})`).join(' · ')); }
  if (opt('--json')) writeFileSync(opt('--json'), JSON.stringify(A.map(({ id, set, m }) => ({ id, set, ...m })), null, 1));
}
