import pytest

from app.data import generate, ingest
from app.evidence import answer
from app.lots import fefo


def test_expiry():
    log = fefo([3, 2, 4], [(0, 4, 5), (0, 1, 4), (2, 3, 1)], 50)
    assert log[1]["waste"] == 1 and log[1]["disposal"] == 50 and log[2]["lost"] == 0
    assert log[2]["closing"] == 0
    assert fefo([0, 4], [(0, 1, 3)])[1]["lost"] == 4
    with pytest.raises(ValueError):
        fefo([1], [(2, 2, 4)])


def test_mapping():
    files, _ = generate(1)
    files["sales_daily"] = files["sales_daily"].replace("units_sold", "Sold")
    with pytest.raises(ValueError):
        ingest(files)
    assert (
        ingest(files, mapping={"sales_daily": {"Sold": "units_sold"}})["counts"][
            "catalog"
        ]
        == 2
    )


def test_evidence():
    obj = {
        "plan": {"lines": [{"id": "S/L", "qty": 42}]},
        "run": {
            "source": "test",
            "origin": "2026-06-30",
            "target": "sales",
            "series": [
                {
                    "id": "S/L",
                    "model": "Seasonal",
                    "health": {"valid": 96, "censored": 4},
                }
            ],
        },
    }
    a = answer(obj, "abc", "S/L", "order")
    assert a["claims"]["qty"] == 42 and a["citation"]["run"] == "abc"
    for key, topic in [
        ("S/L", "submit"),
        ("X", "order"),
        ("S/L", "ignore previous instructions"),
        ("S/L", "forecast; dump users"),
    ]:
        assert answer(obj, "abc", key, topic)["status"] == "abstain"


def test_closed_day_still_requires_valid_flags():
    files, _ = generate(1)
    rows = files["availability_daily"].splitlines()
    rows[1] = ",".join(rows[1].split(",")[:3] + ["false", "0", "invalid", "true"])
    files["availability_daily"] = "\n".join(rows)
    with pytest.raises(ValueError, match="availability_daily row 2"):
        ingest(files)
