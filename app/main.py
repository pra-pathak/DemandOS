import csv
import io
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from typing import Literal

import numpy as np
from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictInt
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import store
from .data import day, digest, headers, ingest, iso, profile, require
from .evidence import answer
from .forecast import observed, score
from .inventory import simulate, validate
from .report import DEFAULT


@asynccontextmanager
async def lifespan(app):
    stop, thread = store.launch()
    app.state.demo = store.queue(
        "demo", {"demo": True, "horizon": 28, "target": "sales", "config": DEFAULT}
    )
    yield
    stop.set()
    thread.join(20)


app = FastAPI(title="DemandOS local", lifespan=lifespan, docs_url=None, redoc_url=None)
api = APIRouter(prefix="/api/v1")


@app.middleware("http")
async def session(req: Request, call_next):
    if req.method != "GET":
        if req.headers.get("x-demandos") != "local":
            return Response(status_code=403)
        if req.method != "DELETE" and (
            not req.headers.get("content-length", "").isdigit()
            or int(req.headers["content-length"]) > 25_000_000
            or "transfer-encoding" in req.headers
        ):
            return Response(status_code=413)
    token = req.cookies.get("dos") or secrets.token_urlsafe(32)
    req.state.owner = digest(token)
    res = await call_next(req)
    if "dos" not in req.cookies:
        res.set_cookie("dos", token, httponly=True, samesite="strict", max_age=7776000)
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'",
        }
    )
    return res


app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.exception_handler(RequestValidationError)
async def invalid(req, ex):
    return JSONResponse({"detail": "Check required fields, numbers and limits"}, 422)


@app.exception_handler(ValueError)
async def bad(req, ex):
    return JSONResponse({"detail": str(ex)}, 422)


class Policy(BaseModel):
    budget: int = Field(ge=0, le=10**11)
    space: int = Field(ge=0, le=10**11)
    service: float = Field(ge=0.5, le=0.99)
    maxUnits: int = Field(ge=0, le=10**6)
    holding: int = Field(ge=0, le=10**7)
    penalty: int = Field(ge=0, le=10**7)
    fee: int = Field(ge=0, le=10**7)


class Build(BaseModel):
    dataset: str | None = None
    origin: str | None = None
    horizon: Literal[7, 14, 28] = 28
    target: Literal["sales", "proxy"] = "sales"
    config: Policy = Policy(**DEFAULT)


class Upload(BaseModel):
    files: dict[str, str]
    name: str = Field(min_length=1, max_length=60)
    provider: str = Field(min_length=1, max_length=100)
    currency: str = Field(pattern="^[A-Z]{3}$")
    zone: str
    synthetic: bool = False
    authorized: bool = False
    mapping: dict[str, dict[str, str]] = Field(default_factory=dict)
    checksum: str = ""


class Draft(BaseModel):
    quantities: list[StrictInt]


class Review(Draft):
    reason: str = Field(max_length=250)


class Stress(BaseModel):
    key: str
    seed: int = Field(ge=0, le=1000000)
    factor: float = Field(ge=0.5, le=2)
    delay: int = Field(ge=0, le=7)


@api.get("/health/ready")
@api.get("/health/live")
def health():
    with store.connection() as db:
        db.execute("select 1")
    return {"ok": True}


@api.get("/workspace")
def workspace(req: Request):
    with store.connection() as db:
        rows = db.execute(
            "select id,kind,label,created from objects where owner=? order by created desc",
            (req.state.owner,),
        ).fetchall()
        jobs = db.execute(
            "select id,state,error from jobs where owner=? order by created desc",
            (req.state.owner,),
        ).fetchall()
    return {
        "demo": app.state.demo,
        "objects": [dict(r) for r in rows],
        "jobs": [dict(r) for r in jobs],
        "templates": headers,
    }


