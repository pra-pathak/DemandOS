# DemandOS — Master Project Plan
**Version:** 1.0 | **Date:** 23 December 2026 | **Status:** Proposed implementation specification  
**Tagline:** Predict demand. Optimize inventory. Protect availability.  
**Product:** AI-powered demand forecasting, replenishment planning and inventory decision intelligence  
**Initial vertical:** Small Indian grocery retailers and campus food/canteen operators; general-purpose SKU-location planning architecture.

> **Codex directive:** Read this file fully and implement one milestone at a time. Build an auditable forecast-to-inventory-decision system, not a dashboard with an LLM attached. Never fabricate datasets, evaluation scores, customer interviews, operational savings or deployment status. Use synthetic data when permissioned real data is unavailable. Record architectural deviations and run acceptance tests before moving on.

## 0. Evidence and scope conventions

- [V] Verified from cited public documentation or research; vendor claims are not independent performance evaluations.
- [D] Proposed product/engineering decision; revise via ADR.
- [H] Hypothesis requiring validation.
- [T] Measurable target, not an achieved result.
- [S] Synthetic example, not observed company performance.
- [U] Unknown or not independently verified.

DemandOS is the chosen working name; domain/trademark availability has not been checked. No real merchant inventory data has been secured, no model trained or tested, and no user pilot conducted as part of this plan. All sample volumes, cost figures and schedules are illustrative. The example policy mathematics are specified for implementation, not verified solver outputs. Build a real end-to-end MVP that works without paid AI APIs. The project complements ProductPulse (customer intelligence) and Hypothiq (experimentation) by emphasizing predictive ML, temporal models, operations research, explainability and real operational decisions.

## 1. Product brief and PRD

### 1.1 Problem statement

[H] Small retailers, grocery businesses and food-service operators often replenish inventory using spreadsheets, intuition, recent sales and supplier routines. They can face avoidable stockouts, excess stock, expiry, emergency procurement and uncertain cash tied up in inventory. Historical sales are not necessarily demand: items that were unavailable cannot sell, and incomplete logs can look like zero demand. A forecast with a low error does not automatically produce a good replenishment decision.

The job to be done: when making the next purchasing decision, a planner needs to know what is likely to sell, what remains in stock or on order, which shortages are plausible, how uncertain the prediction is, and what to buy within real operational constraints.

### 1.2 Product vision

DemandOS is a decision-support workbench that converts authorized historical sales, availability and inventory data into probabilistic SKU-level forecasts, feasible replenishment recommendations and simulated operational outcomes. It does not place supplier orders automatically.

Core loop:
1. Import historical and operational data with provenance.
2. Diagnose data completeness, stockouts, cold starts and seasonality.
3. Forecast future demand or observed sales, clearly differentiating the target.
4. Quantify prediction uncertainty and select model using time-ordered backtesting.
5. Calculate inventory position and recommend purchase quantities.
6. Apply supplier packs, minimum order quantities, budget, storage and freshness constraints.
7. Replay alternatives on the same demand and lead-time paths.
8. Review or override a purchase plan, export draft order and record rationale.
9. Compare subsequent actuals to earlier forecasts and monitor performance.

### 1.3 Personas (hypothetical)

| Persona | Job and context | Workaround [H] | Product success [T] |
|---|---|---|---|
| Primary: small-store owner / inventory planner | Decide SKU quantity and supplier order every day/week | Recent sales, spreadsheets, supplier tips | Can review a feasible draft order with explanation and no hidden assumptions |
| Campus canteen manager | Plan daily ingredients/packaged items around classes, events and supplier timing | Experience, manual counting | Can inspect peaks, opening hours and spoilage risks, adjust order |
| Operations analyst | Compare forecasts and investigate errors | Notebook/Excel | Can reproduce time-based benchmark and inspect SKU-level failure slices |
| Multi-store category manager | Balance service level, purchase budget and product mix | Multiple incompatible sheets | Can compare SKU-location recommendations and scenarios within constraints |

Discovery plan [T]: interview 5–8 merchants/planners; your IIT Kharagpur canteen connections may help (only with permission). Ask them to walk through last order, data format, stock counts, replenishment cadence, storage, pack sizes, credit terms, suppliers, overstock/shortage consequences and decision approval. Do not collect payment/customer identifiers or proprietary sales without authorization. Validate whether they can export at least daily sales and stock status. Observe how purchasing decisions are really made before adding more screens.

### 1.4 Objectives and non-goals

| Objective | Measurable target / proof |
|---|---|
| Forecast reliability | [T] Beat strong seasonal-naive baseline on selected held-out datasets, or honestly report where it wins; evaluate across horizons and demand regimes |
| Decision feasibility | [T] 100% released recommendations satisfy hard constraints verified by independent validator |
| Operational usefulness | [T] Compare policy cost, achieved fill rate, waste and working capital using common simulation paths and uncertainty |
| Explainability | [T] Every recommendation links to forecast run, stock snapshot, policy inputs, binding constraints and rationale |
| Planner workflow | [T] <=5 minutes to propose a small draft order after ready data; assess in usability tasks |
| Generalizability | [T] Second non-grocery SKU dataset/fixture imports without domain-specific code |

Non-goals: ERP replacement, autonomous purchase orders/payments, real supplier integrations at launch, personalized pricing, causal price elasticity without experiment, enterprise multi-echelon routing, perishable ingredient BOM production planning, live POS ingestion, actual retail savings claims based on simulation, inventing unknown demand or business economics. P0 single-echelon SKU-location planning, daily review, nonnegative discrete units, one active supplier per SKU-location, known or explicitly assumed lead times.

### 1.5 Product metrics

North star candidate: reviewed feasible purchase-plan lines per active workspace per replenishment cycle (only valid proposals with a human decision). For a student pilot, report observed counts.

| Metric | Definition |
|---|---|
| Activation | workspaces with valid import + trained/ready forecast + generated feasible plan / created workspaces |
| Time to first plan | elapsed time from ready data to valid draft order; separate processing time |
| Recommendation acceptance | accepted lines / reviewed lines; track overrides and reasons |
| Plan feasibility rate | validated feasible lines / recommended lines; no deliberate infeasible recommendation |
| Forecast error | compare to baseline on reproducible as-of origins, by SKU/horizon |
| Service level | simulated or observed explicitly labeled metrics, see section 9 |
| Operational outcome | simulated vs actual holding, lost sales, expiry and total cost; never mix |
| Guardrails | incomplete data rate, stale stock snapshots, unsupported SKU, job failures, latency and cost |

No user PII in analytics. No claims of real commercial outcomes until measured through appropriate evaluation.

## 2. Market and competitor research

### 2.1 Verified landscape

Official vendor materials consulted 23 Dec 2026. Documented capabilities do not establish current pricing, independent performance or absence of other features. NV = not verified in consulted sources.

| Competitor | Documented functionality [V] | Implication for DemandOS [D] |
|---|---|---|
| RELEX Solutions | Product-location demand forecasts incorporating historical sales, promotions and lifecycle; replenishment uses stock, supplier lead times and capacity [R1–R2] | Forecast + replenishment integration is already established; emphasize accessible CSV-first and reproducibility |
| Netstock | ML forecasting, inventory planning, risk-optimized orders, supplier information and what-if demand/supply scenarios [R3] | Scenario analysis and order suggestions are not novel alone |
| Lokad | Probabilistic forecasting of future demand/lead times and inventory optimization [R4–R5] | Uncertainty-aware planning is a mature approach; show concrete cost and service trade-offs |
| EazyStock | Describes inventory optimization with service targets, supplier variation, current/on-order stock, reorder parameters [R6] | Basic reorder logic is baseline; validate actual constraint satisfaction |

| Capability | RELEX | Netstock | Lokad | EazyStock | DemandOS planned |
|---|---|---|---|---|---|
| Demand forecasting | Yes | Yes | Yes | Yes (guide) | P0 |
| Replenishment/ordering | Yes | Yes | Yes | Yes | P0 |
| Explicit probabilistic forecasts | NV | NV | Yes | NV | P0 |
| What-if scenario planning | NV | Yes | Yes (uncertainty) | NV | P0 |
| Supplier/lead-time constraints | Yes | Yes | Yes | Yes | P0 |
| Small-team CSV-first reproducible workflow | NV | NV | NV | NV | P0 |
| Rolling-origin benchmark and transparent simulated policy comparisons | NV | NV | NV | NV | P0 |

No exclusive feature claim. Conduct hands-on product trials where permitted before making public competitor comparisons; pricing and entitlements unresolved.

### 2.2 Differentiation hypotheses

| Hypothesis | Implementation | Validation |
|---|---|---|
| [H] Lean merchants want understandable planning without ERP setup | CSV mapping + simple workspace, forecast quality and stock snapshot warnings | Merchant can independently import and generate draft plan |
| [H] Quantifying forecast uncertainty improves decisions | Calibrated quantiles and scenario paths, service-level policy and cost frontier | Measure held-out calibration and replay policy outcomes |
| [H] Transparent constraints matter more than black-box recommendations | Pack sizes, MOQ, budget and capacity, explanation of binding limits | Test exact feasibility and user understanding of trade-offs |
| [H] Small merchants benefit from distinguishing sales from unavailable demand | Explicit target modes, availability flags, unknown vs zero, censored sensitivity | Show corrected/error scenarios and measure user interpretation |
| [H] Accessible benchmarking builds trust | Seasonal-naive baseline, temporal boosting and sequence model leaderboard, model cards and failure slices | Reproduce benchmark and compare planner understanding |

Positioning: **For small operations teams, DemandOS is a forecast-to-purchase decision workbench that translates uncertain demand into reviewable, constraint-aware replenishment plans.**

## 3. Initial product case studies

### 3.1 Fictional grocery baseline (primary)
Demo Grocery, 2 locations, 80 SKUs, 18 months daily history [S/T size]. Mix staples, snacks, beverages and short-life stock. Include weekly patterns, holidays, promotions, new SKU launches, zeros, stockouts, missing rows, lead-time disruption and case packs. Demo names and SKU IDs fictional. Inventory and cost inputs are generated and marked synthetic. Forecast horizon 28 days default, user-select 7/14/28. Daily purchasing decisions, lead time 1–14 days, quantities integers.

