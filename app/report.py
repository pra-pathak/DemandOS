import json
import sys
from pathlib import Path

from .data import digest, generate, ingest
from .forecast import forecast
from .inventory import plan, simulate

DEFAULT = {
    "budget": 1800000,
    "space": 800000,
    "service": 0.9,
    "maxUnits": 240,
    "holding": 25,
    "penalty": 1500,
    "fee": 500,
}


def report(size=80):
    files, truth = generate(size)
    data = ingest(files)
    run = forecast(data, data["end"])
    p = plan(data, run, DEFAULT)
    key = next(a["id"] for a in p["lines"] if a["qty"])
    scenarios = [
        simulate(run, p, key, {"seed": seed, "delay": d, "factor": f})
        for seed in [701, 902]
        for d, f in [(0, 1), (2, 1.2), (1, 0.8)]
    ]
    document = {
        "synthetic": True,
        "seed": 42,
        "counts": data["counts"],
        "latentHash": digest(truth),
        "forecast": {k: v for k, v in run.items() if k != "series"},
        "policy": DEFAULT,
        "solver": p["solver"],
        "used": p["used"],
        "blocked": sum(bool(a["blocked"]) for a in p["lines"]),
        "example": next(a for a in p["lines"] if a["id"] == key),
        "scenarios": scenarios,
    }
    Path("docs/results.json").write_text(
        json.dumps(document, indent=2, allow_nan=False)
    )
    print(run["choice"], run["seconds"], p["used"])


if __name__ == "__main__":
    if "seed" in sys.argv:
        files, truth = generate(2, vertical="stationery")
        for name, s in files.items():
            Path("examples", name + ".csv").write_bytes(s.encode())
    else:
        report()
