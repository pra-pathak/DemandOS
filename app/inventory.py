import math
from datetime import date, datetime

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from .data import DAYS, iso, require
from .forecast import sample


def roundup(q, a):
    return math.ceil(max(q, a["moq"]) / a["pack"]) * a["pack"] if q > 0 else 0


def check_stock(a, t, H):
    if "snapshot" not in a or datetime.fromisoformat(a["snapshot"]).toordinal() != t:
        return "Missing or stale count"
    if not a.get("lead") or a["terms"] > a["snapshot"]:
        return "Verify supplier terms"
    if a["lead"] >= H:
        return "Extend horizon"
    if a["cost"] is None or not a["volume"]:
        return "Verify cost and volume"
    if any(o > a["snapshot"] or e <= t for o, e, q in a["po"]):
        return "Reconcile open receipts"
    if a["life"]:
        return "Requires lot review"


def validate(lines, quantities, cfg):
    require(len(lines) == len(quantities))
    cash = space = 0
    caps = {}
    for index, (a, q) in enumerate(zip(lines, quantities), 1):
        require(
            type(q) is int
            and q >= 0
            and (
                not q
                or (
                    not a.get("blocked")
                    and a["eligible"]
                    and q >= a["moq"]
                    and q % a["pack"] == 0
                    and q <= a["maxUnits"]
                )
            ),
            f"Invalid pack, minimum, eligibility or maximum on line {index} ({a.get('id', index)})",
        )
        if q:
            cash += q * a["cost"]
            space += q * a["volume"]
            s = a["supplier"]
            caps[s] = caps.get(s, 0) + q
            require(
                caps[s] <= a["cap"],
                f"Supplier capacity exceeded for {s} (limit {a['cap']} units)",
            )
    require(
        cash <= cfg["budget"],
        f"Purchase budget exceeded by {(cash - cfg['budget']) / 100:.2f}",
    )
    require(
        space <= cfg["space"],
        f"Intake exceeded by {(space - cfg['space']) / 1000:.3f} volume units",
    )
    return {"cash": cash, "space": space, "suppliers": caps}


def allocate(lines, options, cfg):
    suppliers = sorted({a["supplier"] for a in lines})
    n = len(lines)
    cols = []
    loss = []
    choices = []
    for i, (a, opts) in enumerate(zip(lines, options)):
        for q, c in opts:
            col = [0] * (n + 2 + len(suppliers))
            col[i] = 1
            col[n] = q * (a["cost"] or 0)
            col[n + 1] = q * (a["volume"] or 0)
            col[n + 2 + suppliers.index(a["supplier"])] = q
            cols.append(col)
            loss.append(c)
            choices.append((i, q))
    cap = {a["supplier"]: a.get("cap", 0) for a in lines if "cap" in a}
    constraint = LinearConstraint(
        csc_matrix(np.array(cols).T),
        [1] * n + [0] * (2 + len(suppliers)),
        [1] * n + [cfg["budget"], cfg["space"]] + [cap.get(s, 0) for s in suppliers],
    )
    res = milp(
        loss,
        integrality=1,
        bounds=Bounds(0, 1),
        constraints=constraint,
        options={"time_limit": 12, "mip_rel_gap": 0},
    )
    require(res.x is not None and res.status in [0, 1], "No feasible solver result")
    quantities = [0] * n
    for x, (i, q) in zip(res.x, choices):
        if x > 0.5:
            quantities[i] = q
    return quantities, {
        "status": "Optimal on grid" if res.status == 0 else "Time limit • feasible",
        "gap": res.mip_gap,
        "objective": res.fun,
    }


