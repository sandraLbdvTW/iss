"""Editable lane polygons in normalized video coordinates and pixel-space ROIs."""

import cv2
import numpy as np


DEFAULT_ZONES = [
    {"id": "1", "name": "Полоса 1",
     "points": [[.27, .31], [.395, .31], [.625, .98], [.25, .98], [.226, .62]]},
    {"id": "2", "name": "Полоса 2",
     "points": [[.395, .31], [.63, .31], [1., .84], [1., .98], [.625, .98]]},
]

_EPS = 1e-12


def _cross(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _edges(points):
    return list(zip(points, points[1:] + points[:1]))


def _on_segment(a, b, p):
    return (abs(_cross(a, b, p)) <= _EPS
            and min(a[0], b[0]) - _EPS <= p[0] <= max(a[0], b[0]) + _EPS
            and min(a[1], b[1]) - _EPS <= p[1] <= max(a[1], b[1]) + _EPS)


def _cross_properly(a, b, c, d):
    first, second = sorted((_cross(a, b, c), _cross(a, b, d)))
    third, fourth = sorted((_cross(c, d, a), _cross(c, d, b)))
    return first < -_EPS and second > _EPS and third < -_EPS and fourth > _EPS


def _validate_shape(points):
    if len(set(map(tuple, points))) != len(points):
        raise ValueError("У полосы есть повторяющиеся вершины.")
    edges = _edges(points)
    if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in edges)) <= _EPS:
        raise ValueError("Площадь полосы должна быть больше нуля.")
    for i, (a, b) in enumerate(edges):
        # Adjacent edges may share their endpoint, but cannot retrace each other.
        following = points[(i + 2) % len(points)]
        if _on_segment(a, b, following) or _on_segment(b, following, a):
            raise ValueError("Граница полосы проходит по одному отрезку дважды.")
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            c, d = edges[j]
            if (_cross_properly(a, b, c, d) or _on_segment(a, b, c) or _on_segment(a, b, d)
                    or _on_segment(c, d, a) or _on_segment(c, d, b)):
                raise ValueError("Граница полосы пересекает саму себя.")


def _intervals(edges, y):
    crossings = sorted(
        a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        for a, b in edges if min(a[1], b[1]) < y < max(a[1], b[1])
    )
    return list(zip(crossings[::2], crossings[1::2]))


def _overlap(first, second):
    left, right = _edges(first), _edges(second)
    if any(_cross_properly(a, b, c, d) for a, b in left for c, d in right):
        return True
    # Between consecutive vertex heights, without an edge crossing the order
    # of the boundary segments stays fixed. One scanline detects containment,
    # identical polygons, and same-side shared edges, including concave shapes.
    levels = sorted({point[1] for point in first + second})
    for low, high in zip(levels, levels[1:]):
        y = (low + high) / 2
        intervals1, intervals2 = _intervals(left, y), _intervals(right, y)
        if any(min(b, d) - max(a, c) > _EPS for a, b in intervals1 for c, d in intervals2):
            return True
    return False


def validate_zones(zones):
    """Return canonical JSON-ready lane definitions, or raise a Russian ValueError."""
    if not isinstance(zones, list) or len(zones) > 2:
        raise ValueError("Передайте список максимум из двух полос.")
    result = []
    seen = set()
    for zone in zones:
        if not isinstance(zone, dict) or zone.get("id") not in ("1", "2"):
            raise ValueError("Номер полосы должен быть строкой «1» или «2».")
        lane = zone["id"]
        if lane in seen:
            raise ValueError("Номера полос должны отличаться.")
        seen.add(lane)
        name = zone.get("name")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64:
            raise ValueError("Укажите название полосы длиной от 1 до 64 символов.")
        vertices = zone.get("points")
        if not isinstance(vertices, (tuple, list)) or not 3 <= len(vertices) <= 64:
            raise ValueError("Для каждой полосы укажите от 3 до 64 вершин.")
        points = []
        for p in vertices:
            if (not isinstance(p, (tuple, list)) or len(p) != 2 or
                    any(type(v) not in (int, float) or not 0 <= v <= 1 for v in p)):
                raise ValueError("Каждая вершина должна иметь две координаты от 0 до 1.")
            points.append([float(p[0]), float(p[1])])
        _validate_shape(points)
        result.append({"id": lane, "name": name.strip(), "points": points})
    if len(result) == 2 and _overlap(result[0]["points"], result[1]["points"]):
        raise ValueError("Площади полос пересекаются. Можно оставить общую границу.")
    return sorted(result, key=lambda zone: zone["id"])


class LaneGeometry:
    """Reusable mask, crop and counting gate for a lane at the source resolution."""

    def __init__(self, zone, width, height):
        points = np.asarray(zone["points"], dtype=np.float64) * (width - 1, height - 1)
        polygon = np.rint(points).astype(np.int32)
        self.x, self.y, self.width, self.height = cv2.boundingRect(polygon)
        self._polygon = polygon - np.array([self.x, self.y], dtype=np.int32)
        self._mask = np.zeros((self.height, self.width), dtype=np.uint8)
        cv2.fillPoly(self._mask, [self._polygon], 255)
        self.gate_y = 0.55 * (self.height - 1)

    def crop(self, frame):
        roi = frame[self.y:self.y + self.height, self.x:self.x + self.width]
        return cv2.bitwise_and(roi, roi, mask=self._mask)

    def contains(self, local_x, local_y):
        return cv2.pointPolygonTest(self._polygon, (float(local_x), float(local_y)), False) >= 0
