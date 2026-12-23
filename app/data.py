import csv
import hashlib
import io
import json
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import numpy as np

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def day(s):
    return date.fromisoformat(s).toordinal()


def iso(d):
    return date.fromordinal(d).isoformat()


def require(test, msg="Invalid field"):
    if not test:
        raise ValueError(msg)


def number(x, scale=1):
    v = Decimal(x) * scale
    require(
        v.is_finite() and 0 <= v <= 100000000 and v == int(v),
        "Invalid quantity or precision",
    )
    return int(v)


def yes(s):
    require(s.lower() in ["true", "false", "1", "0"])
    return s.lower() in ["true", "1"]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


headers = {
    "catalog": "sku_id sku_name category location_id supplier_id unit pack_size moq_units unit_cost unit_price storage_volume shelf_life_days active_from",
    "sales_daily": "date sku_id location_id units_sold returns_units known_price promo recorded_at",
    "availability_daily": "date sku_id location_id store_open availability_fraction stockout_flag coverage_complete",
    "inventory_snapshot": "snapshot_at sku_id location_id on_hand_units committed_units damaged_units",
    "purchase_orders": "po_id sku_id location_id supplier_id ordered_at expected_receipt_at ordered_units received_units status",
    "supplier_constraints": "supplier_id sku_id location_id lead_days pack_size moq_units allowed_order_days capacity_units recorded_at",
}


