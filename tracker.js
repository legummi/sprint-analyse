// Verfolgen mehrerer Personen, ohne Browser testbar (tests/tracker.test.mjs).
// Jede gefundene Person bekommt eine eigene Spur. So kann ein Nachbar die Zielperson nicht übernehmen: Er gehört schon zu einer anderen Spur.
// Zustände der Zielperson: aktiv, unsicher (überdeckt oder zwei Personen passen fast gleich gut), verloren (keine Pose, nie Ersatz durch andere).

export const iou = (a, b) => { const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]); if (w <= 0 || h <= 0) return 0; const i = w * h; return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i); };
const mitte = (b) => [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], hoehe = (b) => b[3] - b[1];
// Farbabstand zweier Personen, 0 = gleich, 1 = völlig verschieden (Histogramme von Oberkörper und Hose, je auf Summe 1)
export function farbAbstand(p, q) { if (!p || !q) return 0.5; let s = 0; for (let i = 0; i < p.length; i++) s += Math.abs(p[i] - q[i]); return Math.min(1, s / 4); }

// Kleinste Gesamtkosten (ungarische Methode), Kosten >= sperre gelten als unzulässig. Ergebnis: je Zeile die Spalte oder -1
export function zuordnen(C, sperre = 9) {
  const n = C.length, m = n ? C[0].length : 0; if (!n || !m) return new Array(n).fill(-1);
  const N = Math.max(n, m), a = (i, j) => (i < n && j < m ? C[i][j] : sperre), u = new Float64Array(N + 1), v = new Float64Array(N + 1), p = new Int32Array(N + 1), way = new Int32Array(N + 1);
  for (let i = 1; i <= N; i++) {
    p[0] = i; let j0 = 0; const minv = new Float64Array(N + 1).fill(Infinity), used = new Uint8Array(N + 1);
    do { used[j0] = 1; const i0 = p[j0]; let d = Infinity, j1 = 0; for (let j = 1; j <= N; j++) if (!used[j]) { const c = a(i0 - 1, j - 1) - u[i0] - v[j]; if (c < minv[j]) { minv[j] = c; way[j] = j0; } if (minv[j] < d) { d = minv[j]; j1 = j; } }
      for (let j = 0; j <= N; j++) if (used[j]) { u[p[j]] += d; v[j] -= d; } else minv[j] -= d; j0 = j1; } while (p[j0]);
    do { const j1 = way[j0]; p[j0] = p[j1]; j0 = j1; } while (j0);
  }
  const out = new Array(n).fill(-1); for (let j = 1; j <= m; j++) if (p[j] && p[j] <= n && C[p[j] - 1][j - 1] < sperre) out[p[j] - 1] = j - 1; return out;
}

class Spur {
  constructor(id, box, f, farbe) { this.id = id; this.f = f; this.start = f; this.erst = box; this.box = box; this.farbe = farbe; this.v = [0, 0]; this.vh = 0; this.treffer = 1; const c = mitte(box); this.x = this.rx = c[0]; this.y = this.ry = c[1]; this.w = box[2] - box[0]; this.h = hoehe(box); }
  // Vorhersage: gleichförmige Bewegung plus Kameraschwenk; nach längerem Verlust klingt die Geschwindigkeit ab
  voraus(schwenk, fehlt) { const k = fehlt > 3 ? 0.9 : 1; this.v[0] *= k; this.v[1] *= k; this.vh *= k * 0.95; this.x += this.v[0] + schwenk[0]; this.y += this.v[1] + schwenk[1]; this.rx += schwenk[0]; this.ry += schwenk[1]; /* r: Lage ohne Eigenbewegung */ this.h = Math.max(8, this.h + this.vh); this.w = Math.max(4, this.w); return this.kasten(); }
  kasten() { return [this.x - this.w / 2, this.y - this.h / 2, this.x + this.w / 2, this.y + this.h / 2]; }
  nimm(box, f, farbe, lernen) {
    const c = mitte(box), h = hoehe(box), g = Math.min(this.treffer, 6) < 3 ? 0.8 : 0.55, gv = this.treffer < 3 ? 0.5 : 0.25, dx = c[0] - this.x, dy = c[1] - this.y, dh = h - this.h, dt = Math.max(1, f - this.f);
    this.x += g * dx; this.y += g * dy; this.rx = this.x; this.ry = this.y; this.h += g * dh; this.w += g * (box[2] - box[0] - this.w); this.v[0] += gv * dx / dt; this.v[1] += gv * dy / dt; this.vh += 0.12 * dh / dt;
    this.f = f; this.treffer++; this.box = box; if (farbe && lernen) this.farbe = this.farbe ? this.farbe.map((q, i) => 0.94 * q + 0.06 * farbe[i]) : farbe;
  }
}

