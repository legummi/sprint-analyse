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
{ // Lange Verdeckung, danach andere Größe und Lage: gleiche Kleidung wird wieder aufgenommen, fremde nicht, bei zwei gleich Gekleideten keine
  const lauf = (nach) => { const V = new Verfolger(30); V.setzeZiel(K(100, 100), 0, F(3)); V.neu(K(300, 100), 0, F(7)); let r; for (let f = 1; f < 50; f++) r = V.schritt(f < 10 ? [q(100, 100, 3), q(300, 100, 7)] : f < 30 ? [q(300, 100, 7)] : [q(300, 100, 7), ...nach], f); return r; }, g = (x, k) => ({ box: K(x, 160, 150), score: 0.8, farbe: F(k) });
  assert(lauf([g(210, 3)]).box, 'nicht wieder gefunden'); assert.equal(lauf([g(210, 3)]).zustand, 'unsicher', 'Wiederaufnahme muss unsicher bleiben'); assert.equal(lauf([g(210, 9)]).zustand, 'verloren'); assert.notEqual(lauf([g(210, 3), g(20, 3)]).zustand, 'aktiv', 'bei zwei gleich Gekleideten nie sicher');
  assert.equal(lauf([g(700, 3)]).zustand, 'verloren', 'zu weit weg für die Zeit'); }
{ // Rechts aus dem Bild gelaufen, links kommt jemand gleich Gekleidetes herein: nicht übernehmen
  const V = new Verfolger(30, 400, 300); V.setzeZiel(K(300, 100), 0, F(3)); let r; for (let f = 1; f < 90; f++) r = V.schritt(f < 12 ? [q(300 + 10 * f, 100, 3)] : f < 40 ? [] : [q(Math.min(330, 10 + 8 * (f - 40)), 100, 3)], f); assert.equal(r.zustand, 'verloren', 'am falschen Rand übernommen'); }
console.log('Tracker: alle Prüfungen bestanden');

{ // Ein klar anders Gekleideter überholt und verdeckt die Zielperson: kein Wechsel, solange sie verdeckt ist
  const V = new Verfolger(30, 800, 400); V.setzeZiel(K(300, 100), 0, F(3)); let falsch = 0; for (let f = 1; f < 40; f++) { const x = 180 + 6 * f, zu = Math.abs(x - 300) < 25, L = [q(x, 104, 9)]; if (!zu) L.push(q(300, 100, 3)); const r = V.schritt(L, f); if (r.box && Math.abs((r.box[0] + r.box[2]) / 2 - x) < 3 && Math.abs(x - 300) > 5) falsch++; }
  assert(falsch === 0, 'beim Überholen auf den anderen gesprungen: ' + falsch); }
console.log('Überholen: bestanden');

{ // Langsam hinter jemandem verschwunden: Der letzte Kasten ist nur noch halb so hoch, wiedergefunden wird trotzdem in voller Größe
  const V = new Verfolger(30, 800, 400); V.setzeZiel(K(300, 100), 0, F(3)); let r; for (let f = 1; f < 45; f++) { const h = f < 10 ? 100 : 100 - 10 * (f - 9); r = V.schritt(f < 15 ? [{ box: [280, 50, 320, 50 + h], score: 0.8, farbe: F(3) }] : f < 25 ? [] : [{ box: K(350, 100, 110), score: 0.8, farbe: F(3) }], f); }
  assert(r.box, 'nach halber Verdeckung nicht wiedergefunden'); }
console.log('Halbe Verdeckung: bestanden');