def ingest(files, zone="Asia/Kolkata", mapping=None):
    mapping = mapping or {}
    tz = ZoneInfo(zone)

    def stamp(s):
        t = datetime.fromisoformat(s)
        require(t.tzinfo is not None, "Timezone offset required")
        return t.astimezone(tz)

    items = {}
    counts = {}
    caps = {}
    units = {}
    require(
        {"catalog", "sales_daily"} <= files.keys() <= headers.keys(),
        "Supply catalog and sales_daily plus optional standard files",
    )
    for name, fields in headers.items():
        if name not in files:
            continue
        reader = csv.DictReader(io.StringIO(files[name].lstrip("\ufeff")), strict=True)
        reader.fieldnames = [
            mapping.get(name, {}).get(v, v) for v in reader.fieldnames or []
        ]
        require(
            sorted(reader.fieldnames or []) == sorted(fields.split()),
            name + " headers must match template",
        )
        seen = set()
        for n, r in enumerate(reader, 2):
            try:
                require(
                    n <= 150001
                    and None not in r
                    and all(v is not None and len(v) <= 128 for v in r.values())
                )
                sku, loc = r["sku_id"], r["location_id"]
                require(sku.strip() and loc.strip() and "/" not in sku + loc)
                k = sku + "/" + loc
                key = (k, r.get("date"), r.get("po_id"))
                require(key not in seen, "Duplicate key")
                seen.add(key)
                if name == "catalog":
                    pack = number(r["pack_size"])
                    vol = (
                        number(r["storage_volume"], 1000)
                        if r["storage_volume"]
                        else None
                    )
                    require(
                        pack
                        and r["unit"]
                        and r["supplier_id"]
                        and units.setdefault(sku, r["unit"]) == r["unit"]
                    )
                    items[k] = {
                        "id": k,
                        "name": r["sku_name"],
                        "category": r["category"],
                        "unit": r["unit"],
                        "supplier": r["supplier_id"],
                        "pack": pack,
                        "moq": number(r["moq_units"]),
                        "cost": number(r["unit_cost"], 100) if r["unit_cost"] else None,
                        "price": number(r["unit_price"], 100)
                        if r["unit_price"]
                        else None,
                        "volume": vol,
                        "start": day(r["active_from"]),
                        "life": number(r["shelf_life_days"] or "0"),
                        "sales": {},
                        "avail": {},
                        "po": [],
                    }
                    continue
                a = items[k]
                require(r.get("supplier_id", a["supplier"]) == a["supplier"])
                if "date" in r:
                    d = day(r["date"])
                    require(d >= a["start"] and iso(d) == r["date"])
                    if name == "sales_daily":
                        t = stamp(r["recorded_at"]).toordinal()
                        require(t >= d)
                        a["sales"][d] = [
                            number(r["units_sold"]),
                            t,
                            number(r["returns_units"] or "0"),
                            number(r["known_price"], 100) if r["known_price"] else None,
                            yes(r["promo"]) if r["promo"] else None,
                        ]
                    else:
                        f = Decimal(r["availability_fraction"])
                        require(0 <= f <= 1)
                        complete = yes(r["coverage_complete"])
                        opened = yes(r["store_open"])
                        stockout = yes(r["stockout_flag"])
                        a["avail"][d] = (
                            "unknown"
                            if not complete
                            else "closed"
                            if not opened
                            else "censored"
                            if stockout or f < 1
                            else "open"
                        )
                elif name == "inventory_snapshot":
                    h, c, b = [
                        number(r[x + "_units"])
                        for x in ["on_hand", "committed", "damaged"]
                    ]
                    require(h >= c + b, "Stock below reservations and damage")
                    a.update(
                        snapshot=stamp(r["snapshot_at"]).isoformat(),
                        hand=h,
                        reserved=c,
                        damage=b,
                        free=h - c - b,
                    )
                elif name == "supplier_constraints":
                    lead = number(r["lead_days"])
                    days = r["allowed_order_days"].split("|")
                    cap = number(r["capacity_units"])
                    require(
                        1 <= lead <= 365
                        and set(days) <= set(DAYS)
                        and caps.setdefault(a["supplier"], cap) == cap
                        and a["pack"] == number(r["pack_size"])
                        and a["moq"] == number(r["moq_units"])
                    )
                    a.update(
                        lead=lead,
                        days=days,
                        cap=cap,
                        terms=stamp(r["recorded_at"]).isoformat(),
                    )
                else:
                    o, e = stamp(r["ordered_at"]), stamp(r["expected_receipt_at"])
                    q, u = number(r["ordered_units"]), number(r["received_units"])
                    require(
                        r["po_id"]
                        and e >= o
                        and q >= u
                        and r["status"]
                        in [
                            "cancelled",
                            ("received" if q == u else "partial" if u else "open"),
                        ]
                    )
                    if r["status"] != "cancelled" and q > u:
                        a["po"].append([o.isoformat(), e.toordinal(), q - u])
            except (ValueError, ArithmeticError, KeyError, TypeError) as ex:
                raise ValueError(
                    f"{name} row {n}: "
                    + (
                        str(ex)
                        if type(ex) is ValueError
                        and len(ex.args)
                        and str(ex).startswith(
                            ("Duplicate", "Stock", "Invalid quantity", "Timezone")
                        )
                        else "check values and references"
                    )
                ) from None
        counts[name] = len(seen)
    require(
        items and counts["sales_daily"] and len(items) <= 250,
        "Require sales and 1–250 series",
    )
    end = max(max(a["sales"], default=0) for a in items.values())
    for a in items.values():
        require(0 <= end - a["start"] <= 3650, "Check active dates and history range")
        a["rows"] = [
            [d, *v, a["avail"].get(d, "unverified")]
            for d, v in sorted(a.pop("sales").items())
        ]
        a.pop("avail")
    return {
        "series": list(items.values()),
        "counts": counts,
        "end": end,
        "hash": digest(files) if not mapping else digest([files, mapping]),
        "zone": zone,
    }


def profile(a, end):
    rows = [r for r in a["rows"] if r[0] <= end and r[2] <= end]
    return {
        "valid": sum(r[-1] != "unknown" for r in rows),
        "missing": max(0, end - a["start"] + 1 - len(rows)),
        "zeros": sum(r[1] == 0 and r[-1] == "open" for r in rows),
        "censored": sum(r[-1] == "censored" for r in rows),
        "unknown": sum(r[-1] == "unknown" for r in rows),
        "late": sum(r[2] > r[0] for r in rows),
        "returns": sum(r[3] for r in rows),
    }