export class Verfolger {
  constructor(fps, W = 0, H = 0) { this.fps = fps; this.W = W; this.H = H; this.neuAuf = false; this.geprueft = false; /* true: nach jedem Bild prüft die App das Trikot am Skelett, dann dürfen die groben Farbgrenzen lockerer sein */ this.spuren = []; this.n = 0; this.ziel = null; this.zielFarbe = null; this.andere = new Map(); this.zurueck = 0; this.hoehen = []; this.zugleich = new Set(); this.nurTrikot = false; /* true: nicht nach der groben Kastenfarbe wieder aufnehmen, das übernimmt die Trikotsuche der App */ }
  // Zielperson beim Antippen festlegen
  setzeZiel(box, f, farbe) { const s = this.neu(box, f, farbe); this.ziel = s; this.zielFarbe = farbe ? farbe.slice() : null; return s; }
  // Für die Prüfung danach (Trikot am Skelett): Stand vor dem Bild merken und bei falscher Person dorthin zurück. Der Kasten bekommt eine eigene Spur als „jemand anderes“.
  merken() { const Z = this.ziel, m = {}; for (const k of ['x', 'y', 'rx', 'ry', 'w', 'h', 'vh', 'f', 'box', 'treffer']) m[k] = Z[k]; m.v = Z.v.slice(); m.farbe = Z.farbe && Z.farbe.slice(); return { m, neuAuf: this.neuAuf, zurueck: this.zurueck }; }
  ablehnen(merk, box, farbe, f, schwenk = [0, 0]) {
    const Z = this.ziel; Object.assign(Z, merk.m); this.hoehen = this.hoehen.filter((q) => q[0] < f); Z.voraus(schwenk, f - Z.f); this.neuAuf = merk.neuAuf; this.zurueck = merk.zurueck;
    const s = this.neu(box, f, farbe); s.treffer = 3; if (farbe && farbAbstand(this.zielFarbe, farbe) > 0.6) this.andere.set(s.id, farbe); else s.gemischt = true; return s; // Kasten um beide: Mischfarbe nicht als fremd merken
  }
  neu(box, f, farbe) { const s = new Spur(++this.n, box, f, farbe); this.spuren.push(s); return s; }
  // Abstand zu dort, wo die verlorene Person sein kann: weitergelaufen, stehen geblieben oder, weil die Kamera mitschwenkt, an derselben Stelle im Bild
  // (nur wenn die Kamera seit dem Verlust wirklich geschwenkt hat; bei ruhender Kamera ist die Person einfach hinausgelaufen)
  imBild(s) { const Z = this.ziel, c = mitte(Z.box); return Math.hypot(Z.rx - c[0], Z.ry - c[1]) > 0.5 * this.volleHoehe() ? Math.hypot(s.x - c[0], s.y - c[1]) : Infinity; }
  ort(s) { const Z = this.ziel; return Math.min(Math.hypot(s.x - Z.x, s.y - Z.y), Math.hypot(s.x - Z.rx, s.y - Z.ry), this.imBild(s)); }
  // Ein Bild: funde = [{ box, score, farbe }] in Pixeln, schwenk = Bildverschiebung seit dem letzten Bild.  -> { zustand, box, grund }
  schritt(funde, f, schwenk = [0, 0]) {
    const Z = this.ziel, halten = Math.round(this.fps * 1.0), warWeg = Z ? f - 1 - Z.f : 0;
    this.spuren = this.spuren.filter((s) => s === Z || f - s.f <= halten);
    for (const s of this.spuren) s.pred = s.voraus(schwenk, f - s.f);
    const hoch = funde.filter((q) => q.score >= 0.4), tief = funde.filter((q) => q.score < 0.4); let frei = this.spuren.slice(), zielFund = null, abstand2 = Infinity; const belegt = new Set();
    for (const [liste, grenze] of [[hoch, 1.0], [tief, 0.75]]) {
      if (!liste.length || !frei.length) continue;
      const C = frei.map((s) => liste.map((q) => this.kosten(s, q, f))), z = zuordnen(C); const weg = new Set();
      z.forEach((j, i) => { if (j < 0 || C[i][j] >= grenze) return; const s = frei[i], q = liste[j]; weg.add(s); belegt.add(q); if (s === Z) { zielFund = q; for (let k = 0; k < liste.length; k++) if (k !== j) abstand2 = Math.min(abstand2, C[i][k] - C[i][j]); } });
      // erst nach der Zuordnung fortschreiben, damit die Kosten aller Paare auf demselben Stand beruhen
      z.forEach((j, i) => { if (j >= 0 && C[i][j] < grenze) { const s = frei[i], q = liste[j], eng = funde.some((o) => o !== q && iou(o.box, q.box) > 0.25); s.nimm(q.box, f, q.farbe, !eng); } });
      frei = frei.filter((s) => !weg.has(s));
    }
    for (const q of hoch) if (!belegt.has(q)) this.neu(q.box, f, q.farbe);
    if (!Z) return { zustand: 'verloren', box: null };
    if (zielFund && warWeg > 0.25 * this.fps) this.neuAuf = true; // länger weg gewesen: auch bei guter Übereinstimmung nur unter Vorbehalt
    if (zielFund) { this.zurueck = this.zurueck > 0 ? this.zurueck - 1 : 0; for (const s of this.spuren) if (s !== Z && s.f === f && s.treffer >= 3 && !s.gemischt) this.andere.set(s.id, s.farbe); }
    else { const r = this.wiederfinden(f); if (!r) return { zustand: 'verloren', box: null, fehlt: f - Z.f }; zielFund = r; this.zurueck = 6; this.neuAuf = true; }
    this.hoehen = this.hoehen.filter((q) => f - q[0] <= 0.5 * this.fps); this.hoehen.push([f, hoehe(zielFund.box)]);
    const ueber = Math.max(0, ...funde.filter((o) => o !== zielFund).map((o) => iou(o.box, zielFund.box))), fremd = farbAbstand(this.zielFarbe, zielFund.farbe);
    // Jemand war eben noch hier und ist jetzt nicht mehr einzeln zu sehen: Dann verdecken sich die beiden, und der Kasten kann beide enthalten
    const b = zielFund.box, verdeckt = this.spuren.some((s) => { if (s === Z || s.treffer < 3 || s.f === f || f - s.f > 0.4 * this.fps || s.h < 0.6 * Z.h) return false; const k = s.kasten(), w = Math.min(b[2], k[2]) - Math.max(b[0], k[0]), h = Math.min(b[3], k[3]) - Math.max(b[1], k[1]); return w > 0 && h > 0 && w * h > 0.5 * Math.min((b[2] - b[0]) * (b[3] - b[1]), (k[2] - k[0]) * (k[3] - k[1])); });
    const unsicher = verdeckt || this.neuAuf || this.zurueck > 0 || ueber > 0.45 || abstand2 < 0.08 || fremd > 0.62;
    return { zustand: unsicher ? 'unsicher' : 'aktiv', box: zielFund.box, farbe: zielFund.farbe, ueber, fremd, neuAuf: this.neuAuf };
  }
  // Nach einer Verdeckung: Lage und Größe sind dann oft nicht mehr vorhersagbar. Wieder aufgenommen wird nur eine Spur, die
  // (1) erst nach dem Verlust entstanden ist, also nicht gleichzeitig mit der Zielperson zu sehen war, (2) mehrere Bilder lang besteht,
  // (3) so gekleidet ist wie die Zielperson beim Antippen, und zwar klar ähnlicher als jede andere Person und als jeder zweite Kandidat.
  // (4) nicht weiter von der vorhergesagten Lage weg ist, als man sich in der Zeit bewegen kann (gemessen mit tests/tools/luecke_pruefen.mjs), und
  // (5) am selben Bildrand auftaucht, falls die Zielperson dort hinausgelaufen ist.
  // Passt mehr als eine Person, bleibt es bei "verloren". Alles nach einer solchen Wiederaufnahme gilt als "unsicher", weil Kleidung allein kein Beweis ist.
  // Größe vor dem Verlust: Wer langsam hinter jemandem verschwindet, hat zuletzt einen viel zu kleinen Kasten. Es zählt der größte der letzten halben Sekunde.
  volleHoehe() { return Math.max(this.ziel.h, ...this.hoehen.map((q) => q[1])); }
  // Wer nach Ort, Größe und Bildrand die verlorene Person sein könnte (ohne Farbe). Die App prüft diese am Trikot und ruft dann uebernehmen() auf.
  moegliche(f) {
    const Z = this.ziel, fehlt = f - Z.f; if (fehlt < 4) return []; const h = this.volleHoehe(), weit = 0.6 + 2 * fehlt / this.fps, rand = this.randPasst();
    return this.spuren.filter((s) => s !== Z && s.f === f && s.treffer >= 3 && !this.zugleich.has(s.id) && this.ort(s) / h < weit && (rand(s) || this.imBild(s) / h < weit) && Math.abs(Math.log(s.h / h)) < 0.6 + 0.5 * Math.min(1.5, fehlt / this.fps)).sort((a, b) => farbAbstand(this.zielFarbe, a.farbe) - farbAbstand(this.zielFarbe, b.farbe)).slice(0, 3);
  }
  // Kann hier überhaupt jemand vertauscht worden sein? Nur nach einer Lücke, oder wenn in der letzten Sekunde jemand direkt neben der Zielperson verschwunden ist.
  // und der Kasten jetzt mindestens so sehr nach dieser Person aussieht wie nach der Zielperson. Sonst zählt die lückenlose Spur mehr als die Farbe: Startstellung, Rücken oder Schatten sehen anders aus, sind aber dieselbe Person.
  tauschMoeglich(f, farbe) {
    const Z = this.ziel, b = Z.box; if (this.neuAuf || !b) return true; const m = 0.15 * hoehe(b);
    return this.spuren.some((s) => { if (s === Z || s.treffer < 3 || s.f === f || f - s.f > this.fps || s.h < 0.5 * Z.h) return false; if (farbe && farbAbstand(s.farbe, farbe) > Math.min(farbAbstand(Z.farbe, farbe), farbAbstand(this.zielFarbe, farbe)) + 0.1) return false; const k = s.kasten(); return k[0] < b[2] + m && k[2] > b[0] - m && k[1] < b[3] + m && k[3] > b[1] - m; });
  }
  // Die App hat die Zielperson in diesem Bild am Trikot bestätigt: Wer jetzt gleichzeitig daneben zu sehen ist, ist sicher jemand anderes.
  // Ohne Bestätigung nicht, sonst gilt nach einem kurzen Irrtum ausgerechnet die Zielperson als „jemand anderes“.
  bestaetigt(f) { const Z = this.ziel; for (const s of this.spuren) if (s !== Z && s.f === f && s.treffer >= 3 && !s.gemischt && iou(s.box, Z.box) < 0.3) this.zugleich.add(s.id); }
  naeher(b, f) { const Z = this.ziel, h = this.volleHoehe(), d = this.ort(b); return this.spuren.filter((s) => s !== Z && s !== b && s.f === f && !this.zugleich.has(s.id) && s.h > 0.25 * h && s.h < 2 * h && this.ort(s) < d); }
  uebernehmen(s, f) { const Z = this.ziel; this.spuren = this.spuren.filter((q) => q !== s); for (const k of ['x', 'y', 'rx', 'ry', 'w', 'h', 'v', 'vh', 'f', 'box', 'treffer']) Z[k] = s[k]; this.zurueck = 6; this.neuAuf = true; this.hoehen = [[f, hoehe(s.box)]]; return { zustand: 'unsicher', box: s.box, neuAuf: true }; }
  randPasst() { const Z = this.ziel, { W, H } = this; return (s) => { if (!W) return true; const b = s.erst, m = 0.5 * hoehe(b); return !(Z.x > W && b[2] < W - m) && !(Z.x < 0 && b[0] > m) && !(Z.y > H && b[3] < H - m) && !(Z.y < 0 && b[1] > m); }; }
  wiederfinden(f) {
    const Z = this.ziel, fehlt = f - Z.f; if (fehlt < 4 || !this.zielFarbe) return null;
    const weit = 0.6 + 2 * fehlt / this.fps, zh = this.volleHoehe(), rand = this.randPasst();
    const da = new Set(this.spuren.filter((s) => s.f === f).map((s) => s.id)); // wer gerade woanders zu sehen ist, kann nicht dieser Kandidat sein
    const K = this.spuren.filter((s) => s !== Z && s.f === f && s.start > Z.f && s.treffer >= 3 && !this.andere.has(s.id)).map((s) => {
      const fa = Math.min(farbAbstand(this.zielFarbe, s.farbe), farbAbstand(Z.farbe, s.farbe)), fremd = Math.min(1, ...[...this.andere].filter(([id]) => !da.has(id)).map(([, q]) => farbAbstand(q, s.farbe))), gr = Math.abs(Math.log(s.h / zh)), d = Math.hypot(s.x - Z.x, s.y - Z.y) / Math.max(s.h, zh);
      const ort = Math.min(Math.hypot(s.x - Z.x, s.y - Z.y), Math.hypot(s.x - Z.rx, s.y - Z.ry)) / zh; return { s, fa, fremd, ort, gr, rand: rand(s), k: fa + 0.12 * gr + 0.02 * Math.min(d, 8), ok: ort < weit && rand(s) && fa < (this.geprueft ? 0.55 : 0.4) && fa + 0.05 < fremd && gr < 0.6 + 0.5 * Math.min(1.5, fehlt / this.fps) };
    }).sort((a, b) => a.k - b.k), b = K[0];
    this.kandidaten = K.slice(0, 3).map((q) => [q.s.id, +q.fa.toFixed(2), +q.fremd.toFixed(2), +q.k.toFixed(2), +q.ort.toFixed(2), +weit.toFixed(2), +q.gr.toFixed(2), q.rand ? 1 : 0]); // Diagnose: Farbe, Abstand zu Fremden, Kosten, Ort und Grenze, Größe, Bildrand
    if (this.nurTrikot || !b || !b.ok || (K[1] && K[1].k - b.k < 0.08)) return null;
    this.spuren = this.spuren.filter((s) => s !== b.s); for (const k of ['x', 'y', 'rx', 'ry', 'w', 'h', 'v', 'vh', 'f', 'box', 'treffer']) Z[k] = b.s[k]; return { box: b.s.box, farbe: b.s.farbe };
  }
  kosten(s, q, f) {
    const c = mitte(q.box), h = hoehe(q.box), d = Math.hypot(c[0] - s.x, c[1] - s.y) / s.h, gr = Math.abs(Math.log(h / s.h)), fehlt = f - s.f, istZiel = s === this.ziel;
    const weit = 0.35 + 0.035 * Math.min(fehlt, 2 * this.fps / 3); if (d > weit || gr > 0.5 + 0.01 * Math.min(fehlt, 30)) return 9;
    const fa = istZiel && this.zielFarbe ? Math.min(1, 0.5 * farbAbstand(s.farbe, q.farbe) + 0.5 * farbAbstand(this.zielFarbe, q.farbe)) : farbAbstand(s.farbe, q.farbe);
    if (istZiel && this.zielFarbe) { // Überholt jemand anders Gekleidetes: Sieht der Kasten klar eher nach einer schon bekannten anderen Person aus, ist es nicht die Zielperson
      const eigen = Math.min(farbAbstand(this.zielFarbe, q.farbe), farbAbstand(s.farbe, q.farbe)); if (eigen > 0.5) for (const fr of this.andere.values()) if (farbAbstand(fr, q.farbe) + 0.3 < eigen) return 9;
    }
    if (istZiel && this.zielFarbe && fehlt > 0.25 * this.fps && farbAbstand(this.zielFarbe, q.farbe) > (this.geprueft ? 0.62 : 0.42)) return 9; // länger weg: nur die ursprüngliche Kleidung zählt
    if (istZiel && fehlt > 3 && fa > (this.geprueft ? 0.65 : 0.5)) return 9; // nach einem Verlust nur wieder aufnehmen, was auch so aussieht
    return 0.5 * (1 - iou(s.pred || s.kasten(), q.box)) + 0.75 * fa + 0.3 * gr + 0.25 * d;
  }
}
