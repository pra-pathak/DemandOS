import copy
import itertools

import numpy as np
import pytest

from app.data import DAYS, day, generate, ingest, profile
from app.forecast import features, forecast, observed, paths, score
from app.inventory import allocate, plan, replay, roundup, simulate, validate
from app.report import DEFAULT


@pytest.fixture(scope="module")
def data():
    return ingest(generate(2)[0])


def test_source():
    files, truth = generate(1)
    assert generate(1) == (files, truth)
    d = ingest(files)
    assert all(len(a["rows"]) <= len(truth[a["id"]]) for a in d["series"])
    assert sum(len(a["rows"]) for a in d["series"]) == d["counts"]["sales_daily"]
    assert "latent" not in str(d)
    files["sales_daily"] += files["sales_daily"].splitlines()[1] + "\n"
    with pytest.raises(ValueError, match="Duplicate"):
        ingest(files)


def test_targets():
    a = {
        "start": 1,
        "rows": [
            [1, 0, 1, 0, None, False, "open"],
            [2, 5, 2, 0, None, False, "censored"],
            [3, 9, 4, 0, None, False, "open"],
            [4, 1, 4, 0, None, False, "unknown"],
        ],
    }
    assert observed(a, 3, "sales") == {1: 0, 2: 5}
    assert observed(a, 3, "proxy") == {1: 0}
    assert profile(a, 5)["missing"] == 1 and profile(a, 5)["zeros"] == 1
    assert observed(a, 5, "proxy") == {1: 0, 3: 9}


@pytest.mark.parametrize("h", [7, 14, 28])
def test_weekday(h):
    y = {i: i % 7 for i in range(68)}
    models, _ = features(y, 67, h)
    assert models["Seasonal"].tolist() == [i % 7 for i in range(68, 68 + h)]


def test_leakage(data):
    changed = copy.deepcopy(data)
    origin = data["end"] - 35
    for a in changed["series"]:
        for row in a["rows"]:
            if row[0] > origin:
                row[1] = 99999
                row[4] = 0
        a["hand"] = 999
    for d in (changed,):
        before = forecast(data, origin, 7)
        after = forecast(d, origin, 7)
        assert before["series"] == after["series"]
        assert before["test"] == after["test"]
        assert len(before["folds"]) == 7
        for f in before["series"]:
            bands = f["selected"]["bands"]
            if bands is not None:
                assert np.all(np.diff(bands, axis=0) >= 0)
        assert paths(np.zeros(7), [0] * 21) is None


def test_metrics():
    a = score(np.array([0, 2]), np.array([1, 4]), 2)
    assert a["bias"] == a["wape"] == 1.5 and a["mase"] == 0.75
    b = score(np.zeros(3), np.ones(3))
    assert b["wape"] is b["bias"] is b["mase"] is None


def test_joint_paths():
    a = np.array([[0, 10, 0, 0, 0, 0, 0], [10, 0, 0, 0, 0, 0, 0]] * 4)
    p = paths(np.zeros(7), a.ravel().tolist())
    assert np.quantile(p.sum(1), 0.9) == 10
    assert np.quantile(p, 0.9, axis=0).sum() == 20


def fixture():
    t = day("2026-07-01")
    a = {
        "id": "A/L",
        "snapshot": "2026-07-01T08:00:00+05:30",
        "terms": "2026-06-25T00:00:00+05:30",
        "free": 70,
        "lead": 1,
        "pack": 6,
        "moq": 12,
        "cost": 5000,
        "volume": 1000,
        "cap": 100,
        "days": DAYS,
        "life": 0,
        "po": [["2026-06-28T00:00:00+05:30", t + 1, 20]],
        "supplier": "V",
        "maxUnits": 100,
        "eligible": True,
    }
    f = {"point": [50, 80, 0, 0, 0, 0, 0], "errors": [0] * 28}
    return {"hash": "h", "series": [a]}, {
        "source": "h",
        "end": t - 1,
        "horizon": 7,
        "series": [{"id": a["id"], "selected": f, "baseline": f, "mean28": 10}],
    }


def test_example():
    d, r = fixture()
    p = plan(d, r, dict(DEFAULT, budget=180000))
    a = p["lines"][0]
    assert [a[x] for x in ["ip", "target", "raw", "rounded", "qty"]] == [
        90,
        130,
        40,
        42,
        36,
    ]
    for q in (1, 6, 42, -6, 12.0, True):
        with pytest.raises(ValueError):
            validate([a], [q], p["config"])
    assert roundup(0, a) == 0 and roundup(1, a) == 12
    assert plan(d, r, dict(DEFAULT, budget=0))["lines"][0]["qty"] == 0
    for key, value in [
        ("days", []),
        ("cap", 10),
        ("cost", None),
        ("lead", 7),
        ("life", 1),
        ("snapshot", "2026-06-30T00:00:00Z"),
    ]:
        changed = copy.deepcopy(d)
        changed["series"][0][key] = value
        assert plan(changed, r, DEFAULT)["lines"][0]["qty"] == 0


@pytest.mark.parametrize("budget", [0, 70000, 130000, 500000])
def test_milp_oracle(budget):
    a = fixture()[0]["series"][0]
    lines = [dict(a, cap=30)] * 2
    cfg = dict(DEFAULT, budget=budget, space=31000)
    options = [[(0, 22), (12, 8), (18, 2)], [(0, 20), (12, 6), (18, 4)]]
    q, s = allocate(lines, options, cfg)
    validate(lines, q, cfg)
    optimum = min(
        x[1] + y[1]
        for x, y in itertools.product(*options)
        if (x[0] + y[0]) * 5000 <= budget and x[0] + y[0] <= 30
    )
    assert s["objective"] == pytest.approx(optimum)


def test_flow():
    d, r = fixture()
    a = dict(d["series"][0], free=10, po=[])
    x = replay([4, 8], [0, 0], a, [None, None], DEFAULT, r["end"] + 1)
    assert x["lost"] == 2 and x["terminal"] == 0 and x["fill"] == 10 / 12
    assert x["cost"] == 6 * DEFAULT["holding"] + 2 * DEFAULT["penalty"]
    x = replay([4, 8], [0, 0], a, [22, None], DEFAULT, r["end"] + 1)
    assert x["trace"][1][0] == 12 and x["terminal"] == 10
    x = replay([4, 8], [1, 0], a, [22, None], DEFAULT, r["end"] + 1)
    assert x["lost"] == 2 and x["outstanding"] == 12


def test_simulation():
    d, r = fixture()
    p = plan(d, r, DEFAULT)
    args = (r, p, "A/L", {"seed": 15, "delay": 2, "factor": 1.2})
    s = simulate(*args)
    assert simulate(*args) == s
    traces = [v["trace"] for v in s["policies"]]
    assert all([row[2] for row in t] == [row[2] for row in traces[0]] for t in traces)
