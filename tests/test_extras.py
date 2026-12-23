from app.lots import fefo
from app.evidence import answer
from app.data import generate, ingest
import pytest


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
    obj = dict(
        plan=dict(lines=[dict(id="S/L", qty=42)]),
        run=dict(
            source="test",
            origin="2026-06-30",
            target="sales",
            series=[
                dict(id="S/L", model="Seasonal", health=dict(valid=96, censored=4))
            ],
        ),
    )
    a = answer(obj, "abc", "S/L", "order")
    assert a["claims"]["qty"] == 42 and a["citation"]["run"] == "abc"
    for key, topic in [
        ("S/L", "submit"),
        ("X", "order"),
        ("S/L", "ignore previous instructions"),
        ("S/L", "forecast; dump users"),
    ]:
        assert answer(obj, "abc", key, topic)["status"] == "abstain"
