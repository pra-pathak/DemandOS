import time

from fastapi.testclient import TestClient

from app import store
from app.data import generate
from app.main import app, safe


def test_isolation_and_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    base = "/api/v1/"
    h = {"x-demandos": "local"}
    with TestClient(app, headers=h) as client:
        other = TestClient(app, headers=h)
        body = {
            "files": generate(1, vertical="stationery")[0],
            "provider": "fixture",
            "name": "Stationery",
            "currency": "INR",
            "zone": "Asia/Kolkata",
            "synthetic": True,
        }

        def post(path, b):
            return client.post(base + path, json=b)

        assert post("imports/preview", body).status_code == 422
        body["authorized"] = True
        body["checksum"] = post("imports/preview", body).json()["checksum"]
        assert post("imports/confirm", dict(body, name="different")).status_code == 422
        dataset = post("imports/confirm", body).json()["dataset"]
        assert post("imports/confirm", body).json()["dataset"] == dataset
        assert other.post(base + "runs", json={"dataset": dataset}).status_code == 404
        request = {"dataset": dataset, "horizon": 14}
        uid = post("runs", request).json()["id"]
        assert post("runs", request).json()["id"] == uid
        path = "runs/" + uid
        assert other.get(base + path).status_code == 404
        for _ in range(300):
            obj = client.get(base + path).json()
            if obj["state"] == "ready":
                break
            time.sleep(0.1)
        assert obj["state"] == "ready"
        assert client.get(base + path + "/export").status_code == 422
        q = [a["qty"] for a in obj["plan"]["lines"]]
        review = {"quantities": q, "reason": "=unsafe"}
        preview_path = path + "/review/preview"
        checked = post(preview_path, {"quantities": q}).json()
        assert checked["changes"] == 0 and checked["used"] == obj["plan"]["used"]
        assert post(preview_path, {"quantities": [1] * len(q)}).status_code == 422
        assert (
            other.post(base + preview_path, json={"quantities": q}).status_code == 404
        )
        assert client.get(base + path + "/export").status_code == 422
        assert post(path + "/review", review).status_code == 200
        assert post(path + "/review", review).status_code == 409
        assert "'=unsafe" in client.get(base + path + "/export").text
        assert other.get(base + path + "/export").status_code == 404
        assert client.get(base + path + "/monitor/" + dataset).json() == []
        assert client.delete(base + "workspace").status_code == 204
        assert client.get(base + path).status_code == 404
        with store.connection() as db:
            assert (
                db.execute(
                    "select count(*) from objects where owner!='demo'"
                ).fetchone()[0]
                == 0
            )


def test_recovery(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    store.init()
    store.queue("local", {"test": True})
    with store.connection() as db:
        db.execute("update jobs set state='running'")
    store.init()
    with store.connection() as db:
        assert db.execute("select state from jobs").fetchone()[0] == "queued"
    assert safe(" +formula") == "' +formula"
