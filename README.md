# Out of the Highway

## Context

_Out of the Highway_ is a fictional last-mile delivery company. Every day its drivers leave the depots, run their routes and deliver packages to client companies across several zones and regions. <!-- TODO: one line on why the name -->

Its operational system records one row per delivery, and the trip data (driver, vehicle, km, fuel, cost) is repeated on every delivery of the same trip. The data arrives with errors: impossible values, unknown vehicle types, package counts that don't add up. Operations needs reliable daily numbers: cost per km, fuel use, on-time and first-attempt delivery rates, returns and damaged packages.

This project is the data pipeline that turns that raw operational data into those numbers.

## What it does

Incremental batch pipeline: it extracts new and updated deliveries from the operational database, validates them, splits them into trip and delivery facts, and publishes daily KPIs. Orchestrated with Airflow, fully containerized, and covered by unit and integration tests.

**Stack:** Python · Polars · PostgreSQL · Pandera · Airflow · Docker Compose · pytest

---

## Architecture

```mermaid
flowchart LR
    subgraph client_db["client_db (source)"]
        D[deliveries]
    end

    subgraph warehouse_db["warehouse_db"]
        Q[quarantine_deliveries]
        FT[fact_trips]
        FD[fact_deliveries]
        C[control_table]
        TD[trips_day]
        DD[deliveries_day]
        TK[trips_kpis]
        DK[deliveries_kpis]
    end

    D -- "extract: updated_at >= watermark" --> V{Pandera validation}
    V -- invalid --> Q
    V -- valid --> S[split by grain]
    S --> FT
    S --> FD
    FD -- trip_key --> FT
    FT --> TD --> TK
    FD --> DD --> DK
    FT --> DD
    S -. "advance watermark last" .-> C
```

| Layer      | Objects                                            | Grain                                        |
| ---------- | -------------------------------------------------- | -------------------------------------------- |
| Source     | `deliveries`                                       | 1 row per delivery, trip attributes repeated |
| Core       | `fact_trips`, `fact_deliveries`                    | 1 row per trip / per delivery                |
| Quarantine | `quarantine_deliveries`                            | source rows that failed validation           |
| Mart       | `trips_day`, `deliveries_day` (materialized views) | day × dimensions, additive totals only       |
| KPIs       | `trips_kpis`, `deliveries_kpis` (views)            | ratios computed on top of the marts          |

### Airflow DAG

`ooth_dag` — daily at 08:00 (Buenos Aires), `catchup=False`, `max_active_runs=1`, retries enabled.

```
seed → update → etl
```

`seed` and `update` simulate source activity (new and updated deliveries, including deliberately broken rows). `etl` runs the pipeline:

1. Read the watermark from `control_table`.
2. Extract rows with `updated_at >= watermark`.
3. Validate with Pandera; invalid rows are set apart for quarantine.
4. **Reconcile:** extracted = valid + quarantined, checked _before_ any write.
5. In one transaction: upsert `fact_trips`, then `fact_deliveries` (linked by surrogate key `trip_key`), write quarantine and advance the watermark.
6. Refresh the materialized views.

---

## Design decisions

- **Recovery by design.** The watermark advances only after every write succeeded, and all writes are idempotent upserts (`ON CONFLICT DO UPDATE`). An interrupted run is safely redone by the next one: no duplicates, no lost rows.
- **Historical backfill.** The watermark starts at `1900-01-01`, so the first run loads the full history and later runs are incremental. `>=` instead of `>` so rows sharing the boundary timestamp aren't skipped; the upsert absorbs the overlap.
- **Split by grain.** The source repeats trip attributes on every delivery. Storing trips once avoids the fan-out that would multiply trip costs when aggregating deliveries.
- **Quarantine instead of failing.** Rows that break the data contract (types, ranges, allowed values, cross-field rules such as delivered + returned + damaged ≤ assigned) are stored apart for inspection. One bad row doesn't stop the pipeline.
- **Reconciliation check.** Before writing, the pipeline asserts that extracted = valid + quarantined row counts. A mismatch raises, nothing is written and the watermark doesn't move.
- **Additive marts, ratios on top.** The materialized views store only sums and counts; KPI views divide them (`NULLIF` guards division by zero). Totals can be re-aggregated to any date range (`SUM(a) / SUM(b)`); stored ratios can't.
- **Transformation separated from loading.** `build_*` functions transform DataFrames with no database access; `update_*` functions load the results into the warehouse. Both are tested: transformations with unit tests, loads with integration tests against a real Postgres.
- **All-or-nothing loads.** Facts, quarantine and watermark are written in a single transaction. If any step fails, nothing is committed and the next run starts from the same point.
- **Polars over Spark.** The data volume fits in one machine; a distributed engine would add cost and complexity without benefit.

---

## Tests

```
tests/
├── conftest.py          # shared fixtures (valid and invalid deliveries)
├── test_unit.py         # validation, quarantine, split, reconciliation
└── test_integration.py  # full pipeline against disposable Postgres
```

- **Unit (7):** valid row passes, invalid rows are caught, quarantine count, split deduplication, reconciliation pass and raise (including interleaved invalid rows).
- **Integration (5):** the real pipeline function runs against two disposable Postgres containers (`test_client`, `test_warehouse`), with expected row counts asserted:
  - mixed batch (valid + invalid)
  - empty source (nothing written, watermark unchanged)
  - all rows invalid (only quarantine)
  - all rows valid
  - same input three times (idempotency)
- The integration fixtures redirect the connection env vars with `monkeypatch`, abort if a URL doesn't point to a `test_` database, and reset every table and the watermark before each test.

---

## Running it

**Requirements:** Docker with Docker Compose, Python 3.x <!-- TODO: exact version --> for the tests.

```bash
git clone https://github.com/Marianofb/out-of-the-highway.git
cd out-of-the-highway

cp .env.example .env
cp airflow/.env.example airflow/.env

docker compose up -d --build
```

- Airflow UI: http://localhost:8080 <!-- TODO: confirm user/password (official compose default: airflow / airflow) -->
- Enable and trigger `ooth_dag`.
- Databases from the host: `client_db` on `localhost:5434`, `warehouse_db` on `localhost:5433` <!-- TODO: confirm which port is which -->.

### Tests

```bash
docker compose --profile test up -d
pip install -r requirements.txt
pytest
```

---

## Project structure

<!-- TODO: replace with the real tree (`tree -L 2 -I ".venv|__pycache__|logs"`) -->

```
.
├── airflow/                 # Airflow compose, image and DAG
├── src/                     # pipeline, database access, queries, schema, seeder
├── tests/
├── init-client-db/          # source DDL
├── init-warehouse-db/       # warehouse DDL (facts, quarantine, control, marts, KPI views)
├── docker-compose.yaml
└── .env.example
```

---

## Known limitations

- A quarantined row that later arrives corrected lands in the facts but stays in quarantine.
- Ratios over nullable columns (`km_planned`, `fuel_liters`, `weight_kg`) sum the numerator and the denominator over different trips.

## Roadmap

- [ ] Daily report with KPIs and pipeline health metrics
- [ ] Automated tests on every push (CI)
- [ ] Raw data history in Parquet and lower memory use on large loads
- [ ] Cloud deployment on AWS
