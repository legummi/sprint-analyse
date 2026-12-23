"""KI-Referenz für einen Clip: Personen (YOLOX-x, Vollbild + Kacheln), Tracks (Kalman + Hungarian in zwei Stufen), Pose je Track (RTMPose-x Halpe26).
Optional zweites Modell (ViTPose-L, 25 Punkte mit Füßen) für die Zielperson zum Vergleich.

  python tests/tools/referenz.py MODELLORDNER AUSGABEORDNER CLIP.mp4 [CLIP.mp4 …]      -> CLIP.auto.json
  python tests/tools/referenz.py MODELLORDNER AUSGABEORDNER CLIP.mp4 --zweit 3,7       -> CLIP.vit.json für die Tracks 3 und 7

Die Referenz entsteht ohne Blick auf das Ergebnis der App. Track-IDs prüft danach ein Mensch bzw. Claude an Bildern.
"""
import glob, json, os, sys, time
import cv2, numpy as np
from scipy.optimize import linear_sum_assignment
from rtmlib import YOLOX, RTMPose

def iou(a, b):
    a, b = np.asarray(a, float).reshape(-1, 4), np.asarray(b, float).reshape(-1, 4)
    x0 = np.maximum(a[:, None, :2], b[None, :, :2]); x1 = np.minimum(a[:, None, 2:], b[None, :, 2:]); w = np.clip(x1 - x0, 0, None); i = w[..., 0] * w[..., 1]
    A = np.prod(a[:, 2:] - a[:, :2], 1); B = np.prod(b[:, 2:] - b[:, :2], 1); return i / (A[:, None] + B[None] - i + 1e-9)

def nms(b, s, thr=0.6):
    o = np.argsort(-s); keep = []
    while len(o):
        k = o[0]; keep.append(k)
        if len(o) == 1: break
        r = o[1:]; I = iou(b[k], b[r])[0]
        ix = np.prod(np.clip(np.minimum(b[k, 2:], b[r, 2:]) - np.maximum(b[k, :2], b[r, :2]), 0, None), 1) / (np.prod(b[r, 2:] - b[r, :2], 1) + 1e-9)
        o = r[(I < thr) & (ix < 0.85)]
    return np.array(keep, int)

class Finder:
    """Personen im Vollbild und in überlappenden quadratischen Kacheln (kleine Personen)."""
    def __init__(s, onnx, device): s.d = YOLOX(onnx, model_input_size=(640, 640), mode='human', score_thr=0.15, nms_thr=0.65, backend='onnxruntime', device=device) if 'mode' in YOLOX.__init__.__code__.co_varnames else YOLOX(onnx, model_input_size=(640, 640), score_thr=0.15, nms_thr=0.65, backend='onnxruntime', device=device)
    def raw(s, img):
        r = s.d(img); 
        if isinstance(r, tuple): b, sc = r[0], r[1]
        else: b, sc = r, None
        b = np.asarray(b, float).reshape(-1, b.shape[-1] if len(b) else 4)
        if sc is None: sc = b[:, 4] if b.shape[1] > 4 else np.full(len(b), 0.5)
        return b[:, :4], np.asarray(sc, float).reshape(-1)
    def __call__(s, img):
        H, W = img.shape[:2]; B, S = [], []
        def add(x0, y0, x1, y1, rand):
            b, sc = s.raw(img[y0:y1, x0:x1])
            if not len(b): return
            if rand:  # am Kachelrand abgeschnittene Personen verwerfen (außer am echten Bildrand)
                m = 4; ok = ~(((b[:, 0] < m) & (x0 > 0)) | ((b[:, 2] > x1 - x0 - m) & (x1 < W)) | ((b[:, 1] < m) & (y0 > 0)) | ((b[:, 3] > y1 - y0 - m) & (y1 < H))); b, sc = b[ok], sc[ok]
            B.append(b + [x0, y0, x0, y0]); S.append(sc)
        add(0, 0, W, H, False)
        k = min(W, H); L = max(W, H)
        if L / k > 1.2:
            m = int(np.ceil((L - k) / (0.6 * k))) + 1
            for o in np.linspace(0, L - k, m).astype(int): add(*((o, 0, o + k, H) if W > H else (0, o, W, o + k)), True)
        if not B: return np.zeros((0, 4)), np.zeros(0)
        b, sc = np.vstack(B), np.concatenate(S); q = nms(b, sc); return b[q], sc[q]

