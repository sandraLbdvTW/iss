"""Binding to the original NNLab DeepSort tracking core used by the ITS task."""

import ctypes as ct
from functools import lru_cache
import math
from pathlib import Path
import weakref


class _Detection(ct.Structure):
    _fields_ = [
        ("left", ct.c_float), ("top", ct.c_float),
        ("right", ct.c_float), ("bottom", ct.c_float),
        ("score", ct.c_float), ("label", ct.c_int),
    ]


class _Observation(ct.Structure):
    _fields_ = [
        ("left", ct.c_float), ("top", ct.c_float),
        ("right", ct.c_float), ("bottom", ct.c_float),
        ("id", ct.c_int), ("label", ct.c_int),
    ]


@lru_cache(maxsize=1)
def _library():
    path = Path(__file__).with_name("native") / "nnlab_lane_tracker.dll"
    lib = ct.CDLL(str(path))
    lib.ds_create.argtypes = []
    lib.ds_create.restype = ct.c_void_p
    lib.ds_error.argtypes = []
    lib.ds_error.restype = ct.c_char_p
    lib.ds_destroy.argtypes = [ct.c_void_p]
    lib.ds_destroy.restype = None
    lib.ds_update.argtypes = [
        ct.c_void_p, ct.POINTER(_Detection), ct.c_int, ct.POINTER(_Observation)
    ]
    lib.ds_update.restype = ct.c_int
    return lib


class Tracker:
    """One lane and one video pass. Feed the observations in frame order."""

    def __init__(self):
        self._lib = _library()
        self._handle = self._lib.ds_create()
        if not self._handle:
            raise RuntimeError(self._lib.ds_error().decode(errors="replace"))
        self._release = weakref.finalize(self, self._lib.ds_destroy, self._handle)
        self._labels = ["pedestrian"]
        self._label_ids = {"pedestrian": 0}

    def update(self, frame_bgr, detections):
        """Return (id, observed XYXY rectangle, label) for confirmed matches.

        The ITS vehicle configuration operates on boxes and scores. The frame
        is accepted for the common detector/tracker interface.
        """
        accepted = []
        for box, score, label in detections:
            # Keep lower-confidence YOLOX observations for existing tracks.
            # The native tracker still requires 0.5 to start a vehicle track.
            threshold = 0.2 if label == "pedestrian" else 0.3
            if not math.isfinite(score) or score <= threshold:
                continue
            left, top, right, bottom = map(float, box)
            if not all(map(math.isfinite, (left, top, right, bottom))):
                continue
            if right <= left or bottom <= top:
                continue
            if label not in self._label_ids:
                self._label_ids[label] = len(self._labels)
                self._labels.append(label)
            accepted.append(_Detection(left, top, right, bottom, score, self._label_ids[label]))

        count = len(accepted)
        inputs = (_Detection * count)(*accepted)
        outputs = (_Observation * count)()
        visible = self._lib.ds_update(self._handle, inputs, count, outputs)
        if visible < 0:
            raise RuntimeError(self._lib.ds_error().decode(errors="replace"))
        return [
            (row.id, (row.left, row.top, row.right, row.bottom), self._labels[row.label])
            for row in outputs[:visible]
        ]
