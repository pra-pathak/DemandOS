# Data register and import rules

## Sources

The built-in Market Street workspace uses generator seed 42 and eight fictional products at two locations. The offline grocery report uses 80 products at two locations from January 2025 through June 2026 with staggered launches. The example import uses two fictional stationery products at the same two locations. These are internally generated fixtures for analysis, training, display and draft export. There is no real merchant, campus partner, competitive dataset, personally identifiable transaction, external AI provider or licensed third-party dataset in these results.

The generator draws weekly, promotional, event and trend variations, intermittent demand, closures, randomized delays, stock constraints and missing logs. It sells at most available stock. Hidden requested units stay outside training, scoring and operational replay. The report records a separate latent checksum. Anomalous and conflicting records are tested separately. Reports contain counts, cutoffs, methods, seeds and SHA-256 of the input file map. The small demo and full benchmark have different hashes and forecasts.

## Contract

Use comma-delimited UTF-8 files with a header. See [templates with sample rows](../examples). Select files together. Standard filenames are required. An optional JSON object in Imports maps original headers to template headers per filename stem. Extra, missing or duplicate columns fail validation. Keep optional columns and leave optional cells blank. The limit is 25 MB per JSON request including encoding overhead, 150,000 rows per file, 250 product-location pairs and ten years of dates. Validation stops at the first error. No row is committed on failure. A changed file or permission reference requires another preview. Repeating the same confirmed snapshot returns the existing identifier.

| File | Contract |
|---|---|
| catalog | One row per sku_id and location_id. No slash in either code. Keep one base unit per product. Specify one supplier, positive integer case size, minimum, active date and, for planning, unit cost and storage volume. Leave shelf life blank for nonperishables. |
| sales_daily | Unique product, location and date. Nonnegative integer units. Record returns separately. Dates use YYYY-MM-DD. recorded_at must carry a UTC offset. A zero is observed only when a row exists. |
| availability_daily | Optional, one row per series and date. Use true/false and a fraction from 0 to 1. Missing flags are unverified. Incomplete coverage is excluded. A closure differs from an in-stock zero. Flags are assumed known with the corresponding sale because this contract lacks a separate availability timestamp. |
| inventory_snapshot | Physical stock includes damage and reservations. Supply a verified opening snapshot on the local day immediately following the forecast cutoff. Damage and commitments are removed once. |
| supplier_constraints | One row per series. Pack and minimum must match catalog. Use Mon through Sun joined with a vertical bar. Capacity in units is shared across the supplier and must agree on all rows. Terms must be known at count time. |
| purchase_orders | Unique PO, SKU and location. Supply open, partial, received or cancelled state consistent with quantities. Only remaining open units count. Due or overdue items require reconciliation in the opening count. The absence of this file declares no open orders. |

The first two files support sales forecasting alone. Missing stock, terms, volume or cost blocks purchases. Use the same local timezone for a snapshot and all successors. API money uses integer minor units, with 100 per displayed currency unit. Volume uses thousandths. Use currencies with two decimal places. Volume limits refer to a new order’s intake, with existing stock and receipts already accounted for by the operator.

For a correction upload a complete replacement snapshot. Prior versions and outputs stay frozen. Monitoring assumes stable product codes, units, definitions and source across versions. It scores only dates present by the later file’s cutoff. Exclude customer identifiers, free-text transaction details and payment data. The permission checkbox attests local use only. No CSV payload is stored as an upload file.