class Track:
    n = 0
    def __init__(s, b, sc, f, hist):
        Track.n += 1; s.id = Track.n; s.x = np.r_[s.z(b), 0, 0, 0, 0].astype(float); s.P = np.diag([1, 1, 1, 1, 9, 9, 1, 1]).astype(float) * (0.05 * (b[3] - b[1])) ** 2; s.last = f; s.hits = 1; s.box = b; s.hist = hist
    @staticmethod
    def z(b): return np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]], float)
    def predict(s, shift):
        F = np.eye(8); F[:4, 4:] = np.eye(4); s.x = F @ s.x; s.x[:2] += shift; q = (0.02 * s.x[3]) ** 2
        s.P = F @ s.P @ F.T + np.diag([q, q, q * 4, q, q, q, q, q]); x, y, w, h = s.x[:4]; s.pred = np.array([x - w / 2, y - h / 2, x + w / 2, y + h / 2])
    def update(s, b, sc, f, hist):
        r = (0.04 * s.x[3]) ** 2; H = np.eye(4, 8); S = H @ s.P @ H.T + np.diag([r, r, r * 6, r]); K = s.P @ H.T @ np.linalg.inv(S); s.x = s.x + K @ (s.z(b) - H @ s.x); s.P = (np.eye(8) - K @ H) @ s.P; s.last = f; s.hits += 1; s.box = b
        if hist is not None: s.hist = 0.92 * s.hist + 0.08 * hist

def farbe(img, b):
    x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0; H, W = img.shape[:2]; out = []
    for a, c in ((0.18, 0.45), (0.45, 0.68)):  # Oberkörper, Hose
        p = img[int(max(0, y0 + a * h)):int(min(H, y0 + c * h)) + 1, int(max(0, x0 + .3 * w)):int(min(W, x0 + .7 * w)) + 1]
        if p.size < 12: out.append(np.zeros(96)); continue
        q = cv2.cvtColor(p, cv2.COLOR_BGR2HSV); g = cv2.calcHist([q], [0, 1, 2], None, [8, 3, 4], [0, 180, 0, 256, 0, 256]).ravel(); out.append(g / (g.sum() + 1e-9))
    return np.concatenate(out)

def kamera(prev, g):
    """Bildverschiebung durch den Schwenk (Median des Flusses von Eckpunkten)."""
    if prev is None: return np.zeros(2)
    p = cv2.goodFeaturesToTrack(prev, 200, 0.01, 8)
    if p is None: return np.zeros(2)
    q, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p, None, winSize=(31, 31), maxLevel=4); d = (q - p)[st.ravel() == 1].reshape(-1, 2)
    return np.median(d, 0) if len(d) > 10 else np.zeros(2)

