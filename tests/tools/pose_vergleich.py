"""RTMPose-Größen gegen die Referenz, Ausschnitt genau um die Referenzperson (gleiche Bilder und Maße wie tests/browser/erkenner_test.py).
Achtung: Die Referenz stammt selbst von RTMPose-x. Punkte, bei denen ViTPose-L widerspricht, zählen nicht; ein Vorteil für die RTMPose-Familie bleibt trotzdem.

  python tests/tools/pose_vergleich.py CLIPORDNER MODELL.onnx BREITE HOEHE
"""
import csv, json, os, sys, time
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from referenz import Posenmodell
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); m = Posenmodell(sys.argv[2], '', (int(sys.argv[3]), int(sys.argv[4])))
for z in csv.DictReader(open(os.path.join(R, 'videos.csv'), encoding='utf-8')):
    f = os.path.join(R, 'data', 'clips', z['id'] + '.ref.json')
    if z['set'] != 'entw' or not os.path.exists(f): continue
    r = json.load(open(f)); cap = cv2.VideoCapture(os.path.join(sys.argv[1], z['id'] + '.mp4')); W, H = r['W'], r['H']; n = ok = bein = 0; ms = []
    for i in range(r['frames']):
        g, im = cap.read(); b = r['box'][i]; P = r['pose'][i]
        if i % 3 or not b or not P or any(a <= i <= e for a, e in r['unsicher']): continue
        t = time.time(); k, _ = m(im, [b[0] * W, b[1] * H, b[2] * W, b[3] * H]); ms.append(time.time() - t); h = (b[3] - b[1]) * H; J = [j for j in (5, 6, 11, 12, 13, 14, 15, 16) if P[j][2] >= .4]
        e = {j: np.hypot(k[j][0] - P[j][0] * W, k[j][1] - P[j][1] * H) / h for j in J}; n += 1; ok += bool(e) and np.median(list(e.values())) < .1; L = [e[j] for j in J if j > 12]; bein += bool(L) and np.median(L) < .05
    print(f"{z['id']:16s} richtige Person {100 * ok / n:5.1f} %   Beine < 5 % {100 * bein / n:5.1f} %   {1000 * np.median(ms):.0f} ms (CPU)", flush=True)
