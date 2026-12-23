"""Vergleichsvideo: alte App | neue App | Referenz nebeneinander (nur lokal ansehen).
  python tests/tools/vergleich.py CLIPORDNER ALT_ORDNER NEU_ORDNER AUSORDNER ID [ID …]"""
import json, os, subprocess, sys
import cv2, numpy as np, imageio_ffmpeg
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'clips'); clips, alt, neu, aus = sys.argv[1:5]; os.makedirs(aus, exist_ok=True)
MP = [(11, 12), (11, 23), (12, 24), (23, 24), (11, 13), (13, 15), (12, 14), (14, 16), (23, 25), (25, 27), (27, 29), (29, 31), (27, 31), (24, 26), (26, 28), (28, 30), (30, 32), (28, 32)]; HA = [(5, 6), (5, 11), (6, 12), (11, 12), (5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (15, 24), (24, 20), (15, 20), (12, 14), (14, 16), (16, 25), (25, 21), (16, 21)]
L = {11, 13, 15, 23, 25, 27, 29, 31}; LH = {5, 7, 9, 11, 13, 15, 20, 24}
for cid in sys.argv[5:]:
    a, n, r = [json.load(open(p)) for p in (f'{alt}/{cid}.diag.json', f'{neu}/{cid}.diag.json', f'{R}/{cid}.ref.json')]; cap = cv2.VideoCapture(f'{clips}/{cid}.mp4'); W, H = r['W'], r['H']; w = 640 if W >= H else 400; h = int(w * H / W) // 2 * 2
    p = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{3 * w}x{h + 30}', '-r', str(r['fps'] / 2), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', f'{aus}/{cid}.mp4'], stdin=subprocess.PIPE)
    for i in range(r['frames']):
        ok, im = cap.read(); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); T = []
        for titel, P, E, li, z in (('Alte App', a['frames'][i] if i < len(a['frames']) else None, MP, L, None), ('Neue App', n['frames'][i] if i < len(n['frames']) else None, MP, L, (n.get('states') or [None] * 9999)[i]), ('Referenz', r['pose'][i], HA, LH, None)):
            t = im.copy(); 
            if P:
                for u, v in E:
                    if min(P[u][2], P[v][2]) > .25: cv2.line(t, (int(P[u][0] * w), int(P[u][1] * h)), (int(P[v][0] * w), int(P[v][1] * h)), (60, 90, 240) if u in li and v in li else (240, 160, 40), 2, cv2.LINE_AA)
            k = np.zeros((30, w, 3), np.uint8); cv2.putText(k, titel + ('' if P else '  -  keine Person' if titel != 'Neue App' else '  -  verloren') + ('  -  unsicher' if z == 'unsicher' and P else ''), (8, 21), 0, .55, (255, 255, 255), 1, cv2.LINE_AA); T.append(np.vstack([k, t]))
        p.stdin.write(cv2.cvtColor(np.hstack(T), cv2.COLOR_BGR2RGB).tobytes())
    p.stdin.close(); p.wait(); print(cid, 'ok')
