// node tests/tracker.test.mjs : prüft die Verfolgung ohne Browser an künstlichen Fällen
import assert from 'node:assert'; import { Verfolger, zuordnen } from '../tracker.js';
const F = (k) => { const a = new Array(48).fill(0); a[k] = 1; a[24 + k] = 1; return a; }, K = (x, y, h = 100) => [x - 20, y - h / 2, x + 20, y + h / 2], q = (x, y, k, s = 0.8) => ({ box: K(x, y), score: s, farbe: F(k) });
assert.deepEqual(zuordnen([[1, 2], [1.1, 5]]), [1, 0]); assert.deepEqual(zuordnen([[9, 9], [1, 9]]), [-1, 0]);
{ // Kreuzen zweier Personen mit Überdeckung: kein Wechsel
  const V = new Verfolger(30); V.setzeZiel(K(100, 100), 0, F(3)); V.neu(K(300, 100), 0, F(7));
  for (let f = 1; f <= 40; f++) { const a = 100 + 5 * f, b = 300 - 5 * f, L = Math.abs(a - b) < 25 ? [q(b, 100, 7)] : [q(a, 100, 3), q(b, 100, 7)], r = V.schritt(L, f); if (r.box) assert(Math.abs((r.box[0] + r.box[2]) / 2 - a) < 5, 'falsche Person in Bild ' + f); else assert(Math.abs(a - b) < 25, 'unnötig verloren ' + f); if (f === 40) assert(r.box, 'nicht wieder aufgenommen'); } }
{ // Zielperson verlässt das Bild, eine andere bleibt: nie nachrücken
  const V = new Verfolger(30); V.setzeZiel(K(100, 100), 0, F(3)); V.neu(K(170, 100), 0, F(7)); for (let f = 1; f < 60; f++) { const r = V.schritt(f < 10 ? [q(100 - 5 * f, 100, 3), q(170 - 5 * f, 100, 7)] : [q(120, 100, 7)], f); if (f >= 10) assert.equal(r.zustand, 'verloren'); } }
{ // Kameraschwenk: große Sprünge im Bild, durch den Schwenk erklärt
  const V = new Verfolger(30); V.setzeZiel(K(100, 100), 0, F(3)); for (let f = 1; f < 20; f++) assert(V.schritt([q(100 + 45 * f, 100, 3)], f, [45, 0]).box); }
console.log('Tracker: alle Prüfungen bestanden');