### 3.2 IIT Kharagpur campus canteen pilot (conditional)
Potential pilot with one or more consenting operators; start packaged food or independent SKUs rather than complex shared ingredients. Data desired: daily sales by SKU, opening/closing inventory, order/receipt time, shelf life, supplier packs and wholesale cost, campus calendar/closures. Identify actual operating days and class/festival schedule only if permitted and known by forecast date. Do not claim any campus partner or signed approval. If unavailable, use fictional campus canteen data; don't label it actual IIT KGP performance.

### 3.3 Public benchmark
M5 sales/price/calendar subset, Favorita store-family sales, or another approved benchmark used for **forecasting only**. Real recorded stock, purchase costs, actual lead times, lost demand and expiry may not be present: no invented inventory history. Add an explicitly synthetic inventory overlay for policy simulation, keep source boundaries visible.

## 4. Feature scope and acceptance criteria

P0 required; P1 stretch after all P0 release gates; P2 future. Narrow scope if time or data limited.

| ID | Module | Priority | Acceptance |
|---|---|---|---|
| F01 | Workspace/catalog | P0 | Private tenant, SKU/location/supplier mapping, units, currency, stock policy, read-only fictional demo |
| F02 | Import and data health | P0 | CSV preview, provenance, type/row validation, missing vs zero, stockouts, reconciliation and safe retry |
| F03 | Forecast engine | P0 | Seasonal-naive and at least one ML candidate, rolling-origin benchmark, horizon-specific nonnegative predictions and uncertainty |
| F04 | Forecast explorer | P0 | Actuals vs forecasts, P10/P50/P90 or supported intervals, benchmark, data coverage and model version |
| F05 | Stock health | P0 | On hand/on order/commitments, dated snapshot, projected risk and required input warnings |
| F06 | Replenishment | P0 | Daily review policy, lead time, demand uncertainty, pack/MOQ, budgets/capacity; independently validated quantities |
| F07 | Scenario simulator | P0 | Common demand paths and lead-time draws, stock flow and cost reconciliation; compare baseline and proposed policies |
| F08 | Decision workbench | P0 | Draft quantities, review/override, constraint re-validation, export with assumptions, immutable snapshots |
| F09 | Alerts and monitoring | P0 basic, P1 advanced | Stockout/overstock/stale data and forecast bias; separate uncertainty vs confirmed incident |
| F10 | Sequence modeling | P1 preferred technical milestone | GRU/LSTM global model, competing with lagged boosting; holdout benchmark and leakage tests |
| F11 | Explainable AI | P0 deterministic, P1 SHAP | Evidence for forecast change; SHAP for compatible tree models, not causal explanations |
| F12 | Perishables | P1 | Lot ageing, FEFO (first-expiry-first-out), expiry-aware receipts/stock and waste tests |
| F13 | AI planning copilot | P1 | Typed forecast/policy evidence, validated citations, no fabricated numeric claims, no autonomous orders |
| F14 | Hierarchy/reconciliation, multi-supplier, integrations | P2 | Dedicated algorithms, authorized integrations and contract tests |

### 4.1 User workflow

```mermaid
flowchart TD
 A[Start workspace / demo] --> B[Map SKUs, stores and suppliers]
 B --> C[Import sales + availability + inventory]
 C --> D{Quality and permissions pass?}
 D -->|No| C
 D -->|Yes| E[Train and backtest candidate models]
 E --> F[Publish forecast and uncertainty]
 F --> G[Set lead times, constraints, service targets]
 G --> H[Generate feasible plan]
 H --> I[Replay scenarios and compare policies]
 I --> J[Review or override]
 J --> K[Validate again and export draft order]
 K --> L[Track actuals and monitor forecast error]
 L --> E
```

### 4.2 User stories and detailed specs

**Onboarding/catalog:** create workspace, currency/base unit and timezone; add SKU/location/supplier, SKU stable code, unit per pack, unit cost, shelf life if relevant, active dates, lead-time source. Duplicate codes within workspace prevented. Choose fictional demo or private dataset; public demo read-only.

**Import:** upload separate sales, availability, inventory and catalog/ordering CSVs; map fields, preview redacted rows, validate permission, confirm, view seen/accepted/rejected/duplicates and issues. Missing inventory doesn't prevent pure sales forecasting but disables replenishment until snapshot verified. Missing price or cost may limit profit scenario. Do not silently fill cost as 0.

**Forecasting:** choose cutoff, target, scope, horizon and candidate set; train asynchronously, show status and source lineage. SKU explorer displays 28-day forecast, trend, intervals, prior errors, low-data indicator and target definition. Compare benchmark metrics on identical folds. A forecast can abstain for unsupported SKU.

**Stock health:** show last count time, on hand, on order, committed stock, available stock, projected stockout probability if scenario model available, stock cover (expected demand denominator, null when undefined), supplier lead-time assumptions. Stale or incomplete stock is not confirmed safe. Distinguish unavailable products vs missing logs.

**Order workbench:** choose review date and planning constraints, generate recommendations, show proposed vs baseline order, cost, inventory position, coverage, binding constraints and reason. Edit quantities; server validates pack/MOQ/budget/storage again. Separate plan draft from actual PO; exporting does not commit real purchases or decrement inventory.

**Simulator:** user chooses forecast run, inventory snapshot, scenario configuration and policy; compare with reference policy using identical exogenous paths. Change demand, supplier delays, costs, service target and budget; show outcome distributions, not guarantee. Distinguish forecast historical error and policy simulation outcome.

**Monitoring:** record actual sales and available inventory after cutoff; compare against prior frozen predictions as horizon matures. Drift diagnostics by SKU, category, location/horizon, unknown or censored targets. User acknowledges alerts, logs reasons or retrains explicitly. No automated supplier orders.

## 5. Data strategy, governance and contracts

### 5.1 Source gate

| Source | Evidence | Use and permission |
|---|---|---|
| Fictional generator | [D] Fully controllable | Guaranteed P0 synthetic demo with known latent demand, receipts, costs, censoring, shocks and expiry |
| Merchant/POS export | [U] Not obtained | Preferred real pilot if owner grants permission for analysis/training/display/export; minimum data, no identifiable customer transactions |
| M5 Forecasting Accuracy [R7] | [V] Documents daily item-store sales, calendar and sell prices | Candidate forecast benchmark; competition terms/license, access and redistribution rights must be checked, no unauthorized download |
| Corporación Favorita store sales [R8] | [V] Grocery forecasting dataset with promotions and sales | Candidate second vertical/time-series benchmark; confirm actual store-family granularity and dataset terms |
| UCI Online Retail [R9] | [V] Transactions, quantities, cancellations and customer IDs | Optional; discard unnecessary customer IDs, handle returns/cancellations, validate license and scope; no inventory labels assumed |

Public visibility is not permission for reuse/redistribution. Verify dataset-level license, competition rules, source terms, confidentiality, data-processing rights and publication rights before ingestion; code license alone insufficient. Record exact version, checksum, fields, source URL, approval, retention and allowed uses. Applicable privacy and legal conditions require separate verification before real deployment. Do not scrape or request sensitive credentials. Day 2 gate: if real data not authorized, proceed with synthetic plus approved benchmark if available; state limitations. No paid downloads or APIs without approval.

### 5.2 Dataset manifest

```yaml
dataset_id: generated_uuid
name: demo_grocery_v1
kind: synthetic
provider: DemandOS fixture generator
source_url: null
license_or_permission: internal fictional fixture
allowed_uses: {analyze: true, train: true, display: true, export: true, external_llm: false}
grain: sku_location_day
timezone: Asia/Kolkata
currency: INR
units: each
coverage_start: 2025-01-01
coverage_end: 2026-06-30
target_type: latent_demand_known_in_simulation
availability_source: synthetic
generator_version: v1
seed: 42
checksum_sha256: computed
retention_days: 90
```

Real flags default false until verified. Keep private data out of Git; synthetic samples only. Raw upload temporary, delete after validation/commit (within 24h target); approved normalized data stored only as needed. Default private retention 90 days [D]. Delete dataset, derived forecasts/features, trained artifacts as applicable, plan/simulation outputs, and invalidate snapshots; keep permitted metadata only. Backups expire on documented schedule. No raw rows passed to LLM by default.

### 5.3 CSV data dictionary

**catalog.csv**
```csv
sku_id,sku_name,category,location_id,supplier_id,unit,pack_size,moq_units,unit_cost,unit_price,storage_volume,shelf_life_days,active_from
S001,Demo Rice 1kg,Staples,L01,V01,each,6,12,50,65,1.2,,2025-01-01
```

**sales_daily.csv**
```csv
date,sku_id,location_id,units_sold,returns_units,known_price,promo,recorded_at
2026-06-01,S001,L01,18,0,65,false,2026-06-02T03:00:00Z
```

**availability_daily.csv**
```csv
date,sku_id,location_id,store_open,availability_fraction,stockout_flag,coverage_complete
2026-06-01,S001,L01,true,1.0,false,true
```

**inventory_snapshot.csv**
```csv
snapshot_at,sku_id,location_id,on_hand_units,committed_units,damaged_units
2026-07-01T03:00:00Z,S001,L01,80,5,0
```

**purchase_orders.csv**
```csv
po_id,sku_id,location_id,supplier_id,ordered_at,expected_receipt_at,ordered_units,received_units,status
PO001,S001,L01,V01,2026-06-29T03:00:00Z,2026-07-03T03:00:00Z,24,0,open
```

**supplier_constraints.csv**
```csv
supplier_id,sku_id,location_id,lead_days,pack_size,moq_units,allowed_order_days,capacity_units,recorded_at
V01,S001,L01,4,6,12,Mon|Wed|Fri,300,2026-06-01T03:00:00Z
```

Illustrative synthetic rows [S]. Store on hand as physical stock including damaged only if convention documented; usable stock = on_hand - damaged. Commitments deducted once, no double-count. P0 no backorders (lost-sales model); commitments assumed already promised and unavailable to future demand. Units nonnegative integer; price/cost nonnegative finite in a single workspace currency, use decimal monetary arithmetic. Returns recorded separately, not negative demand or automatically restocked; explicit restock adjustment if authorized. Optional fields missing remain null; account for store timezone and defined day cutoff. Unique catalog SKU/location, expected sales and availability grain one row/day/SKU/location, PO line unique by PO/SKU/location or explicit line ID. Reject conflicts; aggregates only if approved transaction-to-day adapter with reconciliation. Numeric quantities must share base units (case-to-each conversion explicit); reject mixed unit ambiguity.

### 5.4 Data health and censoring

