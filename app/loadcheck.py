"""Single-client loopback measurements on disposable synthetic workspaces."""

import tempfile
from time import perf_counter, sleep
from pathlib import Path
import json
import platform
import numpy as np
from fastapi.testclient import TestClient
from . import store
from .main import app
from .data import generate


def measure(client, size):
    prefix = "/api/v1/"
    files, _ = generate(size)
    body = dict(
        files=files,
        name="Load fixture",
        provider="DemandOS",
        zone="Asia/Kolkata",
        currency="INR",
        authorized=True,
        synthetic=True,
    )
    start = perf_counter()
    preview = (
        client.post(prefix + "imports/preview", json=body).raise_for_status().json()
    )
    data = (
        client.post(
            prefix + "imports/confirm", json=dict(**body, checksum=preview["checksum"])
        )
        .raise_for_status()
        .json()
    )
    committed = perf_counter()
    uid = client.post(prefix + "runs", json=data).raise_for_status().json()["id"]
    url = prefix + "runs/" + uid
    while perf_counter() - start < 600:
        result = client.get(url).raise_for_status().json()
        if result["state"] == "ready":
            break
        if result["state"] == "failed":
            raise RuntimeError(result["error"])
        sleep(0.25)
    else:
        raise TimeoutError()
    ready = perf_counter()
    times = []
    for _ in range(20):
        s = perf_counter()
        client.get(url).raise_for_status()
        times.append(perf_counter() - s)
    return dict(
        rows=preview["counts"]["sales_daily"],
        preview_commit_s=committed - start,
        queued_to_read_s=ready - committed,
        fit_s=result["run"]["seconds"],
        warm_read_p95_ms=float(np.percentile(times, 95) * 1000),
    )


def main():
    previous = store.ROOT
    try:
        with tempfile.TemporaryDirectory() as tmp:
            store.ROOT = Path(tmp)
            with TestClient(app, headers={"x-demandos": "local"}) as client:
                while client.get("/api/v1/runs/" + app.state.demo).json()["state"] in [
                    "queued",
                    "running",
                ]:
                    sleep(0.25)
                results = [measure(client, n) for n in (1, 10, 100)]
                doc = dict(
                    system=platform.system(),
                    cpu=platform.processor(),
                    python=platform.python_version(),
                    synthetic=True,
                    reads=20,
                    measurements=results,
                )
                Path("docs/load.json").write_text(json.dumps(doc, indent=2))
                print(results)
    finally:
        store.ROOT = previous


if __name__ == "__main__":
    main()
