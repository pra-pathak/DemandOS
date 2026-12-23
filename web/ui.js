const $ = (s) => document.querySelector(s),
  esc = (x) =>
    String(x ?? "—").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const pages = [
  "Overview",
  "Forecasts",
  "Models",
  "Inventory",
  "Replenishment",
  "Simulator",
  "Alerts",
  "Imports",
  "Catalog",
  "Settings",
];
const icons = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M2 18l7-8 4 4 8-10m-6 0h6v6",
  "M4 20v-7m7 7V4m7 16V8",
  "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5m-9 5v10",
  "M2 3h3l3 13h11l3-9H6M9 20h1m7 0h1",
  "M4 6h5m4 0h7M4 18h9m4 0h3M9 4v4h4V4zM13 16v4h4v-4z",
  "M4 17h16l-2-4V9a6 6 0 0 0-12 0v4zM10 21h4",
  "M12 16V3m-6 6 6-6 6 6M4 15v6h16v-6",
  "M4 3h16v18H4zM8 3v18m4-13h5m-5 4h5",
  "M12 3a9 9 0 1 0 .01 0M12 9a3 3 0 1 0 .01 0",
];
let ws,
  obj,
  run,
  p,
  lines,
  uid,
  idx = 0,
  page,
  loc = "",
  draft = [],
  sim,
  preview,
  jobToken = 0;
const fmt = (n) =>
    n == null
      ? "—"
      : Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 }),
  pct = (n) => (n == null ? "—" : fmt(n * 100) + "%"),
  money = (n) =>
    n == null
      ? "—"
      : (obj.manifest.currency == "INR" ? "₹" : obj.manifest.currency + " ") +
        fmt(n / 100);
const tag = (x, c = "") => `<span class="tag ${c}">${esc(x)}</span>`,
  btn = (x, action, c = "") =>
    `<button class="${c}" data-action="${action}">${x}</button>`;
const card = (head, body) =>
  `<section class="card">${head ? "<h2>" + head + "</h2>" : ""}${body}</section>`;
const tiles = (...rows) =>
  `<div class="tiles">${rows.map(([a, b, c]) => `<div class="tile"><div class="muted">${a}</div><strong>${b}</strong><small>${c}</small></div>`).join("")}</div>`;
const table = (h, rows) =>
  `<div class="scroll"><table><thead><tr>${h
    .split("|")
    .map((t) => "<th>" + t + "</th>")
    .join(
      "",
    )}</tr></thead><tbody>${rows.map((r) => "<tr>" + r.map((x) => "<td>" + (x ?? "—") + "</td>").join("") + "</tr>").join("")}</tbody></table>${rows.length ? "" : "<p>No matching records.</p>"}</div>`;
