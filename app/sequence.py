"""Offline CPU GRU experiment with a masked direct decoder."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import json
import time
from pathlib import Path

import numpy as np
from scipy.special import expit

from .data import generate, ingest, iso
from .forecast import aggregate, observed, score

H = 28
WIDTH = 12


def windows(data, t, lookback):
    train = []
    test = []
    for a in data["series"]:
        y = observed(a, t, "sales")
        actual = observed(a, data["end"], "sales")
        for lag in [0, *range(H, H + 84, 7)]:
            u = t - lag
            past = [v for d, v in y.items() if d <= u]
            if len(past) < 56:
                continue
            scale = max(1, sum(past[-28:]) / 28)
            x = [
                [
                    y.get(d, 0) / scale,
                    int(d in y),
                    np.sin(d * 2 * np.pi / 7),
                    np.cos(d * 2 * np.pi / 7),
                ]
                for d in range(u - lookback + 1, u + 1)
            ]
            labels = y if lag else actual
            target = [labels.get(d, np.nan) / scale for d in range(u + 1, u + 1 + H)]
            if not np.isfinite(target).any():
                continue
            (train if lag else test).append((x, target, scale))

    def arrays(rows):
        x, y, s = zip(*rows)
        return np.array(x), np.array(y), np.array(s)

    return arrays(train), arrays(test)


def initialize(rng):
    return [
        rng.normal(0, 0.18, (WIDTH + 5, 2 * WIDTH)),
        rng.normal(0, 0.18, (WIDTH + 5, WIDTH)),
        rng.normal(0, 0.08, (WIDTH + 1, H)),
    ]


def forward(x, params):
    gates, candidate, head = params
    h = np.zeros((len(x), WIDTH))
    history = []
    for step in x.transpose(1, 0, 2):
        vec = np.column_stack((step, np.ones(len(x)), h))
        z, r = np.split(expit(vec @ gates), 2, axis=1)
        inp = vec.copy()
        inp[:, 5:] *= r
        n = np.tanh(inp @ candidate)
        history.append((vec, inp, z, r, n, h))
        h = h + z * (n - h)
    last = np.column_stack((h, np.ones(len(h))))
    raw = last @ head
    return np.logaddexp(0, raw), (history, last, raw)


def objective(x, y, params):
    pred, (history, last, raw) = forward(x, params)
    diff = np.nan_to_num(pred - y)
    denominator = np.isfinite(y).sum()
    loss = (np.sqrt(1 + diff**2) - 1).sum() / denominator
    delta = diff / np.sqrt(1 + diff**2) * expit(raw) / denominator
    gates, candidate, head = params
    dh = delta @ head[:-1].T
    dg = np.zeros_like(gates)
    dc = np.zeros_like(candidate)
    for vec, inp, z, r, n, h in reversed(history):
        dn = dh * z * (1 - n * n)
        dc += inp.T @ dn
        drh = dn @ candidate[5:].T
        gate_grad = np.column_stack((dh * (n - h) * z * (1 - z), drh * h * r * (1 - r)))
        dg += vec.T @ gate_grad
        dh = dh * (1 - z) + drh * r + gate_grad @ gates[5:].T
    return loss, [dg, dc, last.T @ delta]


def train(x, y):
    rng = np.random.default_rng(42)
    params = initialize(rng)
    m = [np.zeros_like(p) for p in params]
    v = [a.copy() for a in m]
    step = 0
    for epoch in range(5):
        order = rng.permutation(len(x))
        for start in range(0, len(x), 128):
            ix = order[start : start + 128]
            _, grad = objective(x[ix], y[ix], params)
            step += 1
            for j, g in enumerate(grad):
                g = g.clip(-1, 1)
                m[j] = 0.9 * m[j] + 0.1 * g
                v[j] = 0.999 * v[j] + 0.001 * g * g
                params[j] -= (
                    0.012
                    * m[j]
                    / (1 - 0.9**step)
                    / (np.sqrt(v[j] / (1 - 0.999**step)) + 1e-8)
                )
    return params


def evaluate(data, lookback, indices):
    folds = []
    records = []
    for i in indices:
        t = data["end"] - H * i
        (x, y, _), (xt, yt, s) = windows(data, t, lookback)
        start = time.perf_counter()
        params = train(x, y)
        trained = time.perf_counter()
        pred = forward(xt, params)[0] * s[:, None]
        infer = time.perf_counter() - trained
        mask = np.isfinite(yt)
        metric = score((yt * s[:, None])[mask], pred[mask])
        folds.append(
            dict(
                origin=iso(t),
                train_seconds=trained - start,
                infer_seconds=infer,
                windows=len(x),
                **metric,
            )
        )
        records.append(metric)
    return {
        "folds": folds,
        "metrics": aggregate(records),
        "parameters": sum(p.size for p in params),
    }


def main():
    data = ingest(generate()[0])
    dev = {length: evaluate(data, length, range(7, 3, -1)) for length in (28, 56)}
    choice = min(dev, key=lambda length: dev[length]["metrics"]["mae"])
    result = {
        "source": data["hash"],
        "seed": 42,
        "development": dev,
        "lookback": choice,
        "test": evaluate(data, choice, [3, 2, 1]),
    }
    Path("docs/sequence.json").write_text(json.dumps(result, indent=2))
    print(choice, result["test"]["metrics"])


if __name__ == "__main__":
    main()