def plan(data, run, cfg):
    t = run["end"] + 1
    H = run["horizon"]
    lines = []
    options = []
    require(run["source"] == data["hash"])
    for src, f in zip(data["series"], run["series"]):
        a = {k: v for k, v in src.items() if k != "rows"}
        lines.append(a)
        opts = [(0, 0)]
        options.append(opts)
        a["blocked"] = check_stock(a, t, H)
        if "selected" not in f:
            a["blocked"] = "Under 56 valid observations"
        if a["blocked"]:
            continue
        sims = sample(f)
        if sims is None:
            a["blocked"] = "Insufficient calibration"
            continue
        L = a["lead"]
        P = L + 1
        inbound = sum(q for _, e, q in a["po"] if e < t + P)
        ip = a["free"] + inbound
        totals = sims[:, :P].sum(1)
        S = int(np.quantile(totals, cfg["service"], method="higher"))
        raw = max(0, S - ip)
        want = roundup(raw, a)
        stock = np.full(len(sims), a["free"])
        trajectory = []
        risk = np.zeros(len(stock), bool)
        for d in range(H):
            stock += sum(q for _, e, q in a["po"] if e == t + d)
            if d == L:
                net = stock - sims[:, d]
            stock -= sims[:, d]
            risk |= stock < 0
            stock = stock.clip(0)
            trajectory.append(
                [*np.quantile(stock, [0.1, 0.5, 0.9]).tolist(), float(risk.mean())]
            )
        eligible = DAYS[date.fromordinal(t).weekday()] in a["days"]
        limit = min(a["cap"], cfg["maxUnits"])
        a.update(
            ip=ip,
            inbound=inbound,
            later=sum(q for _, e, q in a["po"] if e >= t + P),
            target=S,
            expected=float(totals.mean()),
            raw=raw,
            rounded=want,
            eligible=eligible,
            maxUnits=limit,
            trajectory=trajectory,
            risk=trajectory[L][3],
            cover=float(a["free"] / sims.mean()) if sims.mean() else None,
            baseline=roundup(
                max(0, math.ceil(sum(f["baseline"]["point"][:P])) - ip), a
            ),
        )

        def loss(q, net=net):
            return float(
                (
                    np.maximum(0, -net - q) * cfg["penalty"]
                    + np.maximum(0, net + q) * cfg["holding"]
                ).mean()
            ) + cfg["fee"] * bool(q)

        opts[0] = (0, loss(0))
        if eligible:
            first = roundup(1, a)
            last = min(limit, want) // a["pack"] * a["pack"]
            if last >= first:
                steps = (last - first) // a["pack"]
                for j in sorted(
                    set(np.linspace(0, steps, min(51, steps + 1), dtype=int).tolist())
                ):
                    q = first + j * a["pack"]
                    opts.append((q, loss(q)))
    qty, solver = allocate(lines, options, cfg)
    used = validate(lines, qty, cfg)
    for a, q, opts in zip(lines, qty, options):
        a["qty"] = q
        a["reason"] = a["blocked"] or (
            "Outside order window"
            if not a["eligible"]
            else "Covered"
            if not a["rounded"]
            else "Target rounded to pack"
            if q == a["rounded"]
            else "Supplier or line limit"
            if opts[-1][0] < a["rounded"] and q == opts[-1][0]
            else "Shared constraints"
            if min(opts, key=lambda x: x[1])[0] > q
            else "Cost trade-off"
        )
    return {
        "date": iso(t),
        "config": cfg,
        "lines": lines,
        "solver": solver,
        "used": used,
    }


def optimize_line(stock, inbound, maximum, a, cfg, reference):
    """Evaluate feasible arrival-day choices using frozen planning draws only."""
    net = np.full(len(reference), stock)
    for j, receipt in enumerate(inbound):
        net = (net - reference[:, j]).clip(0) + receipt
    net -= reference[:, -1]
    first = roundup(1, a)
    steps = (maximum - first) // a["pack"]
    if steps < 0:
        return 0
    options = np.r_[
        0, first + np.linspace(0, steps, min(51, steps + 1), dtype=int) * a["pack"]
    ]
    balance = net[:, None].astype(float) + options
    losses = (
        np.maximum(0, -balance) * cfg["penalty"]
        + np.maximum(0, balance) * cfg["holding"]
    ).mean(0) + cfg["fee"] * (options > 0)
    return int(options[losses.argmin()])


