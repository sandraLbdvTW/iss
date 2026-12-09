"""A shared video clock with independent, polygon-masked lane trackers."""

import logging
import threading
import time
from collections import Counter

import cv2

from engine.detector import CLASSES, HISTORICAL_CLASSES, MODEL_NAME, Detector
from engine.tracker import Tracker
from zones import LaneGeometry


class Passage:
    def __init__(self):
        self.votes = Counter()
        self.point = None
        self.counted = False

    def observe(self, x, y, label, geometry):
        """Return the voted class once, on a measured crossing in the polygon."""
        if self.counted:
            return None
        self.votes[label] += 1
        distance = y - geometry.gate_y
        if abs(distance) < 2:
            return None
        previous = self.point
        self.point = (x, y)
        if previous is None or (previous[1] - geometry.gate_y) * distance >= 0:
            return None
        fraction = (geometry.gate_y - previous[1]) / (y - previous[1])
        cross_x = previous[0] + fraction * (x - previous[0])
        if geometry.contains(cross_x, geometry.gate_y):
            self.counted = True
            return self.votes.most_common(1)[0][0]
        return None


class Lane:
    def __init__(self, zone, width, height):
        self.id = zone["id"]
        self.geometry = LaneGeometry(zone, width, height)
        self.tracker = Tracker()
        self.passages = {}

    def process(self, frame, detector):
        geometry = self.geometry
        roi = geometry.crop(frame)
        detections = []
        for box, score, label in detector.detect(roi):
            x = (box[0] + box[2]) / 2
            # The bottom edge in XYXY is exclusive. Use the last pixel inside the box.
            if geometry.contains(x, max(box[1], box[3] - 1)):
                detections.append((box, score, label))
        overlays, crossings = [], []
        for tid, box, label in self.tracker.update(roi, detections):
            if tid not in self.passages:
                self.passages[tid] = Passage()
            x, y = (box[0] + box[2]) / 2, max(box[1], box[3] - 1)
            category = self.passages[tid].observe(x, y, label, geometry)
            if category:
                crossings.append((self.id, tid, category))
            overlays.append((self.id, tid, label,
                             (round(box[0]) + geometry.x, round(box[1]) + geometry.y),
                             (round(box[2]) + geometry.x, round(box[3]) + geometry.y)))
        return overlays, crossings


def draw_tracks(frame, overlays):
    for lane, tid, label, (left, top), (right, bottom) in overlays:
        color = (187, 222, 41) if lane == "1" else (255, 165, 131)
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2, cv2.LINE_AA)
        title = f"{lane}.{tid}  {label}"
        width = cv2.getTextSize(title, cv2.FONT_HERSHEY_SIMPLEX, .48, 1)[0][0]
        row = max(18, top)
        col = max(0, min(left, frame.shape[1] - width - 10))
        cv2.rectangle(frame, (col, row - 18), (col + width + 8, row), (42, 42, 37), -1)
        cv2.putText(frame, title, (col + 4, row - 4), cv2.FONT_HERSHEY_SIMPLEX,
                    .48, (255, 255, 255), 1, cv2.LINE_AA)


