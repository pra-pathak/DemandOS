import time

import lightgbm as lgb
import numpy as np

from .data import digest, iso, profile, require


def observed(a, t, target):
    return {
        d: v
        for d, v, known, *_, flag in a["rows"]
        if max(d, known) <= t
        and flag != "unknown"
        and (target == "sales" or flag == "open")
    }


def features(y, t, H):
    past = [v for d, v in y.items() if d <= t]
    if len(past) < 56:
        return
    m = sum(past[-28:]) / 28
    w = sum(past[-7:]) / 7
    weekly = [
        next((y[d] for d in range(t + h - 7, t - 57, -7) if d in y), m)
        for h in range(1, 8)
    ]
    season = np.resize(weekly, H)
    common = [
        m,
        w,
        past[-1],
        sum(v == 0 for v in past[-28:]),
        *[y.get(t - j, np.nan) for j in (0, 6, 13, 27, 55)],
    ]
    return {
        "Seasonal": season,
        "Last": np.full(H, past[-1]),
        "Mean7": np.full(H, w),
        "Mean28": np.full(H, m),
    }, [[*common, h + 1, (t + h) % 7, s] for h, s in enumerate(season)]


def candidates(series, t, H, target, explain=False):
    train = []
    labels = []
    x = []
    preds = {}
    scales = {}
    for a in series:
        y = observed(a, t, target)
        f = features(y, t, H)
        if not f:
            continue
        k = a["id"]
        preds[k], rows = f
        x.extend(rows)
        dif = [abs(v - y[d - 7]) for d, v in y.items() if d - 7 in y]
        scales[k] = np.mean(dif) if dif else 0
        for back in range(H, H + 12 * 7, 7):
            origin = t - back
            prev = features(observed(a, origin, target), origin, H)
            if prev:
                for j, row in enumerate(prev[1], 1):
                    if origin + j in y:
                        train.append(row)
                        labels.append(y[origin + j])
    if len(train) >= 100:
        ds = lgb.Dataset(np.array(train), label=labels, free_raw_data=False)
        for name, obj, q in [
            ("Boost", "regression", 0.5),
            ("Q10", "quantile", 0.1),
            ("Median", "quantile", 0.5),
            ("Q90", "quantile", 0.9),
        ]:
            model = lgb.train(
                {
                    "objective": obj,
                    "alpha": q,
                    "num_leaves": 15,
                    "learning_rate": 0.12,
                    "num_threads": 2,
                    "seed": 42,
                    "verbosity": -1,
                    "force_col_wise": True,
                },
                ds,
                num_boost_round=36,
            )
            for p, v in zip(
                preds.values(), model.predict(np.array(x), num_threads=2).reshape(-1, H)
            ):
                p[name] = v.clip(0)
            if explain and name in ["Median", "Boost"]:
                names = [
                    "Mean 28",
                    "Mean 7",
                    "Latest",
                    "Zero count",
                    "Lag 1",
                    "Lag 7",
                    "Lag 14",
                    "Lag 28",
                    "Lag 56",
                    "Horizon",
                    "Weekday",
                    "Seasonal",
                    "Intercept",
                ]
                contributions = model.predict(
                    np.array(x)[::H], pred_contrib=True, num_threads=2
                )
                for p, values in zip(preds.values(), contributions):
                    require(
                        np.isclose(max(0, values.sum()), p[name][0]),
                        "Contribution mismatch",
                    )
                    p[name + "Explanation"] = dict(zip(names, values.tolist()))
    return preds, scales


def score(y, p, scale=0):
    diff = p - y
    den = y.sum()
    return {
        "n": len(y),
        "abs": float(abs(diff).sum()),
        "actual": float(den),
        "signed": float(diff.sum()),
        "mae": float(abs(diff).mean()),
        "wape": float(abs(diff).sum() / den) if den else None,
        "bias": float(diff.sum() / den) if den else None,
        "mase": float(abs(diff).mean() / scale) if scale else None,
    }


