"""Turns a sliced file (OrcaSlicer or Creality Print) into the visible surfaces of the object, layer by layer.

Result: a 4-byte length, JSON, padding to 4 bytes, then int16 x0,y0,x1,y1 (0.01 mm from the bed's centre):
first the walls, then the flat lines of top and bottom surfaces. Both are in printing order.
"""
from __future__ import annotations

import json
import math
import struct
from array import array
from collections.abc import Iterable

WALLS = {b"Outer wall", b"Overhang wall", b"Support", b"Support interface", b"Brim"}
FLATS = {b"Top surface", b"Bottom surface"}
MAX_WALLS, MAX_FLATS = 80_000, 50_000  # what a phone draws comfortably
BLUR = 0.04  # mm a simplified line may be off


def simplify(path: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Drop points that lie on the straight line between their neighbours."""
    kept, start = [path[0]], 0
    for end in range(2, len(path)):
        (ax, ay), (bx, by) = path[start], path[end]
        length = math.hypot(bx - ax, by - ay)
        if end - start > 25 or length < 1e-6 or any(
                abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) > BLUR * length for x, y in path[start + 1:end]):
            start = end - 1
            kept.append(path[start])
    kept.append(path[-1])
    return kept


def arc(x: float, y: float, to: tuple[float, float], i: float, j: float, clockwise: bool) -> list[tuple[float, float]]:
    cx, cy, r = x + i, y + j, math.hypot(i, j)
    a, b = math.atan2(-j, -i), math.atan2(to[1] - cy, to[0] - cx)
    sweep = (a - b if clockwise else b - a) % (2 * math.pi) or 2 * math.pi
    steps = max(2, int(sweep / 0.2))
    side = -1 if clockwise else 1
    return [(cx + r * math.cos(a + side * sweep * n / steps), cy + r * math.sin(a + side * sweep * n / steps))
            for n in range(1, steps)] + [to]


def read(lines: Iterable[bytes], size: int, bed: tuple[float, float], by_layer: bool = False) -> bytes:
    """by_layer: the printer tells its progress in layers, not as a position in the file."""
    layers: list[dict] = []  # z, where it ends in the file, and its lines
    x = y = e = 0.0
    relative = False
    kind: str | None = None
    path: list[tuple[float, float]] = []
    at = 0

    def finish() -> None:
        nonlocal path
        if len(path) > 1 and kind and layers:
            out = layers[-1][kind]
            points = simplify(path)
            for a, b in zip(points, points[1:]):
                out.append((*a, *b))
        path = []

    for line in lines:
        at += len(line)
        if line[:1] == b"G" and line[1:3] in (b"0 ", b"1 ", b"2 ", b"3 "):
            values = {}
            for word in line.split(b";", 1)[0].split()[1:]:
                try:
                    values[word[:1]] = float(word[1:])
                except ValueError:
                    pass
            to = (values.get(b"X", x), values.get(b"Y", y))
            pushed = values.get(b"E")
            laying = pushed is not None and (pushed if relative else pushed - e) > 0
            if pushed is not None and not relative:
                e = pushed
            if laying and kind and to != (x, y):
                if not path:
                    path = [(x, y)]
                if line[1:2] in b"23":
                    path += arc(x, y, to, values.get(b"I", 0.0), values.get(b"J", 0.0), line[1:2] == b"2")
                else:
                    path.append(to)
            elif to != (x, y):
                finish()
            x, y = to
        elif line.startswith(b";TYPE:"):
            finish()
            name = line[6:].strip()
            kind = "walls" if name in WALLS else "flats" if name in FLATS else None
        elif line.startswith(b";LAYER_CHANGE"):
            finish()
            if layers:
                layers[-1]["end"] = at
            layers.append({"z": None, "end": size, "walls": [], "flats": []})
        elif line.startswith(b";Z:") and layers and layers[-1]["z"] is None:
            layers[-1]["z"] = float(line[3:])
        elif line.startswith(b"M83"):
            relative = True
        elif line.startswith(b"M82"):
            relative = False
        elif line.startswith(b"G92"):
            for word in line.split(b";", 1)[0].split():
                if word[:1] == b"E":
                    e = float(word[1:] or 0)
    finish()
    layers = [layer for layer in layers if layer["z"]]
    if not any(layer["walls"] for layer in layers):
        raise ValueError("no layers found")
    if by_layer:
        for n, layer in enumerate(layers, 1):
            layer["end"] = size * n / len(layers)
    return pack(layers, size, bed)


def pack(layers: list[dict], size: int, bed: tuple[float, float]) -> bytes:
    # Too much to draw: let one layer's walls stand for several, and widen the flat lines and skip some.
    every = math.ceil(sum(len(layer["walls"]) for layer in layers) / MAX_WALLS)
    skip = math.ceil(sum(len(layer["flats"]) for layer in layers) / MAX_FLATS) or 1
    walls, flats, groups, floor = array("h"), array("h"), [], 0.0

    def put(out: array, lines: list[tuple]) -> None:
        for x0, y0, x1, y1 in lines:
            out.extend(max(-32767, min(32767, round(100 * v)))
                       for v in (x0 - bed[0] / 2, y0 - bed[1] / 2, x1 - bed[0] / 2, y1 - bed[1] / 2))

    for n in range(0, len(layers), every):
        group = layers[n:n + every]
        put(walls, group[0]["walls"])
        put(flats, [line for layer in group for line in layer["flats"]][::skip])
        groups.append([floor, group[-1]["z"], round(group[-1]["end"] / size, 6), len(walls) // 4, len(flats) // 4])
        floor = group[-1]["z"]
    head = json.dumps({"width": 0.45 * skip, "groups": groups}).encode()
    head += b" " * (-len(head) % 4)
    if struct.pack("=h", 1) != struct.pack("<h", 1):
        walls.byteswap()
        flats.byteswap()
    return struct.pack("<I", len(head)) + head + walls.tobytes() + flats.tobytes()