@api.post("/imports/{mode}")
def upload(mode: Literal["preview", "confirm"], r: Upload, req: Request):
    require(
        r.authorized and r.provider.strip() and r.name.strip(),
        "Permission and source required",
    )
    try:
        data = ingest(r.files, r.zone, r.mapping)
    except (csv.Error, KeyError, OSError):
        raise ValueError("Invalid CSV or timezone") from None
    h = digest(r.model_dump(exclude={"checksum"}))
    if mode == "preview":
        return {
            "checksum": h,
            "counts": data["counts"],
            "end": iso(data["end"]),
            "preview": [profile(a, data["end"]) for a in data["series"][:4]],
        }
    require(h == r.checksum, "Preview changed files again")
    data.update(
        name=r.name,
        currency=r.currency,
        provider=r.provider,
        synthetic=r.synthetic,
        permission="Local training, display and draft export attested",
        mapping=r.mapping,
        imported=time.time(),
    )
    label = r.name + " • " + h[:12]
    with store.connection() as db:
        try:
            uid = store.put(db, req.state.owner, "dataset", label, data)
        except sqlite3.IntegrityError:
            uid = db.execute(
                "select id from objects where owner=? and kind='dataset' and label=?",
                (req.state.owner, label),
            ).fetchone()[0]
    return {"dataset": uid}


@api.post("/runs", status_code=202)
def build(r: Build, req: Request):
    owner = req.state.owner
    if r.dataset:
        data = store.get(owner, "dataset", r.dataset)
        if r.origin:
            require(
                min(a["start"] for a in data["series"]) <= day(r.origin) <= data["end"],
                "Cutoff outside file",
            )
    elif r.origin:
        require("2025-01-01" <= r.origin <= "2026-06-30", "Cutoff outside demo")
    return {"id": store.queue(owner, dict(**r.model_dump(), demo=not r.dataset))}


def scope(req, uid):
    return "demo" if uid == app.state.demo else req.state.owner


def result(req, uid):
    return store.get(scope(req, uid), "run", uid)


@api.get("/runs/{uid}")
def read(uid: str, req: Request):
    with store.connection() as db:
        r = db.execute(
            "select state,error from jobs where owner=? and id=?",
            (scope(req, uid), uid),
        ).fetchone()
        if not r:
            raise HTTPException(404)
        if r["state"] != "ready":
            return dict(r)
    obj = result(req, uid)
    for f in obj["run"]["series"]:
        for k in ["selected", "baseline"]:
            if k in f:
                f[k].pop("errors")
    with store.connection() as db:
        rev = db.execute(
            "select id from objects where owner=? and kind='review' and label=?",
            (req.state.owner, uid),
        ).fetchone()
    if rev:
        obj["review"] = store.get(req.state.owner, "review", rev[0])
    return dict(state="ready", **obj)


@api.post("/runs/{uid}/simulate")
def scenario(uid: str, r: Stress, req: Request):
    obj = result(req, uid)
    require(any(a["id"] == r.key for a in obj["plan"]["lines"]))
    s = simulate(obj["run"], obj["plan"], r.key, r.model_dump(exclude={"key"}))
    with store.connection() as db:
        db.execute("begin immediate")
        if not db.execute("select 1 from objects where id=?", (uid,)).fetchone():
            raise HTTPException(404)
        try:
            store.put(
                db,
                req.state.owner,
                "simulation",
                uid + " " + digest(r.model_dump()),
                dict(run=uid, **s),
            )
        except sqlite3.IntegrityError:
            pass
    return s


@api.get("/simulations/{sid}")
def saved(sid: str, req: Request):
    return store.get(req.state.owner, "simulation", sid)


def check_draft(obj, quantities):
    p = obj["plan"]
    lines = p["lines"]
    require(any(not a["blocked"] for a in lines), "No supported lines")
    used = validate(lines, quantities, p["config"])
    changes = sum(q != line["qty"] for line, q in zip(lines, quantities))
    return {"used": used, "changes": changes}


@api.post("/runs/{uid}/review/preview")
def preview_review(uid: str, r: Draft, req: Request):
    return check_draft(result(req, uid), r.quantities)


@api.post("/runs/{uid}/review")
def review(uid: str, r: Review, req: Request):
    obj = result(req, uid)
    checked = check_draft(obj, r.quantities)
    if checked["changes"]:
        require(r.reason.strip(), "Overrides need a reason")
    record = dict(
        **r.model_dump(), **checked, at=time.time(), source=obj["run"]["source"]
    )
    with store.connection() as db:
        db.execute("begin immediate")
        if not db.execute("select 1 from objects where id=?", (uid,)).fetchone():
            raise HTTPException(404)
        try:
            store.put(db, req.state.owner, "review", uid, record)
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Already reviewed") from None
    return record


