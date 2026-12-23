# DemandOS

Plan a draft purchase from daily sales, supplier terms and a dated inventory count. Compare forecasts, examine uncertainty, adjust constraints, replay five inventory policies and export a reviewed CSV. Runs locally without paid APIs, accounts or credentials. No supplier connection or order submission.

![DemandOS planning overview using generated grocery data](docs/overview.png)

[Watch the silent walkthrough](docs/tour.webm) · [Read the evaluation](docs/evaluation.md)

## Start here

**Windows** — install Python 3.11 or [uv](https://docs.astral.sh/uv/), then double-click `start.cmd` in the cloned folder. Keep the terminal open. The first launch downloads dependencies. Visit [DemandOS](http://127.0.0.1:8061). Stop with Ctrl+C.

**Any OS with uv** — run these from the repository root.

```sh
uv sync --locked --no-dev
uv run --frozen --no-dev python -m uvicorn app.main:app --host 127.0.0.1 --port 8061 --no-access-log
```

**Docker Compose** — run `docker compose up --build` and visit the same address. Stop with `docker compose down`. The named volume persists between restarts. Use only one launch option at once. For a different Docker port, set DEMANDOS_PORT in .env. The native server accepts a different --port argument.

**Python without uv** — create and activate a Python 3.11 virtual environment, run `python -m pip install -r requirements.txt`, then `python -m uvicorn app.main:app --port 8061 --no-access-log`. On Linux install libgomp1 if LightGBM reports missing OpenMP. On macOS use libomp. On Windows use the Microsoft Visual C++ runtime if the DLL loader reports missing runtime libraries.

The server creates its database and queues a small fictional grocery demo automatically. Wait for the first forecast. The browser UI has no Node build step. The machine-readable API schema is at [OpenAPI](http://127.0.0.1:8061/openapi.json). Use the app for writes, which require a custom header.

## Walkthrough

1. Open **Overview**. Filter by location and open a product to see stock, assumptions, pack rounding, and the reason for its suggested quantity.
2. Inspect **Models** for chronological comparisons. **Forecasts** shows actual sales, censored dates and resampled intervals. **Inventory** shows stock and risk without a new purchase.
3. In **Imports**, choose all six CSVs from [examples](examples). These are synthetic stationery products. Provide a name and source such as “DemandOS synthetic generator”, check both boxes, preview, then confirm. A new version is created only after confirmation.
4. Choose the snapshot, leave cutoff empty for its last sales day, review costs and train. Use 28 days for the first run. **Replenishment** shows shared budget and volume limits. Try a smaller budget and recalculate. An identical request retrieves the existing run.
5. In **Simulator**, select a supported product and compare policies. Repeat with a multiplier of 1.2 and up to two days of additional delay. All five rules use the same simulated conditions within each comparison.
6. Review the full order across locations. The live preview checks edited quantities and shows remaining cash and intake volume. Recalculate after changing constraints. Any override needs a reason. Saving freezes this review. Export the draft CSV. To revise an already reviewed run, change the planning inputs and recalculate.
7. Use **Alerts** to record an investigation or compare a frozen run with a later upload of the same series. Use **Settings** to delete the private workspace.

## Run checks and reproduce results

```sh
uv sync --locked
uv run python -m pytest -q
uv run ruff check app tests
uv run python -m app.report seed
uv run python -m app.report
uv run python -m app.sequence
uv run python -m app.loadcheck
```

These last four commands regenerate the synthetic example CSVs, the full forecast and policy report, the independent CPU GRU experiment and a disposable local load check. The reports retain losing models. Runtime varies. To run the Chromium workflow, leave the server running, install Node 22+ and run these in another terminal.

```sh
npm ci
npx playwright install chromium
npm test
```

For a silent browser walkthrough run `node tests/tour.cjs`. It records the local synthetic workflow to docs/tour.webm. Browser checks use an isolated cookie jar. Set BASE_URL to target a different local port. Make targets are available for Unix users.

## Scope and handoff

- [Evaluation and case study](docs/evaluation.md) · [Forecast and simulation data](docs/results.json) · [Sequence results](docs/sequence.json)
- [Data register and import rules](docs/data.md) · [Model card and methodology](docs/methodology.md) · [Architecture, limitations and operations](docs/operations.md)
- [Original product plan and proposed roadmap](DemandOS_Master_Project_Plan.md)

This is a local, single-operator implementation. **Keep it on loopback.** Browser cookies separate workspaces. There is no hosted identity provider or organization access control. Local data is stored in plain SQLite. Use fictional samples unless you have authorization and a suitable private environment. Keep state outside cloud-synced folders for private work. The demo cannot establish real demand, savings or commercial performance.
