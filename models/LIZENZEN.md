# Modelle und Laufzeiten in der App

| Datei | Zweck | Herkunft | Lizenz |
| --- | --- | --- | --- |
| `efficientdet_lite0.tflite` (7 MB) | Personensuche | Google, MediaPipe Object Detector | Apache 2.0 |
| `rtmpose_m_halpe26.onnx` (28 MB) | Pose mit Ferse und Fußspitze | OpenMMLab, MMPose RTMPose-m Body7/Halpe26, 256×192; Gewichte mit `tests/tools/modell_halbieren.py` als float16 gespeichert, gerechnet wird in float32 | Apache 2.0 |
| `pose_model.wasm` (9 MB) | altes Modell, nur Notlösung | Google, MediaPipe Pose Landmarker Full | Apache 2.0 |
| `../ort/` (15 MB) | führt das Pose-Modell im Browser aus | ONNX Runtime Web 1.31.1, Microsoft | MIT |

Offen, wichtig bei kommerzieller Nutzung: RTMPose ist unter Apache 2.0 veröffentlicht, wurde von den Autoren aber auf mehreren öffentlichen Datensätzen
trainiert, von denen einzelne nur für nichtkommerzielle Forschung freigegeben sind. Für die kostenlose Seite ist das unkritischer, vor einem Verkauf klären.
Es wurde nichts selbst nachtrainiert.