def tracke(path, finder):
    cap = cv2.VideoCapture(path); fps, W, H = cap.get(5), int(cap.get(3)), int(cap.get(4)); T, frames, shifts, prev, f = [], [], [], None, 0; Track.n = 0
    while True:
        ok, img = cap.read()
        if not ok: break
        b, sc = finder(img); ks = 480 / max(W, H); g = cv2.cvtColor(cv2.resize(img, None, fx=ks, fy=ks), cv2.COLOR_BGR2GRAY); sh = kamera(prev, g) / ks; prev = g; shifts.append([round(float(v), 2) for v in sh])
        hs = [farbe(img, q) for q in b]; T = [t for t in T if f - t.last <= fps * 1.0]
        for t in T: t.predict(sh)
        hi, lo = [i for i in range(len(b)) if sc[i] >= 0.45], [i for i in range(len(b)) if sc[i] < 0.45]; frei = list(T); out = []
        for idx, lim in ((hi, 1.0), (lo, 0.75)):
            if not idx or not frei: 
                if idx is hi: neu = list(hi)
                continue
            C = np.zeros((len(frei), len(idx)))
            for a, t in enumerate(frei):
                I = iou(t.pred, b[idx])[0]
                for c, i in enumerate(idx):
                    z = Track.z(b[i]); d = np.hypot(*(z[:2] - t.x[:2])) / t.x[3]; gr = abs(np.log(z[3] / t.x[3])); fa = 0.5 * np.abs(t.hist - hs[i]).sum() / 2; lost = f - t.last
                    C[a, c] = 0.55 * (1 - I[c]) + 0.6 * fa + 0.3 * gr + 0.2 * d if d < 0.35 + 0.03 * min(lost, 12) and gr < 0.5 else 9
            r, c = linear_sum_assignment(C); used = set()
            for a, k in zip(r, c):
                if C[a, k] < lim: i = idx[k]; frei[a].update(b[i], sc[i], f, hs[i]); out.append((frei[a].id, i)); used.add(a); 
            tr = {i for _, i in out}
            if idx is hi: neu = [i for i in hi if i not in tr]
            frei = [t for a, t in enumerate(frei) if a not in used]
        for i in (neu if hi else []): t = Track(b[i], sc[i], f, hs[i]); T.append(t); out.append((t.id, i))
        frames.append([[tid, *[round(float(v), 1) for v in b[i]], round(float(sc[i]), 2)] for tid, i in out]); f += 1
    return fps, W, H, frames, shifts

def posen(path, frames, model, welche=None):
    cap = cv2.VideoCapture(path); res = []
    for fr in frames:
        ok, img = cap.read(); out = {}
        sel = [t for t in fr if welche is None or t[0] in welche]
        if sel:
            bb = [[t[1], t[2], t[3], t[4]] for t in sel]; k, s = model(img, bboxes=bb)
            for t, kk, ss in zip(sel, k, s): out[t[0]] = [[round(float(x), 1), round(float(y), 1), round(float(c), 2)] for (x, y), c in zip(kk, ss)]
        res.append(out)
    return res

def onnx(ordner, muster): return sorted(glob.glob(os.path.join(ordner, muster, '**', '*.onnx'), recursive=True) or glob.glob(os.path.join(ordner, muster)))[0]

if __name__ == '__main__':
    md, aus = sys.argv[1:3]; dev = os.environ.get('REF_DEVICE', 'mps'); rest = sys.argv[3:]; os.makedirs(aus, exist_ok=True)
    finder = Finder(onnx(md, 'yolox_x*'), dev); pose = RTMPose(onnx(md, 'rtmpose-x*'), model_input_size=(288, 384), backend='onnxruntime', device=dev)
    for clip in rest:
        name = os.path.splitext(os.path.basename(clip))[0]; out = os.path.join(aus, name + '.auto.json')
        if os.path.exists(out): continue
        t0 = time.time(); fps, W, H, frames, sh = tracke(clip, finder); t1 = time.time()
        # Tracks unter 0,25 s sind meist Fehlerkennungen; die 14 mit der größten Fläche bekommen Posen
        n = {}; 
        for fr in frames:
            for t in fr: n.setdefault(t[0], []).append(t[4] - t[2])
        gut = sorted([k for k, v in n.items() if len(v) >= max(4, 0.25 * fps)], key=lambda k: -sum(n[k]))[:14]; frames = [[t for t in fr if t[0] in gut] for fr in frames]
        P = posen(clip, frames, pose, set(gut)); json.dump(dict(video=name, fps=fps, W=W, H=H, method='YOLOX-x (Vollbild+Kacheln) + Kalman/Hungarian + RTMPose-x Halpe26 384x288', tracks=frames, camShift=sh, pose=P), open(out, 'w'))
        print(f'{name}: {len(frames)} Bilder, Tracks {[(k, len(n[k]), round(float(np.median(n[k])))) for k in gut]}, Suche {t1 - t0:.0f}s, Pose {time.time() - t1:.0f}s', flush=True)