def replay(demand, delays, a, targets, cfg, t, optimize=None):
    stock = a["free"]
    initial = stock
    due = {}
    cash = fees = holding = lost = sales = days = receipts = 0
    trace = []
    for _, e, q in a["po"]:
        due[e - t] = due.get(e - t, 0) + q
    initial_pipeline = sum(due.values())
    for i, d in enumerate(demand):
        arrival = due.pop(i, 0)
        stock += arrival
        receipts += arrival
        ip = stock + sum(q for eta, q in due.items() if eta <= i + a["lead"])
        order = 0
        if (
            targets[i] is not None
            and DAYS[date.fromordinal(t + i).weekday()] in a["days"]
        ):
            order = min(
                roundup(targets[i] - ip, a),
                a["maxUnits"] // a["pack"] * a["pack"],
                cfg["space"] // a["volume"] // a["pack"] * a["pack"],
            )
            if a["cost"]:
                order = min(order, cfg["budget"] // a["cost"] // a["pack"] * a["pack"])
            if order < a["moq"]:
                order = 0
        if order and optimize is not None:
            order = optimize(
                i,
                stock,
                tuple(due.get(i + j, 0) for j in range(1, a["lead"] + 1)),
                order,
            )
        if order:
            eta = i + a["lead"] + int(delays[i])
            due[eta] = due.get(eta, 0) + order
            cash += order * a["cost"]
            fees += cfg["fee"]
        filled = min(stock, int(d))
        stock -= filled
        sales += filled
        lost += int(d) - filled
        days += int(d > filled)
        holding += stock * cfg["holding"]
        trace.append([arrival, order, int(d), filled, stock])
    require(
        initial + receipts == sales + stock
        and initial_pipeline + sum(r[1] for r in trace) == receipts + sum(due.values())
        and sales + lost == sum(demand),
        "Flow mismatch",
    )
    return {
        "cost": holding + fees + lost * cfg["penalty"],
        "holding": holding,
        "fees": fees,
        "cash": cash,
        "lost": lost,
        "days": days,
        "service": 1 - days / len(demand),
        "fill": sales / (sales + lost) if sales + lost else None,
        "average": sum(r[-1] for r in trace) / len(trace),
        "terminal": stock,
        "outstanding": sum(due.values()),
        "trace": trace,
    }


def simulate(run, plan, key, stress):
    a = next(a for a in plan["lines"] if a["id"] == key)
    require(not a["blocked"], "Resolve stock and calibration warnings")
    f = next(x for x in run["series"] if x["id"] == key)
    cfg = plan["config"]
    H = run["horizon"]
    P = a["lead"] + 1
    draws = sample(f, seed=stress["seed"])
    base = sample(f, "baseline")
    require(base is not None, "Baseline calibration missing")
    delays = np.random.default_rng(stress["seed"] + 1).integers(
        0, stress["delay"] + 1, draws.shape
    )
    demand = (draws * stress["factor"]).round().astype(int)
    targets = {}
    for policy, distribution in [
        ("Fixed cover", None),
        ("Seasonal", base),
        ("Selected", sample(f)),
    ]:
        targets[policy] = [
            None
            if i + P > H
            else math.ceil(f["mean28"] * (P + 1))
            if distribution is None
            else int(
                np.quantile(
                    distribution[:, i : i + P].sum(1), cfg["service"], method="higher"
                )
            )
            for i in range(H)
        ]
    result = []
    reference = None
    from functools import lru_cache

    methods = [(name, values, None) for name, values in targets.items()]
    for name, planning in [("Seasonal", base), ("Selected", sample(f))]:

        @lru_cache(maxsize=4096)
        def cost_rule(i, stock, inbound, maximum, ref=planning):
            return optimize_line(stock, inbound, maximum, a, cfg, ref[:, i : i + P])

        methods.append((name + " + cost", targets[name], cost_rule))
    for policy, schedule, optimizer in methods:
        rows = [
            replay(d, delay, a, schedule, cfg, run["end"] + 1, optimizer)
            for d, delay in zip(demand, delays)
        ]
        costs = np.array([r["cost"] for r in rows])
        if reference is None:
            reference = costs

        def summary(vals):
            return (
                [float(np.mean(vals)), *np.quantile(vals, [0.1, 0.5, 0.9]).tolist()]
                if len(vals)
                else [None] * 4
            )

        metrics = {
            k: summary([r[k] for r in rows if r[k] is not None])
            for k in rows[0]
            if k != "trace"
        }
        result.append(
            {
                "policy": policy,
                "metrics": metrics,
                "delta": summary(costs - reference),
                "trace": rows[0]["trace"],
            }
        )
    return {"id": key, "stress": stress, "policies": result, "draws": len(draws)}