def aggregate(records):
    if not records:
        return {}
    n = sum(r["n"] for r in records)
    den = sum(r["actual"] for r in records)
    err = sum(r["abs"] for r in records)
    out = {
        "n": n,
        "mae": err / n,
        "wape": err / den if den else None,
        "bias": sum(r["signed"] for r in records) / den if den else None,
    }
    for key in [
        "mase",
        "coverage",
        "width",
        "pin10",
        "pin50",
        "pin90",
        "protectionCoverage",
        "leadCoverage",
        "protectionPin90",
    ]:
        vals = [
            (
                r[key],
                1
                if key
                in ["mase", "protectionCoverage", "leadCoverage", "protectionPin90"]
                else r["n"],
            )
            for r in records
            if r.get(key) is not None
        ]
        out[key] = (
            sum(v * w for v, w in vals) / sum(w for v, w in vals) if vals else None
        )
    return out


def paths(point, errors, seed=42, n=200):
    H = len(point)
    if not errors:
        return None
    blocks = np.array(errors).reshape(-1, 7)
    blocks = blocks[np.isfinite(blocks).all(axis=1)]
    if len(blocks) < 4:
        return None
    picks = np.random.default_rng(seed).integers(len(blocks), size=(n, H // 7))
    return (point + blocks[picks].reshape(n, H)).clip(0).round().astype(int)


def intervals(r, y, samples, mask, lead):
    lo, mid, hi = np.quantile(samples, [0.1, 0.5, 0.9], axis=0)[:, mask]
    r.update(
        coverage=float(((lo <= y) & (y <= hi)).mean()), width=float((hi - lo).mean())
    )
    for q, p in zip([10, 50, 90], [lo, mid, hi]):
        r["pin" + str(q)] = float(
            np.maximum((y - p) * q / 100, (p - y) * (1 - q / 100)).mean()
        )
    if lead and lead < len(mask) and mask[: lead + 1].all():
        for length, label in [(lead, "lead"), (lead + 1, "protection")]:
            low, high = np.quantile(samples[:, :length].sum(1), [0.1, 0.9])
            diff = float(y[:length].sum() - high)
            r[label + "Coverage"] = int(low <= y[:length].sum() <= high)
            r[label + "Pin90"] = max(diff * 0.9, -diff * 0.1)


def forecast(data, end, H=28, target="sales"):
    require(H in (7, 14, 28) and target in ["sales", "proxy"] and end <= data["end"])
    start = time.perf_counter()
    series = data["series"]
    byid = {a["id"]: a for a in series}
    actual = {a["id"]: observed(a, end, target) for a in series}
    folds = []
    errors = {}
    records = []
    choice = "Seasonal"
    slices = {}
    quantile_scores = []

    def board(role):
        rows = [r for r in records if r["role"] == role]
        return {
            m: aggregate([r for r in rows if r["model"] == m])
            for m in sorted({r["model"] for r in rows})
        }

    for index in range(7, -1, -1):
        t = end - index * H
        role = "dev" if index > 3 else "test"
        if index == 3:
            dev = board("dev")
            if dev:
                choice = min(
                    (m for m in dev if dev[m]["n"] == dev["Seasonal"]["n"]),
                    key=lambda m: (dev[m]["mae"], m != "Seasonal"),
                )
        pred, scales = candidates(series, t, H, target, explain=index == 0)
        if not index:
            break
        folds.append({"origin": iso(t), "role": role, "eligible": len(pred)})
        for k, models in pred.items():
            labels = (
                observed(byid[k], end - 3 * H, target) if role == "dev" else actual[k]
            )
            y = np.array([labels.get(d, np.nan) for d in range(t + 1, t + H + 1)])
            mask = np.isfinite(y)
            if not mask.any():
                continue
            for m, p in models.items():
                if m in ["Q10", "Q90"]:
                    continue
                r = score(y[mask], p[mask], scales[k])
                r.update(model=m, id=k, role=role, origin=iso(t))
                records.append(r)
                if role == "dev":
                    # only use residual labels already recorded before first test origin
                    known = observed(byid[k], end - 3 * H, target)
                    err = [known.get(t + j, np.nan) - v for j, v in enumerate(p, 1)]
                    errors.setdefault((k, m), []).extend(err)
                else:
                    if m == choice or m == "Seasonal":
                        for level, value in [
                            ("category", byid[k]["category"]),
                            ("location", k.split("/")[1]),
                            (
                                "history",
                                "sparse" if models["Mean28"][0] < 1 else "regular",
                            ),
                        ]:
                            slices.setdefault((m, level, value), []).append(r)
                        for stop in [7, 14, 28]:
                            if stop <= H and mask[:stop].any():
                                ix = mask[:stop]
                                slices.setdefault((m, "days", str(stop)), []).append(
                                    score(y[:stop][ix], p[:stop][ix], scales[k])
                                )
                    if m == "Median":
                        lo, mid, hi = np.sort(
                            [models[z][mask] for z in ["Q10", "Median", "Q90"]], axis=0
                        )
                        direct = score(y[mask], mid, scales[k])
                        direct["coverage"] = float(
                            ((lo <= y[mask]) & (y[mask] <= hi)).mean()
                        )
                        direct["width"] = float((hi - lo).mean())
                        for q, v in zip([10, 50, 90], [lo, mid, hi]):
                            err = y[mask] - v
                            direct["pin" + str(q)] = float(
                                np.maximum(q / 100 * err, (q / 100 - 1) * err).mean()
                            )
                        quantile_scores.append(direct)
                    samples = paths(p, errors.get((k, m)), 91)
                    if samples is not None:
                        intervals(r, y[mask], samples, mask, byid[k].get("lead"))

    out = []
    for a in series:
        k = a["id"]
        models = pred.get(k, {})
        m = choice if choice in models else "Seasonal"
        item = {
            "id": k,
            "health": profile(a, end),
            "history": [
                [iso(r[0]), r[1], r[-1]]
                for r in a["rows"]
                if end - 55 <= r[0] <= end and r[2] <= end
            ],
            "model": m if models else "Abstain",
        }
        if models:
            item["contributions"] = models.get(m + "Explanation")
            item["mean28"] = float(models["Mean28"][0])
            for key, method in [("selected", m), ("baseline", "Seasonal")]:
                p = models[method]
                err = errors.get((k, method), [])
                samples = paths(p, err)
                item[key] = {
                    "point": p.tolist(),
                    "errors": [float(e) if np.isfinite(e) else None for e in err],
                    "bands": np.quantile(samples, [0.1, 0.5, 0.9], axis=0).tolist()
                    if samples is not None
                    else None,
                }
            if "Median" in models:
                item["directQuantiles"] = np.sort(
                    [models[x] for x in ["Q10", "Median", "Q90"]], axis=0
                ).tolist()
            item["test"] = aggregate(
                [
                    r
                    for r in records
                    if r["id"] == k and r["model"] == m and r["role"] == "test"
                ]
            )
        out.append(item)
    return {
        "origin": iso(end),
        "end": end,
        "horizon": H,
        "target": target,
        "source": data["hash"],
        "slices": [
            dict(model=m, level=lvl, value=v, **aggregate(rows))
            for (m, lvl, v), rows in slices.items()
        ],
        "direct": aggregate(quantile_scores),
        "series": out,
        "folds": folds,
        "splitHash": digest(folds),
        "choice": choice,
        "dev": board("dev"),
        "test": board("test"),
        "seconds": round(time.perf_counter() - start, 3),
        "version": "weekly-v1 / LightGBM " + lgb.__version__,
        "seed": 42,
    }


def sample(line, key="selected", seed=42):
    f = line[key]
    return paths(
        np.array(f["point"]), [np.nan if x is None else x for x in f["errors"]], seed
    )