class Monitor:
    def __init__(self, video, model, store):
        self.video, self.model, self.store = video, model, store
        self.revision, self.zones = store.config()
        self.run_id = store.new_run()
        self.condition = threading.Condition()
        self.stopped = False
        self.processing = False
        self.original = None
        self.jpeg, self.sequence = None, 0
        self.state = dict(status="loading", error=None, paused=False, frame=0, fps=0,
                          source_fps=0, width=0, height=0, loop=1, video=video.name,
                          video_time=0, duration=0)
        self.thread = threading.Thread(target=self._worker, name="video", daemon=True)

    def snapshot(self):
        with self.condition:
            stats, recent = self.store.summary(self.revision)
            recorded = {label for counts in stats.values() for label in counts}
            classes = CLASSES + [entry for entry in HISTORICAL_CLASSES if entry["id"] in recorded]
            return dict(self.state, revision=self.revision, zones=self.zones,
                        detector=MODEL_NAME, classes=classes, stats=stats, recent=recent)

    def configure(self, expected, zones):
        with self.condition:
            revision = self.store.save_zones(expected, zones)
            if revision != self.revision and self.original is not None:
                # Editing a paused frame should immediately clear the previous layout's boxes.
                ok, image = cv2.imencode(".jpg", self.original, [cv2.IMWRITE_JPEG_QUALITY, 84])
                if ok:
                    self.jpeg = image.tobytes()
                    self.sequence += 1
            self.revision, self.zones = revision, zones
            self.condition.notify_all()

    def pause(self, paused):
        with self.condition:
            self.state["paused"] = paused
            self.condition.notify_all()
            if paused:
                self.condition.wait_for(lambda: not self.processing or self.stopped)

    def frames(self):
        last = -1
        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.stopped or self.state["status"] == "error" or
                                        (self.jpeg is not None and self.sequence != last), timeout=1)
                if self.stopped or self.state["status"] == "error":
                    return
                # When paused the same JPEG acts as a keepalive for a disconnected client.
                data, last = self.jpeg, self.sequence
            if data is not None:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " +
                       str(len(data)).encode() + b"\r\n\r\n" + data + b"\r\n")

    def stop(self):
        with self.condition:
            self.stopped = True
            self.condition.notify_all()
        if self.thread.is_alive():
            self.thread.join(timeout=5)

    def _open(self):
        video = cv2.VideoCapture(str(self.video), cv2.CAP_FFMPEG)
        if not video.isOpened():
            raise RuntimeError(f"Не удалось открыть видео {self.video}")
        return video

    def _worker(self):
        video = None
        try:
            cv2.setNumThreads(1)
            video = self._open()
            source_fps = video.get(cv2.CAP_PROP_FPS) or 15
            width, height = (int(video.get(key)) for key in
                             (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
            with self.condition:
                self.state.update(source_fps=source_fps, width=width, height=height,
                                  duration=video.get(cv2.CAP_PROP_FRAME_COUNT) / source_fps)
            detector = Detector(self.model)
            index, loop, active_revision = 0, 1, None
            started, sample_count = time.monotonic(), 0
            while True:
                with self.condition:
                    self.processing = False
                    self.condition.notify_all()
                    self.condition.wait_for(lambda: self.stopped or not self.state["paused"])
                    if self.stopped:
                        return
                    revision, zones = self.revision, self.zones
                    self.processing = True
                tick = time.monotonic()
                ok, frame = video.read()
                if not ok:
                    if index == 0:
                        raise RuntimeError("Видеофайл не содержит читаемых кадров")
                    video.release()
                    video = self._open()
                    index, loop, active_revision = 0, loop + 1, None
                    continue
                if active_revision != revision:
                    lanes = [Lane(zone, width, height) for zone in zones]
                    active_revision = revision
                overlays, events = [], []
                for lane in lanes:
                    drawings, crossings = lane.process(frame, detector)
                    overlays.extend(drawings)
                    events.extend(crossings)
                display = frame.copy() if overlays else frame
                draw_tracks(display, overlays)
                ok, encoded = cv2.imencode(".jpg", display, [cv2.IMWRITE_JPEG_QUALITY, 84])
                if not ok:
                    raise RuntimeError("Не удалось закодировать кадр")
                video_time = index / source_fps
                index += 1
                with self.condition:
                    if revision != self.revision:
                        continue
                    for lane, tid, label in events:
                        self.store.record(revision, self.run_id, loop, lane, tid, label, video_time)
                    self.jpeg = encoded.tobytes()
                    self.original = frame
                    self.sequence += 1
                    self.state.update(status="ready", frame=index, video_time=video_time, loop=loop)
                    sample_count += 1
                    elapsed = time.monotonic() - started
                    if elapsed >= 1:
                        self.state["fps"] = round(sample_count / elapsed, 1)
                        started, sample_count = time.monotonic(), 0
                    self.condition.notify_all()
                    delay = 1 / source_fps - (time.monotonic() - tick)
                    if delay > 0:
                        self.condition.wait_for(lambda: self.stopped or self.state["paused"], delay)
        except Exception as exc:
            logging.exception("Ошибка обработки видео")
            with self.condition:
                self.state.update(status="error", error=str(exc))
                self.condition.notify_all()
        finally:
            with self.condition:
                self.processing = False
                self.condition.notify_all()
            if video is not None:
                video.release()
