// Wie weit liegt die Zielperson nach einem Verlust von der Vorhersage entfernt, und wie nah kommen andere? Nur aus der Referenz (Entwicklungsset), ohne Video.
// Die Lücke wird simuliert: Verlust in Bild i, Vergleich g Bilder später. Abstand in Körperhöhen. Kameraschwenk = Median der Verschiebung aller anderen Personen.
//   node tests/tools/luecke_pruefen.mjs
import { readFileSync, existsSync } from 'node:fs'; const R = new URL('../data/clips/', import.meta.url);
const ids = readFileSync(new URL('../videos.csv', import.meta.url), 'utf8').split('\n').slice(1).map((l) => l.split(',')).filter((z) => z[2] === 'entw').map((z) => z[0]);
const med = (a, q = 0.5) => { const s = a.slice().sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(q * s.length))]; }, G = [4, 8, 15, 30, 45], Z = {}, A = {}, je = {};
for (const id of ids) {
  const f = new URL(id + '.ref.json', R); if (!existsSync(f)) continue; const r = JSON.parse(readFileSync(f)), { W, H, fps, frames: n } = r, P = {};
  for (const [k, L] of Object.entries(r.persons)) { P[k] = new Array(n).fill(null); for (const p of L) if (p.length > 2) P[k][Math.round(p[0] * fps - 0.5)] = [p[1] * W, p[2] * H]; }
  const uns = (i) => (r.unsicher || []).some(([a, b]) => i >= a && i <= b), andere = Object.keys(P).filter((k) => k !== 'Z'), hh = r.box.map((b) => (b ? (b[3] - b[1]) * H : null));
  const hoehe = hh.map((_, i) => { const v = hh.slice(Math.max(0, i - 10), i + 11).filter(Boolean); return v.length ? med(v, 0.8) : null; });
  for (const d of [1, -1]) {
    const s = new Array(n).fill(null).map((_, i) => { const dx = [], dy = []; for (const k of andere) { const a = P[k][i - d], b = P[k][i]; if (a && b) { dx.push(b[0] - a[0]); dy.push(b[1] - a[1]); } } return dx.length > 2 ? [med(dx), med(dy)] : [0, 0]; });
    for (let i = 0; i < n; i++) { let ok = hoehe[i]; const v = [0, 0]; for (let j = 0; j < 6 && ok; j++) { const a = P.Z[i - d * (j + 1)], b = P.Z[i - d * j]; if (!a || !b || uns(i - d * j)) { ok = false; break; } v[0] += (b[0] - a[0] - s[i - d * j][0]) / 6; v[1] += (b[1] - a[1] - s[i - d * j][1]) / 6; } if (!ok) continue;
      let x = P.Z[i][0], y = P.Z[i][1]; const w = v.slice();
      for (let g = 1; g <= 45; g++) { const k = i + d * g; if (k < 0 || k >= n) break; if (g > 3) { w[0] *= 0.9; w[1] *= 0.9; } x += w[0] + s[k][0]; y += w[1] + s[k][1]; if (!G.includes(g)) continue; const dist = (p) => Math.hypot(p[0] - x, p[1] - y) / hoehe[i];
        if (P.Z[k] && !uns(k)) { (Z[g] ??= []).push(dist(P.Z[k])); ((je[id] ??= {})[g] ??= []).push(dist(P.Z[k])); }
        for (const o of andere) if (P[o][k] && !P[o][i]) (A[g] ??= []).push(dist(P[o][k])); } }
  }
}
console.log('Lücke    Zielperson 50 / 90 / 98 / 100 %        neu aufgetauchte andere 2 / 10 / 50 %');
for (const g of G) console.log(String(g).padStart(3), 'Bilder', [0.5, 0.9, 0.98, 1].map((q) => med(Z[g], q).toFixed(2)).join(' / ').padEnd(34), [0.02, 0.1, 0.5].map((q) => med(A[g], q).toFixed(2)).join(' / '), ` n ${Z[g].length} / ${A[g].length}`);
for (const [a, b] of [[0.5, 1.5], [0.6, 2], [0.7, 2.5], [0.7, 3]]) console.log(`Grenze ${a} + ${b}·s:`, G.map((g) => { const L = a + b * g / 30; return `${g}: Ziel ${(100 * Z[g].filter((v) => v < L).length / Z[g].length).toFixed(1)} % drin, andere ${(100 * A[g].filter((v) => v < L).length / A[g].length).toFixed(1)} %`; }).join(' | '));
console.log('98 % je Clip bei 15 / 30 Bildern:', Object.entries(je).map(([k, v]) => `${k} ${v[15] ? med(v[15], 0.98).toFixed(1) : '-'}/${v[30] ? med(v[30], 0.98).toFixed(1) : '-'}`).join(', '));