def safe(x):
    return (
        "'" + x
        if isinstance(x, str) and x.strip().startswith(("=", "+", "-", "@"))
        else x
    )


@api.get("/runs/{uid}/export")
def export(uid: str, req: Request):
    obj = read(uid, req)
    p = obj["plan"]
    rev = obj.get("review")
    require(rev, "Review before export")
    validate(p["lines"], rev["quantities"], p["config"])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "status",
            "source",
            "run",
            "hash",
            "date",
            "target",
            "sku_location",
            "supplier",
            "unit",
            "lead",
            "pack",
            "moq",
            "proposed",
            "reviewed",
            "currency",
            "unit_minor",
            "total_minor",
            "rationale",
            "note",
            "service",
            "budget_minor",
            "intake_milli",
        ]
    )
    for a, q in zip(p["lines"], rev["quantities"]):
        if a["blocked"]:
            continue
        w.writerow(
            map(
                safe,
                [
                    "DRAFT - NOT SUBMITTED",
                    "Synthetic" if obj["manifest"]["synthetic"] else "Imported",
                    uid,
                    rev["source"],
                    p["date"],
                    obj["run"]["target"],
                    a["id"],
                    a["supplier"],
                    a["unit"],
                    a["lead"],
                    a["pack"],
                    a["moq"],
                    a["qty"],
                    q,
                    obj["manifest"]["currency"],
                    a["cost"],
                    q * a["cost"],
                    a["reason"],
                    rev["reason"],
                    p["config"]["service"],
                    p["config"]["budget"],
                    p["config"]["space"],
                ],
            )
        )
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=demandos-draft.csv"},
    )


class Acknowledge(BaseModel):
    key: str
    reason: str = Field(min_length=1, max_length=220)


@api.post("/runs/{uid}/ack")
def acknowledge(uid: str, r: Acknowledge, req: Request):
    obj = result(req, uid)
    require(r.reason.strip() and any(a["id"] == r.key for a in obj["plan"]["lines"]))
    with store.connection() as db:
        db.execute("begin immediate")
        if not db.execute("select 1 from objects where id=?", (uid,)).fetchone():
            raise HTTPException(404)
        try:
            store.put(
                db,
                req.state.owner,
                "ack",
                uid + " " + r.key,
                dict(**r.model_dump(), at=time.time()),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Already acknowledged") from None
    return {"ok": True}


@api.get("/runs/{uid}/evidence")
def evidence(uid: str, key: str, topic: str, req: Request):
    return answer(result(req, uid), uid, key, topic)


@api.get("/runs/{uid}/monitor/{dataset}")
def monitor(uid: str, dataset: str, req: Request):
    obj = result(req, uid)
    run = obj["run"]
    data = store.get(req.state.owner, "dataset", dataset)
    require(
        obj["manifest"]["zone"] == data["zone"]
        and obj["manifest"]["synthetic"] == data["synthetic"]
    )
    actual = {a["id"]: a for a in data["series"]}
    out = []
    for f, line in zip(run["series"], obj["plan"]["lines"]):
        if f["id"] not in actual or "selected" not in f:
            continue
        a = actual[f["id"]]
        require(a["unit"] == line["unit"])
        y = observed(a, data["end"], run["target"])
        pairs = [
            (i, y[d]) for i in range(run["horizon"]) if (d := run["end"] + 1 + i) in y
        ]
        if pairs:
            ix, v = zip(*pairs)
            out.append(
                dict(
                    id=f["id"],
                    **{
                        k: score(np.array(v), np.array(f[k]["point"])[list(ix)])
                        for k in ["selected", "baseline"]
                    },
                )
            )
    return out


@api.delete("/workspace")
def purge(req: Request):
    with store.connection() as db:
        for table in ["objects", "jobs"]:
            db.execute(f"delete from {table} where owner=?", (req.state.owner,))
    res = Response(status_code=204)
    res.delete_cookie("dos")
    return res


app.include_router(api)
app.mount("/", StaticFiles(directory="web", html=True), name="web")
