"""Train the bundled classifier from synthetic data. Only training needs NumPy."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orbit.workloads import glyph


def dataset(start, n):
    rows = [glyph(i) for i in range(start, start + n)]
    return np.array([x for x, _ in rows]), np.array([y for _, y in rows])


if __name__ == "__main__":
    rng = np.random.default_rng(72)
    X, y = dataset(0, 12000)
    targets = np.eye(10)[y]
    A = rng.normal(0, 0.18, size=(35, 32))
    b = np.zeros(32)
    B = rng.normal(0, 0.18, size=(32, 10))
    c = np.zeros(10)
    for epoch in range(22):
        for idx in rng.permutation(len(X)).reshape(-1, 100):
            h = np.maximum(X[idx] @ A + b, 0)
            z = np.exp(h @ B + c)
            dz = (z / z.sum(axis=1, keepdims=True) - targets[idx]) / len(idx)
            dh = (dz @ B.T) * (h > 0)
            for p, grad in ((A, X[idx].T @ dh), (b, dh.sum(0)), (B, h.T @ dz), (c, dz.sum(0))):
                p -= 0.12 * grad
    test, labels = dataset(1000000, 2000)
    pred = (np.maximum(test @ A + b, 0) @ B + c).argmax(1)
    print(f"Synthetic test accuracy: {(pred == labels).mean():.3%}")
    params = [m.round(7).tolist() for m in (A.T, b, B.T, c)]
    (ROOT / "orbit" / "weights.json").write_text(json.dumps(params, separators=(",", ":")) + "\n")
