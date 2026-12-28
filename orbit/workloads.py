"""A closed set of deterministic, bounded map/reduce operations."""

import base64
import ctypes
import functools
import json
import math
import os
import random
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 320, 180
PIXELS = WIDTH * HEIGHT
SAMPLES = 150_000
BATCH = 128
TYPES = {
    "render": ("Julia set animation", "frames"),
    "digits": ("Digit recognition", "batches"),
    "pi": ("Monte Carlo π", "batches"),
}

# One 5-by-7 template per digit. Each number encodes a row of five pixels.
TEMPLATES = [
    [14, 17, 19, 21, 25, 17, 14],
    [4, 12, 4, 4, 4, 4, 14],
    [14, 17, 1, 2, 4, 8, 31],
    [30, 1, 1, 14, 1, 1, 30],
    [2, 6, 10, 18, 31, 2, 2],
    [31, 16, 16, 30, 1, 1, 30],
    [14, 16, 16, 30, 17, 17, 14],
    [31, 1, 2, 4, 8, 8, 8],
    [14, 17, 17, 14, 17, 17, 14],
    [14, 17, 17, 15, 1, 1, 14],
]


def glyph(seed):
    rng = random.Random(seed)
    label = rng.randrange(10)
    pixels = [
        ((row >> j) & 1) ^ int(rng.random() < 0.09)
        for row in TEMPLATES[label]
        for j in range(4, -1, -1)
    ]
    return pixels, label


@functools.lru_cache(maxsize=1)
def weights():
    return json.loads((HERE / "weights.json").read_text())


def predict(features):
    hidden_w, hidden_b, out_w, out_b = weights()
    on = [i for i, bit in enumerate(features) if bit]
    hidden = [max(0, bias + sum(row[i] for i in on)) for row, bias in zip(hidden_w, hidden_b)]
    scores = [bias + sum(w * x for w, x in zip(row, hidden)) for row, bias in zip(out_w, out_b)]
    return max(range(10), key=scores.__getitem__)


@functools.lru_cache(maxsize=1)
def native_kernel():
    if not os.environ.get("ORBIT_NATIVE"):
        return None
    lib = ctypes.CDLL(str(Path(os.environ["ORBIT_NATIVE"]).resolve()))
    fn = lib.orbit_render
    fn.argtypes = [
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_ubyte),
    ]
    fn.restype = None
    return fn


def frame(index, total):
    angle = 2 * math.pi * index / total
    a = -0.745 + 0.108 * math.cos(angle)
    b = 0.149 + 0.099 * math.sin(angle)
    buf = bytearray(PIXELS)
    kernel = native_kernel()
    if kernel:
        kernel(a, b, WIDTH, HEIGHT, (ctypes.c_ubyte * PIXELS).from_buffer(buf))
    else:
        for i in range(HEIGHT):
            for j in range(WIDTH):
                x = (2 * j - WIDTH) / HEIGHT
                y = (2 * i - HEIGHT) / HEIGHT
                k = 0
                while k < 95 and x * x + y * y < 4:
                    x, y = x * x - y * y + a, 2 * x * y + b
                    k += 1
                buf[i * WIDTH + j] = k if k < 95 else 0
    return bytes(buf)


def compute(kind, part, total):
    if (
        kind not in TYPES
        or type(part) is not int
        or type(total) is not int
        or not 0 <= part < total <= 900
    ):
        raise ValueError("Invalid task")
    if kind == "render":
        return base64.b64encode(frame(part, total)).decode("ascii")
    if kind == "pi":
        rand = random.Random(7733 + part).random
        return sum(rand() ** 2 + rand() ** 2 <= 1 for _ in range(SAMPLES))
    matrix = [0] * 100
    for i in range(BATCH):
        pixels, label = glyph(2_000_000 + part * BATCH + i)
        matrix[label * 10 + predict(pixels)] += 1
    return matrix


def validate(kind, data):
    if kind == "render":
        if not isinstance(data, str) or len(data) != PIXELS * 4 // 3:
            raise ValueError("Wrong frame length")
        raw = base64.b64decode(data, validate=True)
        if len(raw) != PIXELS or max(raw) > 94:
            raise ValueError("Invalid palette index or length")
        return raw
    if kind == "pi":
        if type(data) is not int or not 0 <= data <= SAMPLES:
            raise ValueError("Invalid sample count")
    elif (
        not isinstance(data, list)
        or len(data) != 100
        or not all(type(i) is int and 0 <= i <= BATCH for i in data)
        or sum(data) != BATCH
    ):
        raise ValueError("Invalid confusion matrix")
    return json.dumps(data).encode()


def reduce_results(kind, rows):
    if kind == "render":
        return {"frames": len(rows), "width": WIDTH, "height": HEIGHT, "fps": 10}
    if kind == "pi":
        inside = sum(int(v) for v in rows)
        n = len(rows) * SAMPLES
        return {
            "samples": n,
            "inside": inside,
            "pi": 4 * inside / n,
            "absolute_error": abs(4 * inside / n - math.pi),
        }
    counts = [sum(column) for column in zip(*(json.loads(v) for v in rows))]
    return {
        "images": sum(counts),
        "accuracy": sum(counts[::11]) / sum(counts),
        "confusion_matrix_actual_by_predicted": [counts[i : i + 10] for i in range(0, 100, 10)],
    }


def palette():
    stops = [
        (3, 5, 22),
        (23, 15, 78),
        (91, 51, 217),
        (110, 196, 255),
        (206, 253, 231),
        (255, 182, 100),
        (229, 71, 154),
        (86, 38, 175),
        (21, 12, 64),
    ]
    colors = bytearray(768)
    for i in range(1, 95):
        t = (math.sqrt(i) - 1) * 0.91
        low = int(t)
        for c in range(3):
            colors[i * 3 + c] = round(stops[low][c] * (1 - t + low) + stops[low + 1][c] * (t - low))
    return colors


def gif_frames(frames):
    """Stream indexed frames using fixed 9-bit GIF codes, reset before code 512."""
    dims = struct.pack("<HH", WIDTH, HEIGHT)
    yield b"GIF89a" + dims + b"\xf7\0\0" + palette() + b"!\xff\x0bNETSCAPE2.0\x03\x01\0\0\0"
    for pixels in frames:
        yield b"!\xf9\x04\x04\x0a\0\0\0,\0\0\0\0" + dims + b"\0\x08"
        packed = bytearray()
        buf = bits = 0
        for start in range(0, len(pixels), 250):
            for code in (256, *pixels[start : start + 250]):
                buf |= code << bits
                bits += 9
                while bits >= 8:
                    packed.append(buf & 255)
                    buf >>= 8
                    bits -= 8
        packed.extend((buf | (257 << bits)).to_bytes((bits + 16) // 8, "little"))
        yield (
            b"".join(
                bytes([len(block)]) + block
                for block in (packed[i : i + 255] for i in range(0, len(packed), 255))
            )
            + b"\0"
        )
    yield b";"