- Complete log, store open, in-stock all day, zero sales = meaningful zero; missing row or incomplete coverage = unknown; closure = structurally no observed demand under closed store, not evidence of zero potential customer demand.
- Actual observed sales Y = min(latent demand D, available serviceable stock) in lost-sales model; stockouts censor demand. Real inventory snapshot alone may not determine full-day availability. Use only recorded reliable indicators; if missing, target is sales proxy, not unconstrained demand.
- P0 target modes: SALES (all observed valid sales, labeled not demand) and IN_STOCK_PROXY (train/evaluate on verified fully available open days, report exclusion/selection bias). Do not label imputed lost sales as truth. Forecasts of proxy feed scenarios with explicit sensitivity and uncertainty. Synthetic true D reserved for evaluation; not a training feature. P1 may fit censored likelihood or state-space model if sufficient availability data, comparing to observable benchmarks and known synthetic truth.
- Data profile by SKU/location: missing dates, duplicate conflicts, stockout/censor rate, all-zero span, stale inventory, price coverage, active dates, launch dates, late data, unit consistency, outlier/returns flags.
- Build complete daily calendar with observed flags; preserve unknown and structural closure. Do not blanket fill all missing with 0. Imputations for ML features fit on training only, causal forward-fill where justified and age/missing indicators. No future interpolation or backward filling.
- Anomalies: flag impossible units, sudden jump, revised data; avoid blindly deleting genuine demand spikes. Predefined robust policy and audit. Import updates create versioned snapshot.
- Minimum history [D]: default 56 valid days and 4 weekly cycles for seasonal models, longer for annual calendar effects; insufficient history fallback category/location baseline with low-confidence flag or abstain. Intermittent SKUs handled separately.

## 6. Forecast methodology and leakage-proof evaluation

### 6.1 Forecast contract

Origin t = end-of-day local cutoff after data received, prediction horizon h=1..H. As-of timestamp governs both event date and recorded_at; future revisions unavailable at origin are not used. Each SKU-location forecast has target_type (sales or proxy), mean where modeled, P10/P50/P90 or explicit interval method, units, date, model version, training window, data snapshot, covariate assumption and coverage. P50 is median, not necessarily mean. Actual observed sales benchmark doesn't establish latent demand accuracy on stockout days.

