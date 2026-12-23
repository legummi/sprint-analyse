"""Clips laut tests/videos.csv aus den Rohvideos schneiden (H.264, konstante Bildrate, jedes Bild genau einmal).

  python tests/tools/schneiden.py ROHORDNER CLIPORDNER [ID …]
Spalten datei, von_s, bis_s, datei_fps der CSV bestimmen den Schnitt. Es wird nichts interpoliert oder skaliert.
"""
import csv, os, subprocess, sys
import imageio_ffmpeg
HIER = os.path.dirname(os.path.abspath(__file__)); FF = imageio_ffmpeg.get_ffmpeg_exe()
roh, ziel, nur = sys.argv[1], sys.argv[2], set(sys.argv[3:]); os.makedirs(ziel, exist_ok=True)
for z in csv.DictReader(open(os.path.join(HIER, '..', 'videos.csv'), encoding='utf-8')):
    out = os.path.join(ziel, z['id'] + '.mp4')
    if not z['datei'] or (nur and z['id'] not in nur) or os.path.exists(out): continue
    cmd = [FF, '-v', 'error', '-y', '-ss', z['von_s'], '-i', os.path.join(roh, z['datei']), '-t', str(float(z['bis_s']) - float(z['von_s'])), '-an', '-fps_mode', 'cfr', '-r', z['datei_fps'],
           '-vf', 'crop=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', '-g', '15', '-movflags', '+faststart', out]
    r = subprocess.run(cmd, capture_output=True, text=True); print(z['id'], 'ok' if r.returncode == 0 else r.stderr[-300:], flush=True)
