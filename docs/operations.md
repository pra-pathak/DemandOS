# Architecture decisions and operating guide

## Local release boundary

This project implements the plan’s daily purchasing workflow as a trusted local application. The original proposal remains in the repository for the PRD, research and longer-term backlog. Proposed vendor comparisons and pilot targets are background material. No real adoption or partner claims are made.

| Decision | Reason and consequence |
|---|---|
| FastAPI serves a static HTML, CSS and JavaScript client | Same origin, one process and no frontend compilation. Native SVG and tables work without remote scripts. Playwright exercises the API contract through the UI. Next.js and generated TypeScript clients are deferred. |
| One SQLite database with compressed immutable snapshots | Simple portable setup. Jobs and objects are scoped by an opaque browser cookie digest. SQLite transactions publish completed runs atomically and enforce a single frozen review. This substitutes for managed OIDC, PostgreSQL RLS, Alembic, shared membership and per-user roles. Do not expose to a network or run multiple worker processes. |
| Durable local queue and one background thread | Requests deduplicate by owner and configuration. Only IDs and settings are queued. Recovery requeues interrupted jobs on startup, with a three-attempt bound. Failed jobs may be requested again. No distributed leases, horizontal workers or automatic model promotion. |
| Complete CSV versions and separate immutable outputs | Easy audit trail and correction comparison. Each version must contain all relevant history and stock. Current source timestamps cannot reconstruct unrecorded historic revisions. There is no live feed, incremental merge or supplier submission. |
| Sales and fully available proxy are distinct | No imputed latent demand. Frozen daily predictions and seven-day residual blocks support rapid scenarios. Sparse cases can lack intervals or be blocked. The GRU is an offline challenger. Tree contributions explain the prediction only. |
| Restricted integer allocation plus a separate validator | Bounded work on a laptop. A grid optimum need not be the best real decision. Shared limits govern the purchase draft. Replay studies isolated lines allowing them the entire daily budget. |
| Deterministic evidence and explicit abstention | Three supported questions retrieve the current line’s numeric facts and citation. No arbitrary natural-language execution, external LLM, embedding service or paid API. The expiry replay is experimental and isolated from release decisions. |

## Operations

Run from the repository root. Use the Python 3.11 environment pinned by .python-version. Keep a single Uvicorn process. First startup creates the schema and queues the demo. Do not call make migrate while another server uses the database because initialization recovers interrupted jobs. If a server is interrupted, restart it once. Check /api/v1/health/ready and the run selector. A failed run stores only its exception type. Review unsupported data and retry with corrected inputs. For readiness issues inspect disk space, permissions and available memory. Keep .env, data, browser tokens, logs and backups private.

The host allowlist is local only. No external CORS allowance. The browser sends X-DemandOS with value local for state changes. Requests are authenticated by possession of the HttpOnly, SameSite Strict browser cookie. The demo dataset and calculated plan are shared read-only. Reviews, simulations and acknowledgements on it belong only to the requesting browser. Different browser profiles and localhost versus 127.0.0.1 have different cookie stores. Losing that cookie loses access. There is no account recovery. The local system administrator can access the files. No managed secret store, TLS termination, at-rest database encryption or abuse protection is included.

The native database defaults to state/local.db. Set the DEMANDOS_STATE environment variable in the shell before starting to use a location outside synchronized directories. The container uses /data in a named volume. Stop the server before copying the database for a backup, protect it with device encryption and retain the matching code version. Restore into an empty state directory with the same version, then verify readiness, import counts and the browser workspace. A backup alone cannot restore a lost browser cookie. For rollback, stop the upgraded process and restore the matching code and backup together. Never restore data after withdrawal of permission.

Settings deletes the requesting private workspace and queued jobs. A worker cannot publish a deleted job. Records expire individually 90 days after creation with startup and hourly sweeps. A recent derived record may outlive an older snapshot. There is no individual dataset purge in this edition. Delete the entire workspace for immediate withdrawal and delete any external exports or backups separately. A downloaded file cannot be recalled. Native and container stores are independent.

## Before any hosted deployment

Provision managed authentication, user roles, database-enforced isolation, TLS, encrypted storage and backups, request and worker quotas, revocation and retention across all derivative records, production migrations, fault recovery and an independent security assessment. Re-evaluate data rights, time handling, real sales performance, intervention costs and usability. No production deployment is part of this handoff.