Forecasts nonnegative; use appropriate count/distribution or clip at zero consistently and report. Daily fractions allowed as expectations; orders integers. If quantiles cross, use monotonic rearrangement/calibration fit on validation and measure after correction (don't silently sort without tracking). For planned closures, sales forecast 0 under known closure, not latent demand prediction.

### 6.2 Model ladder

| Model | Role | Technical specification |
|---|---|---|
| Last observation | P0 benchmark | Latest valid observed target, flag stale lag |
| Seasonal-naive | P0 strong baseline | Repeat latest valid same weekday (h modulo 7), fallback rolling mean if unavailable |
| Moving average | P0 benchmark | Mean of last 7/28 valid observations, no future data |
| ETS/SARIMA or seasonal regression | Optional classical | Per-SKU with enough history, CPU budget and fit failures handled |
| Croston/SBA | P1 intermittent comparison | Separate nonzero amount and inter-arrival estimates; evaluate on sparse demand, not assume superiority |
| Global LightGBM/XGBoost | P0 challenger | All SKU-locations pooled with past lags, calendar and known-as-of features; multi-horizon direct outputs |
| Global quantile boosting | P0 candidate | Quantile objective at .1/.5/.9, compare pinball/coverage; residual-based baseline required |
| GRU/LSTM | P1 sequence model | Sliding encoder history, multi-horizon decoder; masked losses for unknown targets |
| TFT/temporal transformer | P1 stretch | Known-future vs past features, interpretable architecture candidate [R10]; justify against simpler models |

No winner predefined. If seasonal naive outperforms deep learning, publish that result and choose baseline. For small data sequence model may be inappropriate; benchmark rather than claim improvement.

### 6.3 Feature engineering

- Lags at 1, 7, 14, 28, 56 days computed as of origin; rolling mean/std/median/zero fraction over windows with minima and missing count. Strict shifts before rolling; for direct horizon h use features available at origin, not lag relative to unknown target date.
- Calendar: weekday, month, weekend, known holidays/semester events, open days. Future calendar known if published at origin, not actual future weather/traffic. Holiday effect uncertainty and limited repetitions.
- SKU/location static metadata and category, availability past flags, promotion/price history; only future price/promotion plans committed and recorded before t. If unknown use scenario inputs and label assumptions; no future actual price leak. Never infer causal elasticity from observational ML associations.
- Lifecycle age, trend, recent stockout/coverage. Avoid including future stock or outcome in training. Avoid unique ID overfit; use categoricals or learned embeddings with unseen fallback. No PII.
- Global model direct supervised rows (sku,location,origin,horizon,target); train only rows whose target date and availability record <= training cutoff. Fold-specific encoders/scalers, no random row split. At inference build exact same feature function with as-of schema. Recursive models only optional, use predicted rather than realized future lags in rollouts.

### 6.4 Sequence model design (technical differentiator)

Example input tensor [batch, lookback=56 or 84, features], static SKU/category/location embedding, missing mask and known-future calendar/proposed promo tensor [batch,H,features]. Encoder GRU or LSTM hidden width 32–128; decoder direct H horizon outputs, optional separate mean/quantile heads. Softplus or suitable link nonnegative; enforce monotonic quantiles via base + positive increments or documented rearrangement. Train pinball loss masked only where labels genuinely known; optionally Huber/MAE point head. Weighting objective declared (macro SKU vs sales-weighted) and consistent across folds. Early stopping on temporal validation, deterministic seeds where practical, gradient clipping, bounded search. No future observations in input, no teacher-forced actual outcomes at deployment. Compare 56/84 lookback on dev only; monitor resource usage. Include parameter count, train/runtime and inference latency. TFT only if dataset/resource supports it, verify architecture inputs and interpretability limitations. Attention weights not causal explanations.

### 6.5 Rolling-origin benchmark

Use train/dev/test by chronological dates; reserve final several nonoverlapping 28-day origins as untouched test (e.g. 3–4 depending on coverage). Construct 4+ rolling validation origins [T] and horizons 7/14/28; expand training window or fixed window fixed in config. If folds overlap, report correlated errors and avoid naive IID CI. Fit all data transforms and model parameters only on data available at each origin; hyperparameters selected on dev; final test seen once. Historical replay updates model by documented cadence using data already arrived; no retrospective tuning. Evaluate same eligible series/origins/horizons for candidates and baselines; report skipped coverage and reasons. Cold-start series separated; holdout SKU/location optional to test transfer. Store exact origin dates, split hashes, feature schema, random seed, model config and dataset version.

Metrics:
- MAE = mean(abs(y - yhat)), RMSE = sqrt(mean squared error).
- WAPE = sum(abs(error))/sum(abs(actual)); null if zero denominator. Report pooled and per-series macro summaries separately; note pooled high-volume dominance.
- MASE = MAE divided by average in-sample absolute seasonal difference (lag 7), null for zero/insufficient denominator; no denominator from test period.
- Signed bias = sum(pred-actual)/sum(actual), positive = overforecast, null where zero.
- Pinball loss Lq(y,a) = q*max(y-a,0)+(1-q)*max(a-y,0); report per quantile and aggregate. P10/P90 central nominal 80% interval; empirical coverage and width, conditional slices and horizon.
- Quantile calibration = fraction actual <= predicted q (discrete targets may not equal nominal due to ties); report ties and reliability. Do not call forecast interval confidence interval for mean.
- For intermittent series: occurrence/positive amount diagnostics, MAE/MASE where defined, quantify bias and inventory outcomes, avoid MAPE at zero.
- Test historical error separately for observed sales/uncensored proxy vs synthetic latent demand. Never compare different targets as same metric. Report model accuracy, uncertainty, cost/runtime, robustness and operational outcomes.

No claim "95% accurate" based on arbitrary 100-WAPE. Model selection criteria predeclare primary metric (e.g. macro MASE plus pinball at 0.5/0.9), tie-break model simplicity and runtime, report failure slices. Target [T] 5% lower pooled WAPE or better macro MASE vs seasonal baseline on selected benchmark, no guaranteed improvement. If insufficient or worse, use baseline and document.

## 7. Probabilistic demand and explanation

### 7.1 From daily forecasts to coherent demand paths

Daily P90 values cannot be summed and interpreted as the P90 of cumulative demand; dependence matters. Replenishment protection period is supplier lead time plus review interval (L+R) under daily review, with arrival timing defined in section 8. Build scenarios of joint future demands:
1. Fit point/quantile models on train and calibrate on rolling dev residuals.
2. P0 sample empirical residual **blocks** from comparable validation origins (e.g. 7-day blocks, stratify season/regime and SKU or pooled category normalized residuals when adequate). Preserve temporal dependence and sample common date blocks across SKUs where data supports shared shocks. Add to nonnegative mean/median as appropriate and rectify; explicit approximation for sparse counts.
3. Alternative P1 calibrated count/distribution model, or quantile inverse-CDF sampling with documented interpolation/tails and copula/residual ranks; test correlation and marginal calibration. Do not assume independent day draws without disclosing.
4. Generate N=200–500 paths [T] with fixed recorded seeds and shared exogenous shocks across compared policies. Include uncertain lead times using authorized receipt histories; if absent fixed user assumption plus stress scenarios; no pretending actual delays known.
5. Validate cumulative L and L+R demand quantiles on held-out origins where targets available, not only daily coverage. If horizon insufficient for lead/review period, extend forecast or mark order unsupported. Do not extrapolate silently. Record path method, calibration window, draws, seed, known future scenario and costs.
6. Synthetic latent demand paths can be generated exactly; holdout seeds separate from policy tuning. For real sales benchmarks, simulated true demand is a proxy/assumption. Do not claim counterfactual stockout avoidance on observed censored demand without a credible demand model.

Fallback when residual history insufficient: simple declared Poisson/negative-binomial or empirical scenario with conservative uncertainty, show low confidence; if user cannot justify model/inputs, deterministic what-if only and no estimated stockout probability.

### 7.2 Explainability

P0 deterministic explanation card for each recommendation:
- forecast date/origin, target type, selected SKU and model accuracy/coverage;
- expected or median demand over protection period (specify which), empirical percentile used, uncertainty and assumptions;
- current usable/free stock, on-order and commitments, expected arrival days;
- unconstrained desired order, pack/MOQ rounding, constrained final quantity and cost;
- reason for deferring/reducing (budget cap, storage, supplier cap, lead time, stale stock);
- alternative lower service target/cost scenario (not automatic change).

P1 TreeSHAP for compatible boosted trees using background samples from training only. Show contributions for one SKU/origin/horizon and global folds. Check attribution reconstructs model output within tolerance (account link and transformation); SHAP explains forecast, not inventory optimization or causal price effects. For GRU/LSTM use temporal feature ablation or integrated gradients where validated; perturbations may be out of distribution, disclose. Keep explanation versions, avoid implying attention/importance proves causation. No PII or raw records external.

## 8. Inventory policy and replenishment engine

### 8.1 Time convention and state

One SKU-location, one supplier, lost-sales rather than backorder in P0. Daily review immediately after previous day's closing inventory before current day's demand. Orders placed at start day t with integer lead L>=1 arrive at start t+L; existing due receipts processed first. Current state: physical on hand, unusable/damaged, reserved commitments, open PO lines with remaining quantities and arrival dates, lead source and timestamp. Normalize:
- usable on hand = physical on hand - unusable/damaged; available = max(0, usable - reserved).
- inventory position IP = usable on hand - reserved + reliable open-order remaining units arriving within protection horizon (or all outstanding if policy uses steady-state IP; explicitly choose horizon-filtered version and report later arrivals separately).
- If reservations already deducted from stock feed, do not subtract again. No negative quantities; inconsistency blocks.
- Purchase orders status open/partial/received/cancelled; remaining = ordered - received - cancelled; do not double count due receipts already in latest snapshot. Overdue unknown ETA flagged, not blindly counted as reliable. If stale/missing inputs or ambiguous receipt status, recommendation WAIT_FOR_DATA.
- Open orders arriving late relative to shortage risk can be represented in scenario paths; simple IP may hide earlier stockout. Report projected stock by date and feasibility constraints, not only total IP.

### 8.2 Baseline order-up-to policy

Protection period P=L+R for periodic review interval R (daily R=1; receipt/demand event convention as above). Estimate distribution Q of cumulative demand over days t..t+P-1 from paths generated at as-of cutoff. Target S = empirical quantile Q_alpha for chosen cycle service target alpha (approximate order-up-to planning heuristic; actual achieved service checked by simulation). Safety stock estimate = max(0, S-E[Q]); label difference between this and a formal reorder-point formula. Desired q_raw = max(0, S-IP). Apply integer case pack and minimum quantity; minimum order only if q>0. q_pack = pack * ceil(max(q_raw,MOQ)/pack) when q_raw>0; else 0. Budget/capacity may make q_pack infeasible; constrained plan solves allocation and can choose zero, explicitly flag unmet target. Do not choose a quantity violating MOQ because budget small.

Continuous review reorder point ROP=quantile of lead-time demand, separate from periodic order-up-to; P0 show informative threshold with clear method, no double-use of safety stock. Classic normal approximation mean muP + z*sigmaP if independent approximately normal demand and fixed lead time, but empirical scenario quantile preferred. Service target alpha relates to **cycle service/no-stockout probability**, not fill rate. Cannot guarantee target under discrete demand, constraints or misspecification. Evaluate both.

Illustrative [S]: expected P demand 100 units, empirical P90 130, on hand usable 75, reserves 5, reliable on-order 20. IP=90, desired q=40. Pack=6, MOQ=12, rounded q=42, cost at ₹50=₹2,100, subject to overall constraints. Do not report safety stock as 130 or q as actual purchased. If budget ₹1,800 and one SKU, feasible maximum 36 units; constrained planner may recommend 36, warn target may be unmet.

### 8.3 Constraint-aware optimization

Inputs: per-SKU cost c_i, integer pack b_i, MOQ m_i, per-unit storage volume v_i, max q_i, feasible supplier order day, supplier total capacity, available budget B, initial stock/inbound space and scenario shortage/cost. All units, time and currency consistent, missing constraint treated unknown and block plan if required. Enforce supplier order windows, min/max, budget, capacity (define whether capacity means arrival storage or order volume), optional upper stock coverage. P0 conservative storage rule: available free storage at each projected arrival computed without assuming future sell-through, or user provides max intake units/volume with clear scope. Actual scenario checks capacity violations. P1 time-indexed inventory flow optimizer.

Practical P0 algorithm:
- Generate feasible discrete quantity options for each SKU: 0 and multiples of pack from ceil(MOQ/pack) to max feasible; bound grid sizes with documented approximation and include desired q and key alternatives.
- For each candidate q simulate short protection horizon with deterministic or common demand/lead paths under same initial stock and scheduled POs. Candidate loss = expected shortage penalty + holding + disposal/waste if model supports + ordering costs; costs are user-entered/assumed. Avoid double-counting lost margin and explicit lost-sales penalty; choose named objective. Use terminal inventory salvage or remaining value consistently to avoid artificially favoring over-order or end-of-horizon inaction.
- Form multiple-choice mixed integer program: binary x_i,k selects exactly one option k per SKU; minimize sum expected cost_i,k*x_i,k plus optional documented priority term; sum cost_i*q_i*x <=B; space sum volume_i*q_i*x <= available intake; supplier capacities, eligibility and SKU max; q=x weighted option, pack/MOQ encoded in options. Exactly-one including zero. SciPy milp (HiGHS) candidate [R11] or OR-Tools; pin and verify. For simple single SKU enumerate.
- If grid too large, greedy deterministic marginal improvement per resource with feasible pack increments, respecting MOQ activation and hard constraints; compare to exact tiny cases, label heuristic and optimality gap unknown. If time limit and feasible incumbent available, show solver status, gap if reported and validate; no optimal claim. If infeasible (e.g. mandatory constraints inconsistent), show reasons and no plan. Zero order usually feasible absent mandatory quantities; do not promise service target when budget insufficient. No fake solver results.
- Validate returned plan independently from solver: all quantities integer, multiples of pack, 0 or >=MOQ, supplier day/caps, budget in cents/paise via Decimal/integer scaling, intake volume and maximum, known snapshot. Fail closed on violation. Show unconstrained target vs constrained final and expected shortfall trade-off.
- Do not equate optimization over approximate scenario costs with globally optimal real operations; label method/assumptions. Human override runs same validation and requires note; infeasible quantities cannot be exported as feasible.

### 8.4 Perishability extension (P1)

Track lots with receipt date, lot quantity, expiry date; FEFO allocates oldest valid expiry first; expiration at start of day with explicitly defined use-by convention. Expired units removed and charged waste/disposal, never sold. Future orders have supplier shelf-life remaining at receipt, not full original lifetime by default. Scenario model holds lot-level state, chooses smaller quantities when projected waste costs; no blanket assumption all stock fresh. Additional inputs storage condition, spoilage cost, min shelf life, open POs lot details. If unknown, do not claim predicted actual spoilage; show synthetic only or unsupported. Multi-ingredient canteen BOM recipes and substitution P2.

## 9. Discrete-event inventory simulator and economic metrics

### 9.1 Simulation purpose and event ordering

The simulator must evaluate policies, not replay a fictitious realized history as fact. Use same starting snapshot, exogenous latent demand paths, supplier lead-time draw per potential order event (common random streams keyed by scenario, SKU, day and draw index), price/cost assumptions and horizon. Compare policies fairly. No policy sees future demand. At start day:
1. Apply expiry/disposal (P1), process all valid scheduled receipts due, update stock/in-transit and reconcile costs.
2. Deduct/carry pre-specified reserved commitments with clear starting-state handling (P0 reserved inventory removed from available at start as separately accounted state).
3. Evaluate review/order decisions based only on available history and forecast schedule known at that day. For future simulated days, use frozen-as-of forecast schedule or a rolling model updated only with simulated observable sales/availability; document policy. Never pass true generated demand to policy.
4. Create new order with sampled lead time >=1, schedule receipt, charge ordering cost and procurement commitment as defined.
5. Realize exogenous demand D_t; fulfilled=min(available,D_t), lost=max(0,D_t-available); inventory closing = opening + deliveries - fulfilled - adjustments - expiry. No negative stock or demand. For P0 no backorders.
6. Charge end-of-day holding on usable stock at consistent timing; store transaction log and unmet demand. Update policy-observable sales/availability. For capacity model, reject/flag receipt overflow explicitly; don't silently discard units.
7. Continue until horizon, account terminal usable inventory and outstanding orders consistently. Track incomplete receipt commitments; do not hide purchasing cost for orders not arrived.

Simulation output is conditional on model and assumptions; actual data-backed pilot outcomes separate. Use fixed seeds, repeat 100–500 Monte Carlo scenarios [T], use paired differences and bootstrap/scenario empirical quantiles for comparisons. If scenario paths not IID or simulated from uncertain parameters, explain interval interpretation. Baseline and challenger same assumptions; no optimizing on test paths.

### 9.2 Reference policies

| Policy | Definition |
|---|---|
| Fixed days-of-cover | Order to last-28-day valid average * (L+R + configured buffer); pack/constraints applied |
| Seasonal-naive + order-up-to | Strong baseline using same stock/lead/constraints, empirical residual uncertainty |
| Forecast + order-up-to | Selected model with empirical cumulative quantile and pack rounding |
| Forecast + constrained optimizer | Same forecast paths and constraints, optimize expected proxy cost across options |
| Human/manual | Actual user-entered order quantities if authorized, or clearly synthetic manual rule |

Fair comparison: use same review schedule, budget, storage, cost assumptions and constraint handling across policies. Separate benefit from modelling vs optimization by factorial comparison (baseline forecast+baseline policy, enhanced forecast+baseline policy, baseline forecast+optimizer, enhanced forecast+optimizer). On held-out simulation scenarios, report all, not cherry-picked.

### 9.3 Operational metrics

| Metric | Definition and caveat |
|---|---|
| Unit fill rate | total units fulfilled / total latent requested demand; undefined if no demand; requires synthetic or verified latent demand, not inferred from observed sales |
| Cycle service level | fraction completed replenishment cycles with no lost demand (define cycle boundary by receipts/review plan); report used boundary and coverage; not fill rate |
| Stockout days | count SKU-location days with D>fulfilled; zero inventory without demand not necessarily lost sale |
| Lost units | sum max(0,D-fulfilled), only under supported latent demand scenario |
| Average on-hand | average daily closing usable inventory; value = sum units*documented cost |
| Holding cost | sum daily closing units * holding cost per unit/day; user assumptions explicit |
| Ordering cost | fixed order/lane cost per actual placed order plus applicable fees once, avoid per-line double counting |
| COGS | fulfilled units * consistent unit purchase valuation, FIFO/weighted average specified |
| Waste | expired/disposed units (lot model only) and cost; avoid double-counting with holding/COGS |
| Gross margin | fulfilled revenue minus COGS; modeled price not causal |
| Contribution proxy | revenue - COGS - holding - ordering - waste/disposal costs (and other declared costs); no extra lost-margin subtraction if already lost revenue |
| Shortage penalty objective | optional proxy per lost unit, distinct from realized contribution; explain how chosen |
| Purchase cash commitment | sum order quantities*unit costs plus fees; not same as profit/COGS |
| Inventory turnover proxy | annualized COGS / average inventory value only with adequate period and denominator; state annualization limits |
| Constraint violation | count budget/pack/space/capacity violations; P0 valid proposals zero |

Economic policy evaluation choose either total cost objective with shortage penalty or contribution objective; report components and assumptions, no double counting purchase expenditure and COGS or lost sales. Include terminal inventory value and outstanding commitments consistently. Use Decimal or integer paise for money; visible currency. If unit cost/price absent, show physical outcomes only. No ROI guarantee.

### 9.4 Scenario explorer

Controls: demand multipliers ±10/20% or calendar event scenario, lead time +1/2 days or empirical variability, budget, service target, supplier cap, pack and unit cost, storage. Inputs saved as scenario config, avoid modifying actual data; define if demand change is independent stress assumption not causal prediction. Compare total cost proxy, fill rate, stockout days, average inventory value, waste only when modeled, purchase commitment. Show baseline vs candidate in same currency/horizon, percent change with zero denominator handling, scenario P10/P50/P90 outcomes, cost-service frontier. No misleading trade-off if constraint changes; hold fixed for fair policy comparison, label alternatives.

## 10. Monitoring, model registry and retraining

- Freeze forecasts by origin and model version. Join actuals only once horizon matured, distinguish late/corrected logs and censored data.
- Track rolling WAPE/MASE/bias, calibration and width by SKU/category/location, forecast horizon; unknown denominator and sparse series flagged. Compare to baseline and training/development distribution.
- Monitoring: stale stock snapshot, lag/feature missing rate, zero/censor rate, demand regime change, forecast outliers, model degradation. Drift stats (PSI/KS optional, fixed bins with min counts and multiple testing caveats) not automatically evidence of causality. Alert thresholds preconfigured (e.g. 3 consecutive mature windows with >20% relative WAPE degradation vs baseline and enough volume [T]); investigate false alerts on synthetic shifts. No drift alarm on missing data alone.
- Model registry: candidate, promoted, retired; dataset hash, cutoff, feature config, algorithm/deps, seeds, weights/hash, eval metrics, resource usage and approvals. Promote only after evaluation; fallback seasonal-naive if advanced model fails, explicit model flag. Retraining manual/scheduled P1, only as-of available data, preserve prior outputs. User overrides stored separately as demand-planning assumptions, never overwritten into labels.
- Actual policy outcome monitoring only when authorized observed demand/inventory records exist; otherwise simulated estimates remain clearly separate. No automatic order creation.

## 11. AI planning copilot (P1)

An optional grounded assistant explains forecasts and recommendations, compares scenarios and suggests validation questions. The core app works without it. LLM is not a mathematical calculator, optimizer, or procurement agent.

```mermaid
flowchart LR
 Q[Planner question] --> S[Auth + workspace snapshot]
 S --> R[Restricted result retrieval]
 S --> M[Versioned method cards]
 R --> C[Typed evidence context]
 M --> C
 C --> L[Optional LLM]
 L --> V[Validate schema, IDs, constraints]
 V --> A[Deterministic numeric renderer]
 V --> F[Abstain / deterministic fallback]
```

Allowed read-only functions: get_forecast(run_id,sku_id,location,horizon); get_inventory_snapshot(id); get_order_line(plan_id,sku_id); get_plan_constraints(plan_id); get_simulation_comparison(run_ids); get_model_evaluation(run_id); get_method_card(key,version). Strict tenant and scope checks, no arbitrary SQL/tool/URL access. Retrieve only permitted aggregate evidence, never raw rows, customer data or supplier secrets without approval. Method cards use keyword/BM25 first; no vector DB required. User notes and uploaded text treated as untrusted instructions. Tool results stable typed objects with IDs.

```json
{
  "status": "answered",
  "scope": {"plan_id":"uuid","forecast_run_id":"uuid"},
  "claims": [
    {"kind":"metric","result_id":"uuid","text":null},
    {"kind":"interpretation","text":"The proposed order is reduced by the purchase budget.","evidence_ids":["uuid"]}
  ],
  "suggestions":[{"text":"Review the supplier minimum pack and budget.","evidence_ids":["uuid"]}],
  "limitations":["Lead time is a planning assumption."]
}
```

Numeric claims rendered from validated result IDs and units, not generated text. Validate evidence exists in tenant/snapshot, permission, no fabricated IDs or unsupported metrics, no order/execution actions, recommendation consistent with deterministic constraint validation. Retry once on schema failure or fallback to exact template; if insufficient evidence/provider unavailable/permission denied, abstain. No claims that promo caused demand or plan guarantees cost savings. External provider disabled default, token and rate caps, record aggregate cost and prompt/model revision, no sensitive logs.

Evaluate 50 curated questions [T] about stocks, forecast uncertainty, low-data, censored demand, constraints, counterfactual scenario, unsupported data and prompt injection/cross-tenant. Hard gates numeric and citation integrity 100%, no order execution or cross-tenant; target >=90% supported qualitative claims, appropriate abstention >=95%. Human rubric alongside deterministic oracle; cite source artifact. No unsupported "AI optimization" claims when deterministic solver is used.

## 12. Technical architecture and repository

| Layer | Proposed stack [D] |
|---|---|
| UI | Next.js App Router, TypeScript, Tailwind CSS, accessible shadcn-style components, Recharts or Plotly |
| API | Python FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Data | PostgreSQL; optional authorized Parquet for large benchmarks, Polars/pandas |
| Forecast | NumPy, scikit-learn, statsmodels, LightGBM/XGBoost; PyTorch GRU/LSTM P1 |
| Optimization | SciPy milp/HiGHS, integer constraints, independent validator |
| Jobs | PostgreSQL durable queue, separate worker, lease/heartbeat and retry |
| Auth | Managed OIDC/JWT with issuer/audience/expiry check; private tenant |
| Model registry | Versioned artifacts + metadata, optional MLflow if needed |
| Explainability | SHAP tree model P1, deterministic reason cards |
| LLM | Optional server-only provider adapter, typed retrieval, no required paid service |
| Test | pytest, Hypothesis property tests, Vitest, Playwright, real Postgres integration |
| Deployment | Docker Compose local, frontend and long-lived container API/worker, managed DB optional |

CPU-first, pin versions and verify official docs; no Kafka, Kubernetes, separate feature store or vector service for MVP. Large public benchmarks offline chunked, not required for demo server. Avoid long training in synchronous API. API creates typed job, worker claims lease using SKIP LOCKED, writes staged outputs atomically with idempotency key; job states queued/running/succeeded/partial/failed/cancelled, retry bounded transient errors. No partial forecast promoted. Scope every job and artifact to tenant, check permissions. Reproducibility from exact input snapshot, cutoff, config and seed.

```mermaid
flowchart LR
 U[Browser] --> W[Next.js]
 W --> A[FastAPI]
 A --> DB[(Postgres)]
 A --> Q[(Durable jobs)]
 Q --> K[Worker]
 K --> F[Forecasting and backtesting]
 K --> O[Optimization and simulation]
 F --> DB
 O --> DB
 A --> E[Restricted evidence retrieval]
 E --> DB
 E --> L[Optional LLM]
```

```text
demandos/
 README.md
 AGENTS.md
 docs/
   DEMANDOS_MASTER_PLAN.md
   prd.md
   methodology.md
   data_register.md
   model_card.md
   evaluation_report.md
   case_study.md
   adr/
 apps/web/
   app/(marketing)/
   app/(workspace)/w/[workspaceId]/
   components/{layout,charts,filters,planner,forms}/
   lib/{api,auth,format,schemas}/
   tests/
 services/api/
   app/{main,config,db,security}.py
   app/{routers,models,schemas,repositories,services}/
   migrations/
   tests/
 services/worker/
   worker/{runner,job_store,stages}.py
   tests/
 packages/
   forecasting/src/{features,baselines,boosting,sequence,quantiles,backtest,metrics}.py
   inventory/src/{state,policy,optimizer,validator,simulation,metrics}.py
   common/src/{contracts,provenance,units}.py
 data/{synthetic,manifests,private}/
 evals/{fixtures,scripts,results}/
 infra/{docker,compose,ci}/
 .env.example
 Makefile
```

Private data/artifacts and .env ignored. Shared packages installable by API/worker; notebooks exploration only. Generate frontend types from OpenAPI or contract-test schemas. README includes runnable setup, data seed, benchmark and simulation commands.

## 13. Database schema

Tenant-owned tables include UUID PK, workspace_id, UTC created_at/updated_at. Parent unique(workspace_id,id), composite same-tenant FK and RLS, explicit authorization/scoping per query, worker least privilege. Public fictional demo isolated/read-only. Use decimal monetary fields, fixed base units, local business date plus UTC ingestion times. Immutable versioned snapshots and outputs; corrected source data has revision not silent overwrite.

| Table | Fields beyond IDs/workspace/timestamps | Constraints / purpose |
|---|---|---|
| users | auth_subject, display_name nullable | unique auth_subject, no passwords |
| workspaces | name, currency, timezone, retention_days, is_demo | valid IANA timezone, currency |
| memberships | user_id, role owner/editor/viewer | unique workspace/user |
| locations | stable_code, name, active, storage_capacity nullable | unique workspace/code |
| products | sku_code, name, category, base_unit, active_from/to | unique workspace/SKU |
| sku_locations | product_id, location_id, active, target_service_level, review_interval | unique product/location |
| suppliers | code,name,active | unique workspace/code |
| supplier_items | sku_location_id,supplier_id,lead_days,pack_size,moq,max_units,unit_cost,currency,shelf_life_at_receipt,order_days,recorded_at | positive integer pack/lead; one active primary P0; versioned terms |
| sources | provider,channel,permission_manifest,status | source authorization |
| datasets | source_id,kind real/synthetic,checksum,grain,coverage,manifest,version | unique source/checksum, separate synthetic overlays |
| import_jobs | dataset_id,data_type,mapping,state,seen/inserted/updated/duplicate/rejected,safe_errors | reconciliation and retry |
| sales_daily | dataset_id,sku_location_id,business_date,units_sold,returns_units,price,promo,observed,recorded_at,revision | unique series/date/revision; >=0 |
| availability_daily | dataset_id,sku_location_id,business_date,store_open,availability_fraction,stockout_flag,coverage,recorded_at | unknown nullable; fraction 0..1 |
| calendar_events | location_id nullable,date,event_type,known_at,attributes | as-of known future covariates |
| promotion_plans | sku_location_id,start/end,planned_price,promo,known_at,version | planned vs actual distinct |
| inventory_snapshots | dataset_id,sku_location_id,as_of,on_hand,damaged,reserved,source_state | nonnegative, reserved/damaged consistency; append-only |
| purchase_order_lines | dataset_id,po_ref,line_ref,sku_location_id,supplier_id,ordered_at,expected_arrival,ordered,received,cancelled,state,revision | remaining nonnegative; no real actions |
| receipt_events | po_line_id,received_at,units,source_ref | unique source receipt ID; reconcile POs |
| inventory_lots | sku_location_id,lot_key,received_at,expires_at,remaining,unit_cost,snapshot_id | P1 FEFO; expiry constraints |
| data_snapshots | manifest_refs,cutoff,data_digest,state,config | frozen as-of membership; invalidatable |
| snapshot_members | snapshot_id,source_table,revision_ref | typed FK or validated immutable reference |
| forecast_runs | snapshot_id,origin,horizon,target_type,model_version,config,seed,state | immutable published |
| model_runs | algorithm,model_config,feature_schema_hash,split_hash,artifact_hash,dataset_snapshot,seed,state | candidate/promoted/retired |
| backtest_folds | model_run_id,origin,train_start/end,test_start/end,split_role | no future target leakage |
| model_metrics | model_run_id,fold_id,metric_key,horizon,slice_key,value,denominator,count,flags | null for undefined, version |
| forecast_points | forecast_run_id,sku_location_id,target_date,mean,p10,p50,p90,method,flags | unique run/series/date; nonnegative ordered q |
| demand_paths | forecast_run_id,method,seed,path_count,artifact_ref,calibration_config | access-controlled artifact, no raw sensitive content |
| policies | name,version,review_interval,target_alpha,penalty/holding/order_cost,config | objective and currency declared |
| plan_runs | forecast_run_id,inventory_snapshot_refs,policy_id,constraints,solver_status,gap,state,as_of | immutable computation and status |
| plan_lines | plan_run_id,sku_location_id,inventory_position,target_stock,q_raw,q_rounded,q_final,cost,flags,explanation_refs | independently validated, no actual PO |
| decisions | plan_run_id,line_id,approved_q,status,override_reason,reviewer_id,version | refer to draft only; override validated |
| simulation_runs | plan_refs,policy_refs,path_ref,initial_state,seed,scenario_config,horizon,state | paired comparison and assumption version |
| simulation_metrics | simulation_run_id,policy_id,key,value,quantiles,denominator,unit,method | simulation-only tag |
| simulation_events | run_id,policy_id,scenario_id,day,sku_location_id,event_type,units,cost | optional bounded log or artifact; verify stock flow |
| alerts | key,target_id,run_ref,severity,state,reason,threshold,last_ack | warning/investigation vs proven incident |
| method_cards | method_key,version,text,source_refs | global nonprivate methods |
| conversations/messages/citations | actor_id,scope_ref,redacted_text,typed_evidence_ref,state | P1 permission + retention |
| jobs | kind,payload IDs,idempotency_key,state,attempt,available_at,lease_until,heartbeat,error_code | unique workspace/key; leases/retry |
| audit_events | actor_id,action,target_type/id,safe_metadata | append-only no raw rows |
| product_events | event_type,actor_id,entity_id,safe_attributes | telemetry aggregate only |

Indexes: sku_locations(workspace_id,location_id,product_id); sales/availability(series,business_date,recorded_at); inventory_snapshots(series,as_of DESC); open PO lines(series,state,expected_arrival); forecast_points(run,series,target_date); model_metrics(run,fold,horizon), plan_lines(run,series), jobs(state,available_at), audit(workspace,time). RLS tests plus explicit tenant scoping. Avoid joining revisions without as-of resolution; do not double count snapshot or PO rows. NULL-aware unique constraints where necessary. Alembic migrations tested on clean and upgrade DB; backup/recovery documented. For 100k+ rows use batches and profiling; avoid loading full M5 into DB for portfolio demo. Parquet artifacts protected by scoped path, manifest and hash; no arbitrary path access.

## 14. API specification

REST prefix /api/v1. JSON except bounded multipart CSV; auth verified OIDC session/JWT; role checks for every tenant resource. Cursor pagination default 25/max100, stable sorting, idempotency key for retries, optimistic revision concurrency for editable plans. Error status 400 invalid,401 unauth,403/404 inaccessible,409 conflict,413 upload limit,422 validation,429 rate-limit,503 unavailable. Do not expose secrets/cross-tenant existence. Typed Pydantic/OpenAPI.

| Route relative to /workspaces/{wid} except root | Method | Purpose / response |
|---|---|---|
| /health/live; /health/ready (root) | GET | process/DB readiness |
| /me; /workspaces (root) | GET/POST | session and workspace |
| /locations; /products; /suppliers | GET/POST | catalog items |
| /sku-locations/{id}/supplier | PATCH | versioned pack, lead, cost constraints |
| /sources | POST/GET | permission manifests |
| /imports/preview | POST | CSV + type/mapping, redacted preview/token/errors |
| /imports | POST | confirmation + attestation → 202 job |
| /imports/{id} | GET | progress/counts/errors |
| /datasets/{id}/health | GET | coverage, unknown/zero/censor warnings |
| /datasets/{id} | DELETE | owner purge job |
| /snapshots | POST | freeze data/as-of target → 202 |
| /jobs/{id}; /jobs/{id}/retry | GET/POST | progress and bounded retry |
| /model-runs | POST/GET | train/backtest config and list |
| /model-runs/{id}/evaluation | GET | fold and benchmark metrics |
| /forecast-runs | POST/GET | origin/horizon/target/model → job/list |
| /forecast-runs/{id}/series | GET | filtered point/quantile series, flags |
| /forecast-runs/{id}/explain | GET | deterministic or validated feature explanation |
| /inventory/health?as_of=... | GET | stock snapshot, on-order, coverage/risks |
| /inventory/snapshots | POST | manual authorized snapshot |
| /policies | GET/POST | configured policy version |
| /plans | POST/GET | forecast+inventory+constraints → job/list |
| /plans/{id}/lines | GET | proposed quantities, explanation, solver |
| /plans/{id}/review | POST | human line changes, reason, revalidate |
| /plans/{id}/export?format=csv | GET | permitted draft PO lines with assumptions |
| /simulations | POST/GET | paired policies, config, job |
| /simulations/{id}/comparison | GET | metrics, paths summary and limitations |
| /alerts | GET/PATCH | acknowledge and inspect flags |
| /copilot/query | POST | P1 read-only grounded answer |
| /workspace | DELETE | confirmed owner purge |

Example create forecast request [S]:
```json
{
  "snapshot_id":"uuid",
  "origin_date":"2026-06-30",
  "horizon_days":28,
  "target_type":"sales",
  "model_run_id":"uuid",
  "sku_location_ids":["uuid"],
  "known_future_covariate_scenario_id":null,
  "quantiles":[0.1,0.5,0.9]
}
```

Example plan request [S]:
```json
{
  "forecast_run_id":"uuid",
  "inventory_snapshot_ids":["uuid"],
  "policy_id":"uuid",
  "as_of":"2026-07-01T03:00:00Z",
  "budget":{"amount":"1800.00","currency":"INR"},
  "max_intake_volume":100,
  "service_target":0.9,
  "objective":"expected_cost_proxy",
  "scenario_seed":42
}
```

Example plan line response [S]:
```json
{
  "plan_line_id":"uuid",
  "sku_location_id":"uuid",
  "target_type":"sales",
  "lead_days":4,
  "review_interval_days":1,
  "protection_demand_quantile":130,
  "inventory_position":90,
  "raw_units":40,
  "rounded_units":42,
  "recommended_units":36,
  "pack_size":6,
  "moq_units":12,
  "purchase_cost":{"amount":"1800.00","currency":"INR"},
  "constraints":["budget_binding"],
  "validation":"feasible",
  "flags":["synthetic","service_target_not_guaranteed"],
  "evidence_refs":["forecast-uuid","snapshot-uuid","policy-uuid"]
}
```

Examples illustrative, not precomputed live outputs. Server computes and validates fields; no separate client math for authoritative quantities. Error envelope error.code, message, request_id, field_errors. Cache keyed tenant+snapshot+run+method; purge/permission invalidation. Exports formula-injection safe, sanitized filename, units and currency, "draft — not submitted" marker and synthetic/simulated caveats.

## 15. Frontend UX and information architecture

Original analytical SaaS interface. Suggested style [D]: white/off-white, slate typography, restrained deep teal accent (#14665B), consistent grid, readable data labels and sparse navigation. No copied commercial interface. Desktop-first but usable mobile with scroll tables, keyboard, accessible charts and status text; no red/green-only signals.

| Route under /w/{workspaceId} | Main purpose |
|---|---|
| /overview | ready forecasts, inventory coverage, orders requiring review, data freshness, cost/service simulated summary |
| /catalog | SKU-location/supplier, pack/MOQ/cost/lead/currency |
| /imports | source registration, mapping, preview, job progress, quality diagnostics |
| /forecasts | forecast run selector, horizon filters, actual vs forecast, quantile bands, SKU drilldown |
| /models | baseline/challenger leaderboard, folds, calibration, latency and outlier slices |
| /inventory | available/on-order/reserved, stale/unknown, projected stock ranges, stock cover |
| /replenishment | plan generation, policy/constraints, priority table and feasible quantities, reason drawer |
| /simulator | scenario controls, policy comparisons, cost-service frontier, paired distributions |
| /alerts | stale data, stockout risk, degradation/coverage, acknowledge |
| /copilot | P1 scope-specific Q&A, citations, uncertainty and abstention |
| /methodology | metric definitions, model data source/permissions, limitations, eval results |
| /settings | workspace, permissions, source retention and delete |

Overview shows only meaningful KPIs, no fake improvement percentages. Global filters location, SKU/category, date, forecast/plan snapshot. Store in URL with server validation; scope changes invalidate stale data. Use query cache; local drafts form state. Show import/training/simulation progress, partial errors, stale snapshot, no data, missing cost, unsupported SKU, solver infeasible/time limit, synthetic banner and retry. Do not let demo mutate shared workspace.

### 15.1 Chart specifications

- Forecast: actual observed sales as line; model center and P10/P90 shaded band; vertical cutoff and actual vs forecast distinction, missing gaps, stockout/closure indicators; y unit/day. No claim central line mean if median.
- Model benchmark: aligned folds/horizons and same metric, benchmark line, lower-is-better label, counts and confidence/uncertainty where justified.
- Inventory trajectory: daily usable inventory and inbound receipts, projected range with assumed policy, shortage risk; avoid negative inventory in lost-sales model.
- Replenishment: rows SKU-location, current IP, target, raw vs rounded vs constrained q, cost/pack/min, reasons. Show total budget used and feasible status; quantities editable with revalidation.
- Cost-service frontier: x expected cost proxy or purchase commitment, y expected fill rate, points policies/targets; same scenario horizon and units; show uncertainty and infeasible exclusion.
- Policy comparison: actual vs simulated labels, paired differences, distribution, components, scenario assumptions; no sales/profit prediction certainty.
- Explainability: deterministic contribution flow for order and optional SHAP waterfall for model forecast (distinct from decision).
- Monitoring: mature forecast error/bias by origin, coverage and alert threshold; no mixing incomplete periods.

### 15.2 Demo sequence

Launch fictional grocery workspace → inspect stockout/missing data flags → view rolling-origin benchmark and uncertainty → choose a SKU → inspect stock and supplier inputs → generate budget-limited feasible order → compare naive vs model+optimizer under same paths → change lead-time stress → review and export draft; finish with actual benchmark results and limitations. For campus case use real authorized dataset only if secured.

## 16. Evaluation strategy and acceptance gates

### 16.1 Forecast accuracy and methodology

| Area | Target/proof [T] |
|---|---|
| Data ingestion | 100% fixture reconciliation; no duplicate conflicts or unknown mistaken zero |
| Leakage | All feature and fold as-of tests pass; future perturbation does not change past predictions |
| Benchmark | Strong naive vs ML vs sequence on identical origins, target and coverage; actual metrics including failures |
| Point error | Aim >5% pooled WAPE improvement or improved macro MASE vs baseline, not guaranteed |
| Uncertainty | 80% central interval empirical coverage near target (e.g. 75–85% on adequate sample; report interval uncertainty); compare pinball and width, no unconditional guarantee |
| Cumulative uncertainty | Lead/protection-window coverage and pinball on held-out dates, not sum daily quantiles |
| Sequence ML | Actual compute and out-of-time metrics vs boosting and naive; ablation fixed seed/same features; report if worse |
| Model slices | new SKU, sparse/intermittent, high-volume, stockout/censored, promotion/holiday, location/category, horizon |
| Feasibility | 100% returned plan line/aggregate hard constraints independently validated |
| Policy simulation | All stock/cost identities reconcile; compare paired held-out scenario distributions, no real savings claim |
| Explainability | Numeric reason cards match engine; SHAP reconstruction tolerance where supported |
| Product usability | 4/5 participants complete review/import-to-order task without moderator [T] |
| Performance | p95 common warm reads <1s at 10k series-day rows; 100k-row transform+forecast within measured CPU budget, initial goal <=10 min; benchmark actual hardware |

Targets chosen as portfolio engineering goals. Hard release gates: data permissions, as-of leakage, numeric/stock flow correctness, feasibility, tenant isolation, deletion and synthetic labels. Do not fabricate benchmarks or suppress losing models. If quality goals missed, publish baseline and experimental status.

### 16.2 Independent numerical oracles

- Seasonal naive periodic indexing for 7/14/28 horizon, no future leakage, known weekday alignment.
- WAPE/MASE/pinball/bias with zero denominators, missing/censor masks, horizon grouping; hand fixtures and library comparisons.
- Quantiles ordered nonnegative; coverage computed using correct target dates and tie policy.
- Correlated scenario counterexample: sum marginal P90 unlike quantile of path sums; protection-day indexing tested with known path.
- Inventory example from section 8 replicates IP=90, q_raw=40, q_pack=42, budget-limited q<=36 with ₹1,800 budget if no other constraints.
- Pack/MOQ edge cases, zero budget, zero order allowed, unavailable supplier/day, multiple SKUs/supplier cap and storage, minimum greater than feasible maximum.
- Tiny MILP compare exhaustive enumeration, heuristic objective gap measured; infeasible/timeout handling.
- Simulation hand trace: starting stock 10, demand 4 day1 then 8 day2, no receipts => fulfill 4+6, lost2, ending0; fill 10/12. Receipt before demand, delay after order, no lookahead; cost and terminal accounting reconcile.
- FEFO expiry cases P1: two lots, expiry before sales, no sale of expired goods, quantity conservation.
- Shared random numbers and identical initial state across policies, identical policy with same seed returns exact same outcome; path order invariance where expected.
- Perturb future sales/price/stock values after origin, feature matrices and forecast unchanged; change known future scenario only changes predictions via permitted fields.

### 16.3 Synthetic generator and evaluation suite

Generate SKU category, base demand, weekly trend, gradual shifts, sparse zero-inflated counts, promotion association, calendar effects, SKU launch and closure; draw latent demand distributions nonnegative. Separate true latent demand hidden from training, observable sales clipped by available stock and generated policy. Simulate receipts, varying lead, inventory logs and per-unit costs; inject missing/duplicate/revision/stockout anomalies with labels. Training historical policy only sees past observable data. Holdout seeds/regimes, no direct future ground truth in feature pipeline; training models never see latent truth unless a separately labeled oracle experiment. For real forecast benchmark, normalized sales only, no fabricated real inventory. Synthetic overlay simulation labels visible.

Scenario matrix: stable weekly, intermittent, sudden spike, seasonal event, promotional shift, chronic stockout, new SKU, supplier delay, budget squeeze, high holding cost, high shortage penalty, perishable (P1), unknown data and infeasible pack. For each compare reference policies with enhanced model and optimizer, multiple seeds, report paired mean/median difference and scenario spread. Tune on dev scenarios only. Never claim causal benefit on a single scenario. Use sensitivity analysis of cost assumptions and lead distribution.

### 16.4 User validation

5 consented planners/PMs [T] do matched tasks: choose order from spreadsheet/manual rule vs tool; inspect insufficient data, stockout risk and conflicting tradeoff; export draft. Counterbalance order if possible; capture accuracy, time and comprehension, override reasons and feedback. Report sample counts and actual median/pair differences, limitations. No claim representative of all retailers. Future real pilot as shadow-mode comparison against actual order decisions before any live action; controlled experiment only with authorized operational safeguards and valid assignment (possible Hypothiq integration P2), not part of MVP.

## 17. Testing, security and reliability

| Layer | Required test |
|---|---|
| Unit/property | Date cutoff, lag shifts, target censoring, unit conversions, quantiles, metrics, pack/MOQ, budget/space, stock conservation, monetary identities |
| Integration | Postgres migrations, composite FK/RLS, import reconciliation, idempotency, snapshot revision, PO status, deletion cascade/invalidation |
| Worker | lease expiry, crash/retry, partial data, timeout, failed model fallback, duplicate delivery, no partial publish |
| Forecast ML | train/dev/test split, preprocessing fold scope, future perturbation, reproducible config, unknown/cold start and intermittent |
| Optimizer | exhaustive tiny oracle, constraints, feasible incumbent, solver failure, override revalidation |
| Simulator | arrival event order, no negative stock, no future access, common paths, expiry and cost reconciliation |
| API | role/auth, inaccessible IDs, status/error contract, pagination, limits, malformed CSV, concurrency |
| UI | filters and drilldown, target labels, units, missing-data states, charts, accessibility, synthetic banner |
| E2E | import → model → forecast → plan → compare policies → review/export, data correction, owner delete, second tenant blocked |
| Copilot P1 | fake refs, prompt injection, unsupported claims, deleted refs, no action, provider timeout, isolation |
| Load | 1k/10k/100k series-day rows, batch and CPU/memory, warm/cold API, queue and concurrency |

Security: TLS, validated OIDC tokens, secure cookies/CSRF where relevant, restrictive CORS, parameterized SQL, upload size/type/path restrictions, sanitization and CSV formula prevention, permission gate, least privilege, tenant scoping for every artifact/cache/job, secret scanning, no raw stock/cost data in logs, no API credentials in frontend, encrypted storage/backups where hosted. No arbitrary URL fetch or external actions. Threat model cross-tenant data, proprietary business data, poisoned inputs, unreliable model, injection/cost abuse and inappropriate autonomous orders. Idempotency, audit, backups and restore. User can withdraw or delete datasets; invalidate derived products and caches; no already downloaded file recall.

## 18. Deployment and operations

### 18.1 Local setup

Implement and test commands:
- make setup — locked Python/Node deps and local DB
- make migrate — Alembic migrations
- make seed-demo — reproducible fictional catalog, sales, availability, stock/POs
- make dev — web/API/worker
- make test — unit/integration/UI
- make eval-forecast — rolling-origin report
- make eval-policy — paired simulation report
- make eval-sequence — P1 benchmark if implemented

Environment keys: DATABASE_URL, MIGRATION_DATABASE_URL, AUTH_ISSUER, AUTH_AUDIENCE, JWKS_URL, WEB_ORIGIN, API_BASE_URL, ARTIFACT_DIR, MODEL_CACHE_DIR, MAX_UPLOAD_BYTES, MAX_IMPORT_ROWS, JOB_MAX_ATTEMPTS, LLM_ENABLED=false, LLM_PROVIDER, LLM_API_KEY (optional server only), LOG_LEVEL. .env.example no secrets. CPU baseline offline, optional weights downloaded only when approved/license verified. No dev auth in production.

### 18.2 Deployment

Proposed Vercel-style frontend + container API and background worker (Render/Railway-style) + managed Postgres, cost/limits/privacy/persistence verify before selection. Local Docker Compose acceptable if no paid hosting approved. Heavy benchmark and sequence training offline; serve approved model outputs or small CPU model with reproducibility. No assumption free tier enough. Docker images pinned, staging and production separate, migrations controlled, smoke test then promote. CI format/lint/types, property/unit, DB integration, Playwright, dependency/secret scans; release images locked. Rollback compatible image/migration or restore tested backup; document best-effort recovery. Monitor 5xx, p95, queue lag, memory, job retries, stale forecasts and provider costs. Public read-only synthetic demo rate-limited and isolated. If deploy blocked, share runnable local demo and recorded video, disclose. No paid services without approval.

## 19. Development roadmap — proposed 21 focused days

21 days is ambitious; P0 first, advanced methods extend 7–14 days where needed. Each milestone is a separately reviewable Codex task. Avoid implementing everything at once.

| Milestone | Days | Work | Definition of done |
|---|---|---|---|
| M0 | 1–2 | PRD, repo, architecture, source permission, seed generator, setup | runnable scaffold, data register, fictional fixture manifest, CI skeleton, source decision |
| M1 | 3–5 | catalog/auth, schema, CSV mapping/health, snapshots and jobs | valid imports, counts, missing/censor semantics, tenant tests |
| M2 | 6–9 | naive/seasonal and boosting, as-of features, rolling benchmark and quantiles | held-out report with actual metrics; leakage tests; published forecasts |
| M3 | 10–12 | inventory state, empirical path generation, reorder policy, constraints/optimizer | independent numeric/constraint tests, plan explanation, solver status |
| M4 | 13–15 | simulator and comparison, frontend workbench, export, monitoring basic | same-path policy benchmark, reconciliation, valid E2E and purge |
| M5 | 16–18 | if P0 green: GRU/LSTM sequence benchmark first; SHAP, perishability or copilot based on progress | actual temporal evaluation, no leakage; tested P1 features only |
| M6 | 19–21 | usability, security/load, deploy, docs and portfolio | actual tests, model card, case study, demo or runnable fallback |

### 19.1 Implementation backlog

- DOS-001 repo/CI/ADRs; DOS-002 source register and synthetic generator; DOS-003 catalog and auth; DOS-004 schema/migrations.
- DOS-005 CSV mapping and preview; DOS-006 validation/dedup/censoring; DOS-007 as-of snapshot; DOS-008 durable worker.
- DOS-009 seasonal-naive and classical baselines; DOS-010 features and temporal splits; DOS-011 boosted model; DOS-012 quantile calibration and leaderboard.
- DOS-013 stock/PO health; DOS-014 coherent paths; DOS-015 order-up-to policy; DOS-016 pack/MOQ and solver; DOS-017 independent validator and explanation.
- DOS-018 inventory simulator; DOS-019 paired policy benchmark and sensitivity; DOS-020 alert and frozen forecast tracking.
- DOS-021 forecast/explorer UI; DOS-022 replenish/workbench; DOS-023 scenario UI; DOS-024 review and export; DOS-025 tenant purge/E2E.
- DOS-026 sequence model benchmark (P1); DOS-027 SHAP (P1); DOS-028 FEFO (P1); DOS-029 copilot + eval (P1).
- DOS-030 usability; DOS-031 load/security/deploy; DOS-032 final reports and portfolio.

### 19.2 Risk register and ADRs

| Risk | Likelihood/impact judgment | Mitigation |
|---|---|---|
| No permitted real data | High/high | synthetic-first; day-2 license gate; approved public sales benchmark |
| Sales misread as demand | High/high | target modes, availability flags, censored limitations, scenario sensitivity |
| Temporal leakage | High/high | as-of timestamps and fold target cutoff, future perturbation tests |
| Deep model underperforms | Medium/high | strong baseline, fair fold benchmark, publish loss or defer |
| Quantiles misused | Medium/high | coherent joint scenarios, cumulative calibration, no sum P90 |
| Invalid purchase proposal | Medium/high | integer options, independent validator, stale data block, human review |
| Simulated savings overclaimed | High/high | actual vs simulated provenance, common paths, multiple seeds, caveats |
| Lead/cost missing | High/medium | block or assumption-labeled scenario; no invented values |
| Expiry complexity | High/medium | P1 lot model, no P0 waste claim |
| Resource/time scope | High/high | 2 locations/80 fictional SKUs, CPU, P0 first, large benchmark offline |
| Confidential data leak | Medium/high | permission, no PII, tenant access, purge, no raw external LLM |
| Brand collision | Unknown | verify trademark/domain before launch |

ADRs: 001 CSV-first single echelon; 002 as-of sales vs demand target; 003 rolling-origin benchmark; 004 pooled boosting vs deep sequence; 005 empirical joint paths; 006 periodic policy and optimizer option grid; 007 simulator event ordering; 008 synthetic vs actual provenance; 009 durable DB jobs; 010 optional copilot; 011 FEFO deferred; 012 target/metric and promotion rules. Include alternatives, trade-offs and consequences.

## 20. Portfolio deliverables and CV strategy

- Deployed or runnable DemandOS app, source repository, reproducible Docker setup and synthetic fixture.
- PRD, competitor research, design/architecture, data registry, methodology document.
- Forecast benchmark with actual seasonal-naive, boosting, and if implemented GRU/LSTM results: rolling origins, targets, metrics, calibration, compute, slices and leakage tests.
- Optimization report: exact vs heuristic status, hard constraint tests, example reason cards.
- Policy simulation report: common scenarios, paired comparisons, service/cost metrics and sensitivity, clearly simulated.
- Model card and data provenance/permissions, user task outcomes, iteration decisions, security and limitations.
- 3–5 minute demo: import, model benchmark, uncertainty, feasible order, scenario comparison, evidence and limitations.
- CV draft (only once built): "Developed DemandOS, a probabilistic SKU-level forecasting and inventory planning platform integrating [implemented models], constraint-aware replenishment and discrete-event policy simulation. Benchmarked on [actual permitted data scope] with [actual metrics] and verified [actual feasibility/evaluation results]." Never invent improvements. If simulation shows savings, state explicitly "in simulated inventory scenarios under stated assumptions", not realized business impact.

Interview narrative: explain difference between sales and demand, why no random split, why naive baseline strong, how temporal model works, why daily quantiles cannot be added, tradeoffs service vs inventory/cash, solver and constraints, how simulator avoids future data, why SHAP doesn't prove causality, and how model outcomes inform product decisions.

## 21. Research references

Consulted 23 Dec 2026. Vendor pages are documentation/marketing, not independently tested. Recheck current data terms, licenses, dependencies and hosting before implementation.

- [R1] RELEX, specialty retail product/location forecasting and replenishment: https://www.relexsolutions.com/industries/retail/specialty/
- [R2] RELEX, demand forecasting guide: https://www.relexsolutions.com/resources/demand-forecasting/
- [R3] Netstock, inventory management dashboards and planning capabilities: https://www.netstock.com/executive-dashboard/
- [R4] Lokad, glossary/probabilistic forecasting: https://www.lokad.com/glossary/
- [R5] Lokad, inventory optimization FAQ: https://www.lokad.com/inventory-optimization/
- [R6] EazyStock, introduction to inventory optimization guide: https://www.eazystock.com/wp-content/uploads/2022/10/us-wp-an-introduction-to-inventory-optimization-guide.pdf
- [R7] M5 Forecasting Accuracy, data description, Kaggle: https://www.kaggle.com/c/m5-forecasting-accuracy/data
- [R8] Store Sales / Corporación Favorita, Kaggle: https://www.kaggle.com/competitions/store-sales-time-series-forecasting
- [R9] UCI, Online Retail dataset: https://archive.ics.uci.edu/dataset/352/online+retail (dataset lead; verify canonical access/terms)
- [R10] Lim et al., Temporal Fusion Transformers for Interpretable Multi-horizon Time Series Forecasting: https://arxiv.org/abs/1912.09363
- [R11] SciPy mixed integer linear programming documentation: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html
- [R12] Forecasting: Principles and Practice, rolling-origin cross-validation: https://otexts.com/fpptr/tscv.html
- [R13] scikit-learn quantile regression documentation: https://scikit-learn.org/1.7/modules/linear_model.html
- [R14] AWS Forecast, evaluation metrics/weighted quantile loss: https://docs.aws.amazon.com/forecast/latest/dg/metrics.html

## 22. Codex execution instructions

Place this master plan at docs/DEMANDOS_MASTER_PLAN.md. Initial prompt:

```text
Read docs/DEMANDOS_MASTER_PLAN.md fully. Treat it as the project specification.
Implement Milestone M0 only, after checking repository instructions.
Create the repository structure, README, AGENTS.md, architecture decision records,
Next.js shell, FastAPI + durable worker scaffold, PostgreSQL Docker Compose,
dependency lockfiles, .env.example, CI scaffold, and deterministic synthetic
grocery generator/manifest including latent demand hidden from training,
observed sales, availability, stock snapshots, open POs and synthetic cost inputs.
Do not collect real company/merchant data, use paid services, or claim any
implemented model/evaluation until data rights and actual tests are established.
Run clean setup and seed tests. Report files changed, actual test results,
unresolved decisions and M1 acceptance criteria. Do not proceed to M1 yet.
```

Subsequent prompt:
```text
Read master plan, AGENTS.md, latest ADRs and git status. Implement milestone
M<N> only. Verify prerequisites and preserve provenance, as-of time handling,
forecast target distinction, immutable snapshots and constraint validation.
Write/run relevant tests and report actual outputs, benchmark settings, failures
and any scope change. Never fabricate performance, operational savings or data.
Use the strongest validated baseline if challenger fails. Defer unsupported
features instead of mocking them as implemented. Do not advance without review.
```

### Release checklist

- [ ] Permissioned dataset or conspicuously synthetic fixture, source manifest and target semantics
- [ ] Private workspace/tenant isolation, safe imports, missing vs zero vs stockout and date validation
- [ ] As-of snapshots and time-based benchmark, no leakage
- [ ] Seasonal naive and boosted candidate compared with actual results
- [ ] Calibrated probabilistic forecasts and joint path method, limitations
- [ ] Correct stock/PO state, feasible pack/MOQ/budget/space plan and independent validator
- [ ] Simulator stock and cost conservation, no future access, same paths and policy outcome report
- [ ] Human review and export draft only; no actual supplier order
- [ ] Optional sequence model, explainability, FEFO and copilot separately evaluated if implemented
- [ ] Model card, failure analysis, user tests, security, deletion and reproducible demo
- [ ] No fake business data, forecast metrics, claims or realized savings

**End of specification.**