def generate(size=80, seed=42, vertical="grocery"):
    rng = np.random.default_rng(seed)
    streams = {k: io.StringIO() for k in headers}
    writers = {k: csv.writer(s, lineterminator="\n") for k, s in streams.items()}
    for k, h in headers.items():
        writers[k].writerow(h.split())
    truth = {}
    end = day("2026-06-30")
    for i in range(size):
        cat = ["Staples", "Snacks", "Drinks", "Pantry"][i % 4]
        name = (
            [
                "Basmati rice",
                "Masala chips",
                "Lime soda",
                "Chana dal",
                "Wheat flour",
                "Oat biscuits",
                "Mango juice",
                "Ground coffee",
            ][i % 8]
            + " "
            + str(i // 8 + 1)
        )
        if vertical != "grocery":
            cat, name = "Stationery", "Notebook " + str(i + 1)
        for loc in ["North", "South"]:
            sku = f"S{i + 1:03}"
            supplier = "V" + str(i % 5 + 1)
            pack = [6, 12, 4][i % 3]
            cost = 20 + i % 35
            base = 0.35 if i % 9 == 8 else 6 + i % 17
            lead = 2 + i % 4
            start = end - (24 if i % 40 == 39 else 545)
            writers["catalog"].writerow(
                [
                    sku,
                    name,
                    cat,
                    loc,
                    supplier,
                    "each",
                    pack,
                    pack * 2,
                    cost,
                    cost + 15,
                    1,
                    "",
                    iso(start),
                ]
            )
            writers["supplier_constraints"].writerow(
                [
                    supplier,
                    sku,
                    loc,
                    lead,
                    pack,
                    pack * 2,
                    "|".join(DAYS),
                    600,
                    iso(start) + "T01:00Z",
                ]
            )
            stock = int(base * 6)
            queue = []
            latent = []
            for d in range(start, end + 1):
                stock += sum(q for eta, q in queue if eta == d)
                queue = [p for p in queue if p[0] > d]
                if stock + sum(q for _, q in queue) < base * (lead + 1):
                    queue.append(
                        (
                            d + lead + int(rng.random() < 0.12),
                            int(np.ceil(3 * base / pack)) * pack,
                        )
                    )
                promo = d % 37 == 0
                opened = d % 121 != 0
                demand = (
                    int(
                        rng.poisson(
                            base
                            * (
                                1
                                + 0.45 * (date.fromordinal(d).weekday() > 4)
                                + 0.8 * promo
                                + 0.6 * (d % 90 == 0)
                                + 0.2 * (d - start) / 545
                            )
                        )
                    )
                    * opened
                )
                latent.append(demand)
                sold = min(stock, demand)
                stock -= sold
                if rng.random() < 0.012 and d != end:
                    continue
                writers["sales_daily"].writerow(
                    [iso(d), sku, loc, sold, 0, cost + 15, promo, iso(d) + "T17:00Z"]
                )
                writers["availability_daily"].writerow(
                    [iso(d), sku, loc, opened, int(stock > 0), stock == 0, True]
                )
            truth[sku + "/" + loc] = latent
            stock += sum(q for eta, q in queue if eta == end + 1)
            writers["inventory_snapshot"].writerow(
                [iso(end + 1) + "T03:00Z", sku, loc, stock, min(1, stock), 0]
            )
            for j, (eta, q) in enumerate(queue):
                if eta > end + 1:
                    writers["purchase_orders"].writerow(
                        [
                            str(j),
                            sku,
                            loc,
                            supplier,
                            iso(eta - lead) + "T01:00Z",
                            iso(eta) + "T01:00Z",
                            q,
                            0,
                            "open",
                        ]
                    )
    return {k: s.getvalue() for k, s in streams.items()}, truth
