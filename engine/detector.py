"""YOLOX-Tiny COCO inference on the CPU using the official ONNX weights."""

from pathlib import Path

import cv2
import numpy as np
import openvino as ov


MODEL_NAME = "YOLOX-Tiny"
COCO_LABELS = {
    0: "pedestrian", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck",
    **dict.fromkeys(range(14, 24), "animal"),
}
CLASSES = [
    {"id": key, "name": name, "vehicle": vehicle}
    for key, name, vehicle in (
        ("car", "Легковой автомобиль", True),
        ("truck", "Грузовик", True),
        ("bus", "Автобус", True),
        ("motorcycle", "Мотоцикл", True),
        ("bicycle", "Велосипед", True),
        ("pedestrian", "Пешеход", False),
        ("animal", "Животное", False),
    )
]

# Older SQLite databases may contain passages in these categories.
HISTORICAL_CLASSES = [
    {"id": key, "name": name, "vehicle": vehicle}
    for key, name, vehicle in (
        ("minibus", "Микроавтобус", True),
        ("minitruck", "Малый грузовик", True),
        ("wheelchair", "Инвалидная коляска", False),
        ("scooter", "Самокат", True),
        ("Emergency_vehicles", "Экстренная служба", True),
        ("special_equipment", "Спецтехника", True),
    )
]


class Detector:
    def __init__(self, model_dir, confidence=None):
        path = Path(model_dir) / "yolox_tiny.onnx"
        core = ov.Core()
        model = core.read_model(str(path))
        if tuple(model.input().shape) != (1, 3, 416, 416) or tuple(model.output().shape) != (1, 3549, 85):
            raise ValueError(f"Ожидается модель YOLOX-Tiny COCO 416×416: {path}")
        self.size = 416
        self.confidence = 0.20 if confidence is None else float(confidence)
        compiled = core.compile_model(model, "CPU", {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": 4})
        self.request = compiled.create_infer_request()
        grids, strides = [], []
        for stride in (8, 16, 32):
            cells = self.size // stride
            y, x = np.indices((cells, cells))
            grids.append(np.column_stack((x.ravel(), y.ravel())))
            strides.append(np.full((cells * cells, 1), stride))
        self.grid = np.concatenate(grids).astype(np.float32)
        self.stride = np.concatenate(strides).astype(np.float32)

    def detect(self, frame_bgr):
        """Return (XYXY in source pixels, confidence, class ID) for each detection."""
        height, width = frame_bgr.shape[:2]
        ratio = self.size / max(height, width)
        w, h = max(1, int(width * ratio)), max(1, int(height * ratio))
        # Official YOLOX export expects unnormalized BGR, padded on the bottom/right.
        canvas = np.full((self.size, self.size, 3), 114, dtype=np.uint8)
        canvas[:h, :w] = cv2.resize(frame_bgr, (w, h), interpolation=cv2.INTER_LINEAR)
        self.request.infer([np.ascontiguousarray(canvas.transpose(2, 0, 1)[None], dtype=np.float32)])
        prediction = self.request.get_output_tensor().data[0]
        probabilities = prediction[:, 5:]
        labels = probabilities.argmax(axis=1)
        scores = prediction[:, 4] * probabilities.max(axis=1)
        keep = (scores > self.confidence) & np.isin(labels, list(COCO_LABELS))
        if not keep.any():
            return []

        centers = (prediction[keep, :2] + self.grid[keep]) * self.stride[keep]
        half_sizes = np.exp(prediction[keep, 2:4]) * self.stride[keep] * 0.5
        scale = np.array([width / w, height / h])
        lo = np.clip((centers - half_sizes) * scale, 0, (width, height))
        hi = np.clip((centers + half_sizes) * scale, 0, (width, height))
        valid = np.all(hi > lo, axis=1)
        if not valid.any():
            return []
        boxes = np.column_stack((lo, hi - lo))[valid]
        scores, labels = scores[keep][valid], labels[keep][valid]
        indices = cv2.dnn.NMSBoxesBatched(boxes.tolist(), scores.tolist(), labels.tolist(),
                                          self.confidence, 0.45)
        corners = np.column_stack((lo, hi))[valid]
        return [(tuple(corners[i]), float(scores[i]), COCO_LABELS[labels[i]]) for i in indices]
