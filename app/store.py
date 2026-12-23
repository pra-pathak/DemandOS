import json
import os
import secrets
import sqlite3
import threading
import time
import zlib
from contextlib import contextmanager
from pathlib import Path

from fastapi import HTTPException

from .data import day, generate, ingest
from .forecast import forecast
from .inventory import plan

ROOT = Path(os.environ.get("DEMANDOS_STATE", "state"))


@contextmanager
def connection():
    ROOT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(ROOT / "local.db", timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("pragma secure_delete=ON")
    try:
        with db:
            yield db
    finally:
        db.close()


def init():
    with connection() as db:
        db.executescript("""
  CREATE TABLE IF NOT EXISTS objects(
   id TEXT PRIMARY KEY,owner TEXT NOT NULL,kind TEXT NOT NULL,
   created REAL NOT NULL,label TEXT NOT NULL,payload BLOB NOT NULL,
   UNIQUE(owner,kind,label));
  CREATE INDEX IF NOT EXISTS workspace ON objects(owner,created);
  CREATE TABLE IF NOT EXISTS jobs(
   id TEXT PRIMARY KEY,owner TEXT NOT NULL,request TEXT NOT NULL,state TEXT NOT NULL,
   created REAL NOT NULL,attempt INTEGER DEFAULT 0,error TEXT,
   UNIQUE(owner,request));
  UPDATE jobs SET state=CASE WHEN attempt<3 THEN 'queued' ELSE 'failed' END WHERE state='running';
  """)
        cleanup(db)


def cleanup(db):
    for table in ["objects", "jobs"]:
        db.execute(
            f"delete from {table} where owner != ? and created < ?",
            ("demo", time.time() - 90 * 86400),
        )


def put(db, owner, kind, label, obj, uid=None):
    uid = uid or secrets.token_hex(16)
    db.execute(
        "insert into objects values(?,?,?,?,?,?)",
        (
            uid,
            owner,
            kind,
            time.time(),
            label,
            zlib.compress(json.dumps(obj, allow_nan=False).encode()),
        ),
    )
    return uid


def get(owner, kind, uid):
    with connection() as db:
        r = db.execute(
            "select payload from objects where owner=? and kind=? and id=?",
            (owner, kind, uid),
        ).fetchone()
        if not r:
            raise HTTPException(404, "Unavailable")
        return json.loads(zlib.decompress(r[0]))


def queue(owner, request):
    req = json.dumps(dict(request, engine="1.1"), sort_keys=True)
    with connection() as db:
        db.execute(
            "insert or ignore into jobs(id,owner,request,state,created) values(?,?,?,'queued',?)",
            (secrets.token_hex(16), owner, req, time.time()),
        )
        row = db.execute(
            "select id,state,attempt from jobs where owner=? and request=?",
            (owner, req),
        ).fetchone()
        if row["state"] == "failed" and row["attempt"] < 3:
            db.execute(
                "update jobs set state='queued',error=null where id=?", (row["id"],)
            )
        return row["id"]


def calculate(owner, r):
    if r.get("demo"):
        data = ingest(generate(8)[0])
        data.update(
            name="Market Street",
            currency="INR",
            synthetic=True,
            provider="DemandOS • seed 42",
        )
    else:
        data = get(owner, "dataset", r["dataset"])
    run = forecast(
        data,
        day(r["origin"]) if r.get("origin") else data["end"],
        r["horizon"],
        r["target"],
    )
    p = plan(data, run, r["config"])
    public = {k: v for k, v in data.items() if k != "series"}
    return {"manifest": public, "run": run, "plan": p, "dataset": r.get("dataset")}


def work(stop):
    next_cleanup = time.time() + 3600
    while not stop.wait(0.25):
        with connection() as db:
            if time.time() > next_cleanup:
                cleanup(db)
                db.commit()
                next_cleanup = time.time() + 3600
            db.execute("begin immediate")
            row = db.execute(
                "select * from jobs where state='queued' order by created limit 1"
            ).fetchone()
            if not row:
                continue
            uid = row["id"]
            owner = row["owner"]
            db.execute(
                "update jobs set state='running',attempt=attempt+1 where id=?", (uid,)
            )
        try:
            result = calculate(owner, json.loads(row["request"]))
            with connection() as db:
                if db.execute(
                    "update jobs set state='ready' where id=? and owner=?", (uid, owner)
                ).rowcount:
                    put(db, owner, "run", uid, result, uid)
        # Isolate the job boundary so one model failure cannot stop all later jobs.
        except Exception as exc:  # noqa: BLE001
            with connection() as db:
                db.execute(
                    "update jobs set state='failed',error=? where id=?",
                    (type(exc).__name__, uid),
                )


def launch():
    init()
    stop = threading.Event()
    thread = threading.Thread(target=work, args=(stop,), daemon=True)
    thread.start()
    return stop, thread
