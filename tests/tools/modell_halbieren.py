"""ONNX-Modell für die App packen: Gewichte als float16 (halbe Größe). personen.js baut beim Laden daraus wieder die float32-Datei,
gerechnet wird also genauso schnell wie mit dem Original (Cast-Knoten im Modell waren im Browser 1,7-mal langsamer).
  python tests/tools/modell_halbieren.py EIN.onnx AUS.bin
Aufbau: 'HB16', uint32 Anzahl, uint32 Länge der ONNX-Datei, dann je Block uint32 Anfang, uint32 Anzahl Werte (in der ONNX-Datei),
danach alle Blöcke als float16, danach der Rest der Datei."""
import struct, sys, numpy as np, onnx
roh = open(sys.argv[1], 'rb').read(); m = onnx.load_from_string(roh); B = []
for t in m.graph.initializer:
    if t.data_type != onnx.TensorProto.FLOAT or len(t.raw_data) < 2048: continue
    a = np.frombuffer(t.raw_data, '<f4')
    if np.abs(a).max() > 6e4: continue
    o = roh.find(t.raw_data); assert o >= 0
    if not any(x == o for x, _ in B): B.append((o, len(a)))
B.sort(); assert all(a + 4 * n <= b for (a, n), (b, _) in zip(B, B[1:]))
rest, p = [], 0
for o, n in B: rest.append(roh[p:o]); p = o + 4 * n
rest.append(roh[p:])
aus = b'HB16' + struct.pack('<II', len(B), len(roh)) + b''.join(struct.pack('<II', *b) for b in B) + b''.join(np.frombuffer(roh, '<f4', n, o).astype('<f2').tobytes() for o, n in B) + b''.join(rest)
open(sys.argv[2], 'wb').write(aus); print(len(B), 'Blöcke,', len(roh), '->', len(aus), 'Bytes')
