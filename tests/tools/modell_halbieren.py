"""Gewichte eines ONNX-Modells als float16 speichern (halbe Dateigröße). Gerechnet wird weiter in float32: Beim Laden wandelt ein Cast sie zurück.
  python tests/tools/modell_halbieren.py EIN.onnx AUS.onnx"""
import sys, numpy as np, onnx
from onnx import numpy_helper as nh, helper, TensorProto
m = onnx.load(sys.argv[1]); g = m.graph; casts = []; konst = 0
def halb(t, name):
    a = nh.to_array(t)
    if a.dtype != np.float32 or a.size < 512 or np.abs(a).max() > 6e4: return None
    casts.append(helper.make_node('Cast', [name + '_f16'], [name], to=TensorProto.FLOAT)); return nh.from_array(a.astype(np.float16), name + '_f16')
for t in list(g.initializer):
    h = halb(t, t.name)
    if h is not None: g.initializer.remove(t); g.initializer.append(h)
for n in list(g.node):
    if n.op_type == 'Constant' and n.attribute and n.attribute[0].name == 'value':
        h = halb(n.attribute[0].t, n.output[0])
        if h is not None: g.node.remove(n); g.initializer.append(h); konst += 1
namen = {t.name for t in g.initializer}
for i in [i for i in g.input if i.name in {c.output[0] for c in casts}]: g.input.remove(i)
for k, c in enumerate(casts): g.node.insert(k, c)
onnx.checker.check_model(m); onnx.save(m, sys.argv[2]); print(len(casts), 'Gewichte halbiert, davon Konstanten', konst)