const select = (id, opts, current) =>
  `<select aria-label="${id}" id="${id}">${opts.map(([v, t]) => `<option value="${esc(v)}" ${v == current ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
const field = (name, title, value, type = "number", step = "any") =>
  `<label>${title}<input id="${name}" type="${type}" step="${step}" value="${esc(value)}"></label>`;
const val = (id) => $("#" + id).value;
const title = (name, desc, actions = "") =>
  `<div class="heading"><div><h1>${name}</h1><p>${desc}</p></div>${actions}</div>`;
const visible = () => lines.filter((a) => !loc || a.id.split("/")[1] === loc);
const datasets = () =>
  ws.objects.filter((o) => o.kind == "dataset").map((o) => [o.id, o.label]);
const item = (a) =>
  btn(esc(a.name), "item-" + lines.indexOf(a), "link") +
  "<small>" +
  esc(a.id) +
  "</small>";
const notice = (x) => ($("#notice").textContent = x);
async function api(path, data, method) {
  const r = await fetch("/api/v1/" + path, {
    method: method || (data ? "POST" : "GET"),
    headers: { "Content-Type": "application/json", "X-DemandOS": "local" },
    body: data ? JSON.stringify(data) : undefined,
  });
  if (r.status == 204) return;
  const json = await r.json();
  if (!r.ok) throw Error(json.detail || "Request failed");
  return json;
}
const guard =
  (f) =>
  async (...args) => {
    try {
      await f(...args);
    } catch (e) {
      notice(e.message);
      window.scrollTo(0, 0);
    }
  };
let previewTimer,
  reviewNote = "",
  previewVersion = 0;
async function load(id) {
  obj = null;
  reviewNote = "";
  clearTimeout(previewTimer);
  const token = ++jobToken;
  const workspace = await api("workspace");
  if (token !== jobToken) return;
  ws = workspace;
  uid = id || ws.demo;
  let ready;
  $("#top").innerHTML = "";
  $("article").innerHTML =
    "<h1>Preparing your forecast…</h1><p>Backtesting seven time windows and checking order constraints.</p><progress></progress>";
  while (true) {
    const data = await api("runs/" + uid);
    if (token !== jobToken) return;
    if (data.state === "ready") {
      ready = data;
      break;
    }
    if (data.state === "failed") {
      $("article").innerHTML = title(
        "Run failed",
        esc(data.error),
        btn("Return to demo", "demo"),
      );
      return;
    }
    await new Promise((r) => setTimeout(r, 750));
  }
  const latest = await api("workspace");
  if (token !== jobToken) return;
  ws = latest;
  obj = ready;
  run = obj.run;
  p = obj.plan;
  lines = p.lines;
  draft = obj.review?.quantities.slice() || lines.map((a) => a.qty);
  idx = Math.max(
    0,
    lines.findIndex((a) => a.qty > 0),
  );
  loc = "";
  sim = null;
  notice("");
  render();
}
function chart(f) {
  if (!f.selected)
    return "<p>Forecast withheld. At least 56 valid observations are required.</p>";
  const date = (d) =>
    new Date(Date.parse(run.origin) + d * 86400000).toISOString().slice(0, 10);
  const history = Array.from({ length: 28 }, (_, i) =>
    f.history.find((r) => r[0] === date(i - 27)),
  );
  const values = history.map((r) => (r && r[2] != "unknown" ? r[1] : null));
  const [lo, center, hi] = f.selected.bands || [[], f.selected.point, []];
  const max = Math.max(
      4,
      Math.ceil(Math.max(...values, ...hi, ...center) / 4) * 4,
    ),
    x = (i) => 42 + (i * 636) / (27 + center.length),
    y = (v) => 217 - (v * 176) / max;
  const path = (arr, offset) =>
    arr
      .map((v, i) =>
        v == null
          ? ""
          : (i && arr[i - 1] != null ? "L" : "M") + x(i + offset) + "," + y(v),
      )
      .join(" ");
  const polygon = hi
    .map((v, i) => [x(i + 28), y(v)])
    .concat(lo.map((v, i) => [x(i + 28), y(v)]).reverse())
    .join(" ");
  return `<div class="flex legend"><span><i style="background:#21443f"></i>Actual sales</span><span><i style="background:#119678"></i>${hi.length ? "P50" : "Point estimate"}</span>${hi.length ? '<span><i style="background:#bceadb;height:10px"></i>P10–P90</span>' : "Low calibration data"}<span>● Censored</span></div>
 <div class="chartwrap"><svg role="img" aria-label="Daily sales and forecast in ${esc(lines[idx].unit)}" class="chart" viewBox="0 0 700 254" font-size="12" fill="#708580">
 ${[0, 1, 2, 3, 4].map((i) => `<path d="M42 ${y((i * max) / 4)}H680" stroke="#e5ecea"/><text x="31" y="${y((i * max) / 4) + 4}" text-anchor="end">${fmt((i * max) / 4)}</text>`).join("")}
 <polygon points="${polygon}" fill="#c6eee1"/><path d="${path(values, 0)}" stroke="#21443f" fill="none" stroke-width="2.5"/><path d="${path(center, 28)}" stroke="#119678" stroke-width="2.6" fill="none"/>
 <path d="M${x(27.5)} 27V217" stroke="#829c97" stroke-dasharray="4 4"/><text x="${x(27.5)}" y="16" text-anchor="middle">Cutoff · ${run.origin.slice(5)}</text>
 ${values
   .concat(center)
   .map((v, i) =>
     v == null
       ? ""
       : `<circle cx="${x(i)}" cy="${y(v)}" r="4" fill="${history[i]?.[2] == "censored" ? "#dc9237" : "transparent"}"><title>${date(i - 27)} · ${fmt(v)} ${history[i]?.[2] || "forecast"}</title></circle>`,
   )
   .join("")}
 ${Array.from({ length: 4 + center.length / 7 }, (_, i) => `<text x="${x(i * 7)}" y="241" text-anchor="middle">${date(i * 7 - 27).slice(5)}</text>`).join("")}</svg></div>`;
}
function explorer() {
  const f = run.series[idx];
  return card(
    "",
    `<div class="row"><h2>Sales & forecast</h2>${select(
      "pick",
      visible().map((a) => [lines.indexOf(a), a.name + " · " + a.id]),
      idx,
    )}</div>${chart(f)}<div class="row"><small>${esc(lines[idx].unit)} / day · ${f.model} · ${run.horizon} days</small>${btn("View evidence →", "item-" + idx, "link")}</div>`,
  );
}
function alerts(a) {
  let f = run.series[lines.indexOf(a)];
  return (
    a.blocked ||
    (a.risk >= 0.5
      ? "Shortage risk " + pct(a.risk)
      : a.cover > 28
        ? "Over 28 days of cover"
        : Math.abs(f.test?.bias) > 0.2
          ? "Test bias " + pct(f.test.bias)
          : null)
  );
}
function overview() {
  const flagged = visible()
      .filter(alerts)
      .sort((a, b) => (b.risk || 0) - (a.risk || 0)),
    ordered = lines.filter((a) => a.qty);
  return (
    title(
      "Planning overview",
      "Review sales and stock for " + p.date + " · " + esc(obj.manifest.zone),
      btn("Review draft →", "Replenishment"),
    ) +
    tiles(
      [
        "Forecasts ready",
        run.series.filter((f) => f.selected).length + " / " + lines.length,
        "All product locations",
      ],
      [
        "Draft purchase",
        money(obj.review?.used.cash ?? p.used.cash),
        "Budget " + money(p.config.budget),
      ],
      [
        "Suggested lines",
        ordered.length,
        fmt(ordered.reduce((s, a) => s + a.qty, 0)) +
          " units across all locations",
      ],
      ["Needs attention", flagged.length, "In current location filter"],
    ) +
    '<div class="grid">' +
    explorer() +
    card(
      "",
      `<div class="row"><h2>Watchlist</h2>${btn("All alerts", "Alerts", "link")}</div>${
        flagged
          .slice(0, 4)
          .map(
            (a) =>
              `<div class="list">${item(a)}<small>${tag(alerts(a), "warn")}</small></div>`,
          )
          .join("") || "<p>No active warnings.</p>"
      }`,
    ) +
    "</div>" +
    card(
      "Purchase priorities",
      table(
        "Product / location|Free stock|Incoming¹|Target|Suggested|Cost|Decision",
        visible()
          .filter((a) => !a.blocked)
          .sort((a, b) => b.qty - a.qty)
          .slice(0, 6)
          .map((a) => [
            item(a),
            a.free,
            a.inbound,
            a.target,
            tag(a.qty + " units"),
            money(a.qty * a.cost),
            a.reason,
          ]),
      ),
    ) +
    "<small>¹ Scheduled inside lead time plus one review day. Risk assumes no new purchases.</small>"
  );
}
function forecasts() {
  const f = run.series[idx],
    bands = f.selected?.bands;
  return (
    title(
      "Forecast explorer",
      run.target == "sales"
        ? "Observed sales may understate demand on stockout days."
        : "In-stock proxy excludes censored, closed and unverified days. Selection bias is possible.",
      btn("Configure run", "Imports"),
    ) +
    explorer() +
    card(
      "Daily estimates",
      table(
        "Date|Seasonal|Model point|P10|P50|P90",
        (f.selected?.point || []).map((v, i) => [
          new Date(Date.parse(run.origin) + (i + 1) * 86400000)
            .toISOString()
            .slice(0, 10),
          fmt(f.baseline.point[i]),
          fmt(v),
          ...[0, 1, 2].map((j) => fmt(bands?.[j][i])),
        ]),
      ),
    )
  );
}
function models() {
  const board = (data) =>
    table(
      "Model|Points|MAE ↓|WAPE ↓|MASE ↓|Bias|80% coverage|Mean width|Pinball 10 / 50 / 90|Lead coverage|Protection coverage",
      Object.entries(data)
        .sort((a, b) => a[1].mae - b[1].mae)
        .map(([m, r]) => [
          m == run.choice ? tag(m) : m,
          fmt(r.n),
          fmt(r.mae),
          pct(r.wape),
          fmt(r.mase),
          pct(r.bias),
          pct(r.coverage),
          fmt(r.width),
          [r.pin10, r.pin50, r.pin90].map(fmt).join(" / "),
          pct(r.leadCoverage),
          pct(r.protectionCoverage),
        ]),
    );
  return (
    title(
      "Model benchmark",
      run.version +
        " · " +
        run.seconds +
        " seconds · " +
        run.horizon +
        "-day windows",
    ) +
    card(
      "Held-out results",
      `<p>Selected by development MAE · ${tag(run.choice)}. Lower error is better. Positive bias means overforecasting. Missing metrics stay blank when history or denominators are insufficient.</p>` +
        board(run.test),
    ) +
    (run.direct?.n
      ? card(
          "Direct quantile challenger",
          board({ "Sorted quantiles": run.direct }),
        )
      : "") +
    card(
      "Held-out slices",
      table(
        "Model|Group|Value|Points|MAE|WAPE|Bias",
        (run.slices || []).map((r) => [
          r.model,
          r.level,
          esc(r.value),
          r.n,
          fmt(r.mae),
          pct(r.wape),
          pct(r.bias),
        ]),
      ),
    ) +
    card("Development scores", board(run.dev)) +
    card(
      "Rolling origins",
      table(
        "Cutoff|Role|Eligible series",
        run.folds.map((r) => [r.origin, r.role, r.eligible]),
      ),
    ) +
    card(
      "Method",
      "<p>Four development windows precede three test windows. Each origin refits on known records. Intervals use 200 resampled weekly residual paths, clipped and rounded. Coverage is empirical and may differ from 80%. No future promotion or closure schedule is assumed.</p>",
    )
  );
}
function inventory() {
  return (
    title(
      "Stock health",
      "Projected risk is the share of paths with a shortage before the protection period ends, without a new order.",
    ) +
    card(
      "Stock snapshot",
      table(
        "Product|Counted|Physical|Damage|Reserved|Free|Due|Later|Position|Days of cover|Risk",
        visible().map((a) => [
          item(a),
          esc(a.snapshot?.slice(0, 10)),
          a.hand,
          a.damage,
          a.reserved,
          a.free,
          a.inbound,
          a.later,
          a.ip,
          fmt(a.cover),
          a.blocked || pct(a.risk),
        ]),
      ),
    )
  );
}
function catalog() {
  return (
    title(
      "Product catalog",
      "One supplier per product and location. Update terms with a versioned CSV import.",
      btn("Import data", "Imports"),
    ) +
    card(
      "Supplier terms",
      table(
        "Product|Category|Unit|Supplier|Cost|Pack|Minimum|Lead days|Capacity|Order days",
        visible().map((a) => [
          item(a),
          esc(a.category),
          esc(a.unit),
          esc(a.supplier),
          money(a.cost),
          a.pack,
          a.moq,
          a.lead,
          a.cap,
          a.days?.join(" "),
        ]),
      ),
    )
  );
}
function policy() {
  const c = p.config;
  return `<div class="fields">${field("budget", "Purchase budget · " + esc(obj.manifest.currency), c.budget / 100)}${field("space", "Intake volume", c.space / 1000)}${field("service", "Service target %", c.service * 100)}${field("maxUnits", "Maximum units per line", c.maxUnits)}${field("holding", "Holding / unit / day", c.holding / 100)}${field("penalty", "Shortage penalty / unit", c.penalty / 100)}${field("fee", "Order fee / line", c.fee / 100)}</div>`;
}
function config() {
  const n = (id, m = 100) => {
    const value = val(id);
    const scaled = Number(value) * m;
    if (
      !value ||
      !Number.isFinite(scaled) ||
      scaled < 0 ||
      Math.abs(scaled - Math.round(scaled)) > 1e-5
    )
      throw Error(
        "Check " +
          id +
          " for a missing value, negative number or excess decimal places.",
      );
    return Math.round(scaled);
  };
  return {
    budget: n("budget"),
    space: n("space", 1000),
    service: n("service", 100) / 10000,
    maxUnits: n("maxUnits", 1),
    holding: n("holding"),
    penalty: n("penalty"),
    fee: n("fee"),
  };
}
function dirtyPolicy() {
  return [...document.querySelectorAll(".fields input")].some(
    (input) => !input.value || +input.value !== +input.defaultValue,
  );
}
function updateDraft() {
  const version = ++previewVersion;
  clearTimeout(previewTimer);
  const message = $("#policyWarning"),
    save = $('[data-action="review"]'),
    download = $("a[download]");
  const changed = dirtyPolicy();
  message.textContent = changed
    ? "Recalculate the plan to apply changed constraints before saving or exporting."
    : "";
  if (download) download.hidden = changed;
  if (!save) return;
  const status = $("#draftStatus"),
    total = $("#draftTotal");
  const invalid = draft.some((q) => !Number.isSafeInteger(q) || q < 0);
  save.disabled = true;
  total.textContent = "—";
  if (changed || invalid || !lines.some((a) => !a.blocked)) {
    status.textContent =
      message.textContent ||
      (invalid
        ? "Enter whole, nonnegative quantities."
        : "All lines are on hold. Check inventory and sales coverage.");
    return;
  }
  status.textContent = "Checking quantities…";
  previewTimer = setTimeout(async () => {
    try {
      const { used, changes } = await api("runs/" + uid + "/review/preview", {
        quantities: draft,
      });
      if (version !== previewVersion || !status.isConnected) return;
      total.textContent = money(used.cash);
      status.textContent =
        "Feasible · " +
        money(used.cash) +
        " · " +
        money(p.config.budget - used.cash) +
        " remaining · " +
        used.space / 1000 +
        " / " +
        p.config.space / 1000 +
        " volume · " +
        changes +
        " overrides";
      save.disabled = false;
    } catch (e) {
      if (version === previewVersion && status.isConnected)
        status.textContent = e.message;
    }
  }, 180);
}
function replenish() {
  const rev = obj.review;
  return (
    title(
      "Replenishment",
      "Daily review · " +
        p.date +
        " · " +
        p.solver.status +
        " · Suggested totals include all locations.",
      rev
        ? '<a class="button" download href="/api/v1/runs/' +
            uid +
            '/export">Export draft CSV ↓</a>'
        : tag("Awaiting review", "warn"),
    ) +
    card(
      "Order constraints",
      policy() +
        btn("Recalculate plan", "replan", "ghost") +
        '<p id="policyWarning" role="status"></p>',
    ) +
    tiles(
      [
        "Suggested cost",
        money(p.used.cash),
        "Budget " + money(p.config.budget),
      ],
      [
        "Intake volume",
        fmt(p.used.space / 1000),
        "Limit " + fmt(p.config.space / 1000),
      ],
      [
        "Validated lines",
        lines.filter((a) => !a.blocked).length,
        "Pack, minimum and capacity",
      ],
      [
        "Review total",
        rev ? money(rev.used.cash) : '<span id="draftTotal">—</span>',
        "Includes all locations",
      ],
    ) +
    card(
      "Draft order",
      table(
        "Product|Position|Target|Raw|Pack / min|Rounded|Seasonal¹|Suggested|Review|Reason",
        lines.map((a, i) => [
          item(a),
          a.ip,
          a.target,
          a.raw,
          a.pack + " / " + a.moq,
          a.rounded,
          a.baseline,
          tag(a.qty),
          a.blocked
            ? "Hold"
            : rev
              ? rev.quantities[i]
              : `<input aria-label="Quantity ${esc(a.id)}" data-line="${i}" type="number" min="0" step="${a.pack}" value="${draft[i]}">`,
          a.reason,
        ]),
      ),
    ) +
    card(
      "Planner decision",
      `<p>¹ Seasonal point order before shared limits. Only supported lines will be exported. Saving freezes this review. No order is sent and stock remains unchanged.</p>${rev ? tag("Reviewed") + " " + esc(rev.reason) : '<p id="draftStatus" role="status"></p>' + field("note", "Reason required for any override", reviewNote, "text") + "<br>" + btn("Validate & save review", "review")}`,
    )
  );
}
function simulator() {
  const supported = lines.filter((a) => !a.blocked);
  if (!supported.length)
    return title(
      "Scenario simulator",
      "No supported inventory lines. Check alerts.",
    );
  const summaries = sim?.policies || [];
  const saved = ws.objects.filter(
    (o) => o.kind === "simulation" && o.label.startsWith(uid),
  );
  return (
    title(
      "Scenario simulator",
      "Simulated outcomes only · One product at a time with the full daily resource limits.",
    ) +
    card(
      "Common demand and delay paths",
      `<div class="fields"><label>Product${select(
        "scenarioKey",
        supported.map((a) => [a.id, a.name + " " + a.id]),
        sim?.id || lines[idx].id,
      )}</label>${field("factor", "Sales proxy multiplier", sim?.stress.factor ?? 1)}${field("delay", "Extra delay · 0 to N days", sim?.stress.delay ?? 1)}${field("seed", "Random seed", sim?.stress.seed ?? 805)}</div>${btn("Compare policies", "simulate")} ${saved.length ? select("saved", [["", "Saved scenarios"], ...saved.map((o) => [o.id, new Date(o.created * 1000).toLocaleString()])], "") : ""}<p>Selected and seasonal policies use cumulative service quantiles. Cost variants compare feasible pack quantities at arrival using penalty, holding and fee assumptions. Fixed cover uses the last 28 valid observations with a one-day buffer. These are daily rules, independent of your reviewed order.</p>`,
    ) +
    (sim
      ? card(
          "Paired comparison · " + esc(sim.id),
          `<p>200 paths · ×${sim.stress.factor} · up to ${sim.stress.delay} days late · seed ${sim.stress.seed}. Cost includes holding, fees and shortage penalties. Differences use fixed cover as reference.</p>` +
            table(
              "Rule|Mean cost|Cost P10 / P50 / P90|Mean Δ|Fill|Days short|Daily service|Lost units|Cash committed|Closing units|Outstanding",
              summaries.map(({ policy, metrics: m, delta }) => [
                policy,
                money(m.cost[0]),
                m.cost.slice(1).map(money).join(" / "),
                money(delta[0]),
                pct(m.fill[0]),
                fmt(m.days[0]),
                pct(m.service[0]),
                fmt(m.lost[0]),
                money(m.cash[0]),
                fmt(m.terminal[0]),
                fmt(m.outstanding[0]),
              ]),
            ),
        ) +
        summaries
          .map((s) =>
            card(
              s.policy + " · first path",
              "<details><summary>Daily stock flow</summary>" +
                table(
                  "Day|Receipts|Order|Requested|Filled|Closing stock",
                  s.trace.map((r, i) => [i + 1, ...r]),
                ) +
                "</details>",
            ),
          )
          .join("")
      : "")
  );
}
function monitoring() {
  const flagged = visible().filter(alerts);
  return (
    title(
      "Alerts & monitoring",
      "Shortage flags are estimates. Review history and counts before changing quantities.",
    ) +
    card(
      "Investigate",
      table(
        "Product|Warning|Missing logs|Verified zeros|Censored|Late records|Test WAPE|Review",
        flagged.map((a) => {
          const f = run.series[lines.indexOf(a)],
            h = f.health;
          return [
            item(a),
            tag(alerts(a), "warn"),
            h.missing,
            h.zeros,
            h.censored,
            h.late,
            pct(f.test?.wape),
            ws.objects.some(
              (o) => o.kind === "ack" && o.label === uid + " " + a.id,
            )
              ? tag("Acknowledged")
              : btn("Acknowledge", "ack-" + lines.indexOf(a), "ghost"),
          ];
        }),
      ),
    ) +
    card(
      "Compare frozen predictions with later sales",
      "<p>Choose a later version of the same data. Only matched observations are scored.</p>" +
        (datasets().length
          ? select("later", datasets()) +
            " " +
            btn("Compare actuals", "monitor") +
            '<div id="actuals"></div>'
          : btn("Import later data", "Imports", "ghost")),
    )
  );
}
function imports() {
  return (
    title(
      "Data & runs",
      "Use fictional data or a complete, authorized CSV snapshot.",
    ) +
    card(
      "Create a planning run",
      `<div class="fields"><label>Source${select("dataset", [["", "Market Street · Synthetic"], ...datasets()], obj.dataset || "")}</label>${field("origin", "Cutoff · blank for latest", "", "date")}<label>Horizon${select(
        "horizon",
        [7, 14, 28].map((n) => [n, n + " days"]),
        run.horizon,
      )}</label><label>Target${select(
        "target",
        [
          ["sales", "Observed sales"],
          ["proxy", "Verified in-stock proxy"],
        ],
        run.target,
      )}</label></div><details><summary>Budget, service and costs · ${esc(obj.manifest.currency)} defaults</summary>${policy()}</details><p>Amounts apply in the selected dataset’s currency. Confirm assumptions before running.</p>${btn("Train & build plan", "build")}`,
    ) +
    card(
      "Import a new snapshot",
      `<p>Choose UTF-8 files together. Catalog and daily sales are required. Supply stock, supplier terms and any open orders for planning. Match the filenames and headers below. Empty order feed means no pending receipts.</p><details><summary>CSV templates</summary>${Object.entries(
        ws.templates,
      )
        .map(
          ([k, v]) =>
            `<p><b>${k}.csv</b><br><code>${v.split(" ").join(",")}</code></p>`,
        )
        .join(
          "",
        )}</details><details><summary>Optional column mapping</summary><p>Map source headers to template headers. Example for a renamed sales field</p><code>{"sales_daily":{"Sold":"units_sold"}}</code><label>Header mapping JSON<input id="mapping" value="{}"></label></details><input type="file" id="files" multiple accept=".csv" aria-label="CSV files"><div class="fields">${field("name", "Snapshot name", "", "text")}${field("provider", "Source / permission reference", "", "text")}${field("currency", "Currency", "INR", "text")}${field("zone", "Time zone", "Asia/Kolkata", "text")}</div><label><input type="checkbox" id="synthetic"> Fictional dataset</label><label><input type="checkbox" id="authorized"> I have permission to analyze, train, display and export this data locally. It contains no personal identifiers.</label><br>${btn("Validate & preview", "preview", "ghost")}<div id="preview"></div>`,
    ) +
    card(
      "Coverage · " + esc(obj.manifest.name),
      table(
        "Product|Valid sales|Missing|Incomplete|Verified zeros|Censored|Late|Returns",
        visible().map((a) => {
          const h = run.series[lines.indexOf(a)].health;
          return [
            item(a),
            h.valid,
            h.missing,
            h.unknown,
            h.zeros,
            h.censored,
            h.late,
            h.returns,
          ];
        }),
      ),
    )
  );
}
function settings() {
  return (
    title(
      "Workspace settings",
      "Local access is linked to this browser cookie.",
    ) +
    card(
      "Provenance",
      `<p>${esc(obj.manifest.name)} · ${esc(obj.manifest.provider)} · ${esc(obj.manifest.currency)} · ${esc(obj.manifest.zone)}</p><code>SHA-256 ${run.source}</code><p>Run ${uid} · seed 42 · ${esc(run.version)}</p>`,
    ) +
    card(
      "Retention",
      "<p>Private snapshots, forecasts, simulations and reviews are stored locally for up to 90 days plus the cleanup interval. Deleting removes all private workspace data. Exported files remain on your device. The shared fictional source is read-only.</p>" +
        btn("Delete private workspace", "delete", "danger"),
    )
  );
}
function render() {
  page = location.hash.slice(1);
  if (!pages.includes(page)) page = "Overview";
  $("nav").innerHTML = pages
    .map(
      (n, i) =>
        (["WORKSPACE", "", "", "OPERATIONS", "", "", "", "DATA", "", ""][i]
          ? "<small>" +
            ["WORKSPACE", "", "", "OPERATIONS", "", "", "", "DATA", "", ""][i] +
            "</small>"
          : "") +
        `<a href="#${n}" class="${n === page ? "active" : ""}"><svg viewBox="0 0 24 24"><path d="${icons[i]}"/></svg>${n}</a>`,
    )
    .join("");
  $("#top").innerHTML =
    `<b>${esc(obj.manifest.name)}</b>${tag(obj.manifest.synthetic ? "Synthetic data" : "Private import", obj.manifest.synthetic ? "warn" : "")}${tag(run.target === "sales" ? "Observed sales" : "In-stock proxy", "plain")}<span class="push"></span>${["Overview", "Forecasts", "Catalog", "Inventory", "Alerts", "Imports"].includes(page) ? select("location", [["", "All locations"], ...Array.from(new Set(lines.map((a) => a.id.split("/")[1]))).map((x) => [x, x])], loc) : ""}${select("run", [[ws.demo, "Demo · 28 days"], ...ws.jobs.map((j) => [j.id, j.id.slice(0, 7) + " · " + j.state])], uid)}`;
  $("article").innerHTML = [
    overview,
    forecasts,
    models,
    inventory,
    replenish,
    simulator,
    monitoring,
    imports,
    catalog,
    settings,
  ][pages.indexOf(page)]();
  if (page === "Replenishment") updateDraft();
}
function evidence(i) {
  let a = lines[i],
    f = run.series[i];
  $("#detail").innerHTML =
    `<h2>${esc(a.name)}</h2><p>${esc(a.id)} · ${run.origin} · ${f.model}</p>${tag(a.reason, a.blocked ? "warn" : "")}<p>Valid sales ${f.health.valid} · Censored ${f.health.censored} · Test WAPE ${pct(f.test?.wape)}</p>` +
    (a.blocked
      ? ""
      : `<p>${a.hand} on hand − ${a.damage} damaged − ${a.reserved} reserved + ${a.inbound} incoming = <b>${a.ip} inventory position</b>.</p><p>Over ${a.lead + 1} days the mean path total is ${fmt(a.expected)}. The ${pct(p.config.service)} target is ${a.target} units. Subtract position to get ${a.raw} required. Minimum ${a.moq}, pack ${a.pack} → ${a.rounded} rounded.</p><h3>Suggested ${a.qty} × ${money(a.cost)} = ${money(a.qty * a.cost)}</h3><p>Supplier ${esc(a.supplier)} · lead ${a.lead} days · capacity ${a.cap}. Service is a planning assumption.</p><details><summary>Stock without new purchases</summary>${table(
          "Day|Inbound|P10|P50|P90|Risk to date",
          a.trajectory.map((r, j) => [
            j + 1,
            a.po
              .filter((o) => o[1] == run.end + 1 + j)
              .reduce((s, o) => s + o[2], 0),
            ...r.slice(0, 3).map(fmt),
            pct(r[3]),
          ]),
        )}</details>`) +
    (f.contributions
      ? "<details><summary>Day one TreeSHAP contributions</summary><p>Feature contributions add to the raw model point. Negative totals are clipped to zero. Associations do not establish causality.</p>" +
        table(
          "Feature|Units",
          Object.entries(f.contributions).map(([name, v]) => [name, fmt(v)]),
        ) +
        "</details>"
      : "") +
    "<details><summary>Ask about this line</summary><p>Read-only answers from this run</p>" +
    select(
      "topic",
      [
        ["forecast", "What observations support the forecast?"],
        ["order", "How was the order derived?"],
        ["limits", "Which supplier limits apply?"],
      ],
      "forecast",
    ) +
    " " +
    btn("Show facts", "ask-" + i, "ghost") +
    '<div id="facts"></div></details>' +
    btn("Open forecast", "focus-" + i);
  $("dialog").showModal();
}
async function upload(checksum = "") {
  const files = {};
  for (const file of $("#files").files) {
    const key = file.name.replace(/\.csv$/i, "");
    if (!Object.hasOwn(ws.templates, key) || Object.hasOwn(files, key))
      throw Error("Check CSV filenames and duplicates");
    files[key] = await file.text();
  }
  return api("imports/" + (checksum ? "confirm" : "preview"), {
    files,
    mapping: JSON.parse(val("mapping")),
    checksum,
    authorized: $("#authorized").checked,
    synthetic: $("#synthetic").checked,
    ...Object.fromEntries(
      ["name", "provider", "zone", "currency"].map((k) => [k, val(k)]),
    ),
  });
}
document.addEventListener("input", (e) => {
  if (e.target.dataset.line != null)
    draft[e.target.dataset.line] = e.target.valueAsNumber;
  if (e.target.id === "note") reviewNote = e.target.value;
  if (
    page === "Replenishment" &&
    (e.target.dataset.line != null || e.target.closest(".fields"))
  )
    updateDraft();
});
document.addEventListener(
  "change",
  guard(async (e) => {
    const id = e.target.id;
    if (id === "run") return load(val(id));
    if (id === "location") {
      loc = val(id);
      idx = lines.indexOf(visible()[0]);
      render();
    }
    if (id === "pick") {
      idx = +val(id);
      render();
    }
    if (id === "saved" && val(id)) {
      sim = await api("simulations/" + val(id));
      render();
    }
  }),
);
document.addEventListener(
  "click",
  guard(async (e) => {
    const b = e.target.closest("[data-action]");
    if (!b) return;
    notice("");
    let [action, num] = b.dataset.action.split("-");
    if (pages.includes(action)) {
      location.hash = action;
      return;
    }
    if (action === "ask") {
      const evidence = await api(
        "runs/" +
          uid +
          "/evidence?" +
          new URLSearchParams({ key: lines[num].id, topic: val("topic") }),
      );
      $("#facts").innerHTML =
        evidence.status === "answered"
          ? table(
              "Field|Value",
              Object.entries(evidence.claims).map(([k, v]) => [esc(k), esc(v)]),
            ) +
            "<p>Run " +
            esc(evidence.citation.run) +
            " · " +
            esc(evidence.citation.key) +
            "</p>"
          : "No supporting facts.";
      return;
    }
    if (action === "ack") {
      const reason = prompt("Record your investigation or next step");
      if (reason?.trim()) {
        await api("runs/" + uid + "/ack", { key: lines[num].id, reason });
        ws = await api("workspace");
        render();
      }
      return;
    }
    if (action == "demo") return load();
    if (action == "item") return evidence(+num);
    if (action == "focus") {
      $("dialog").close();
      idx = +num;
      loc = "";
      location.hash = "Forecasts";
      render();
      return;
    }
    b.disabled = true;
    try {
      if (action == "preview") {
        preview = await upload();
        $("#preview").innerHTML =
          `<p>Valid through ${preview.end} · ${Object.entries(preview.counts)
            .map(([k, n]) => esc(k) + " " + fmt(n))
            .join(
              " · ",
            )} · No rejected rows</p>${btn("Confirm snapshot", "confirm")}` +
          table(
            "First series|Valid|Missing|Censored",
            preview.preview.map((r, i) => [
              i + 1,
              r.valid,
              r.missing,
              r.censored,
            ]),
          );
      }
      if (action == "confirm") {
        const data = await upload(preview.checksum);
        ws = await api("workspace");
        render();
        $("#dataset").value = data.dataset;
        notice("Snapshot saved. Check costs and run settings above.");
        scrollTo(0, 0);
      }
      if (action == "build" || action == "replan") {
        const req =
          action == "build"
            ? {
                dataset: val("dataset") || null,
                origin: val("origin") || null,
                horizon: +val("horizon"),
                target: val("target"),
              }
            : {
                dataset: obj.dataset,
                origin: run.origin,
                horizon: run.horizon,
                target: run.target,
              };
        const job = await api("runs", { ...req, config: config() });
        await load(job.id);
        location.hash = "Replenishment";
        scrollTo(0, 0);
      }
      if (action == "review") {
        if (dirtyPolicy()) throw Error("Recalculate before saving.");
        const current = obj;
        current.review = await api("runs/" + uid + "/review", {
          quantities: draft,
          reason: val("note"),
        });
        if (current !== obj) return;
        render();
        scrollTo(0, 0);
      }
      if (action == "simulate") {
        sim = await api("runs/" + uid + "/simulate", {
          key: val("scenarioKey"),
          seed: +val("seed"),
          factor: +val("factor"),
          delay: +val("delay"),
        });
        ws = await api("workspace");
        render();
      }
      if (action == "monitor") {
        const rows = await api("runs/" + uid + "/monitor/" + val("later"));
        $("#actuals").innerHTML = table(
          "Product|Observed days|WAPE|Seasonal WAPE|Bias",
          rows.map((r) => [
            esc(r.id),
            r.selected.n,
            pct(r.selected.wape),
            pct(r.baseline.wape),
            pct(r.selected.bias),
          ]),
        );
      }
      if (
        action == "delete" &&
        confirm(
          "Permanently delete all private data and reviews in this browser workspace?",
        )
      ) {
        await api("workspace", {}, "DELETE");
        location.hash = "Overview";
        location.reload();
      }
    } finally {
      b.disabled = false;
    }
  }),
);
window.onhashchange = () => {
  if (obj) {
    notice("");
    render();
    scrollTo(0, 0);
  }
};
guard(load)();
