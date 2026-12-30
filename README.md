# Out of the Highway

[![CI](https://github.com/Marianofb/out-of-the-highway/actions/workflows/ci.yaml/badge.svg)](https://github.com/Marianofb/out-of-the-highway/actions/workflows/ci.yaml)

## Context

_Out of the Highway_ is a fictional last-mile logistics coordinator. It owns no trucks and employs no drivers: it sells delivery service to its clients (e-commerce, pharma, retail) and subcontracts the carriers that move the packages. Its margin is the gap between the two.

It doesn't see the operation directly, only the data the carriers' system emits, and that data decides whether it meets its service levels, which carriers it keeps and what each delivery really costs. The data has three problems:

- **Wrong shape.** One row per delivery, with the trip data (driver, vehicle, km, fuel, cost) repeated on each one. Summing trip cost directly counts it once per delivery.
- **Third-party quality.** Unknown IDs, impossible values and package counts that don't add up can't be prevented at the source.
- **It keeps changing.** New deliveries arrive and existing ones are updated.

This project is the pipeline that turns it into reliable daily numbers: cost per km, on-time and first-attempt rates, returns and damaged packages.

## What it does

Incremental batch pipeline: it extracts new and updated deliveries from the operational database, validates them, splits them into trip and delivery facts, and publishes daily KPIs. Orchestrated with Airflow, fully containerized, and covered by unit and integration tests that run on every push.

**Stack:** Python · Polars · PostgreSQL · Pandera · Airflow · Docker Compose · pytest · GitHub Actions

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
- **Dimensional model without dimension tables.** Two facts at different grains, linked by a surrogate key, each with its measures and business keys. It isn't a star schema on purpose: the source only sends IDs (driver, depot, zone, client) with no attributes behind them, so a `dim_driver` would be a table with a single useful column. The IDs stay in the facts as degenerate dimensions, and become real dimensions when there is something to describe.
- **Quarantine instead of failing.** Rows that break the data contract (types, ranges, allowed values, cross-field rules such as delivered + returned + damaged = assigned) are stored apart for inspection. One bad row doesn't stop the pipeline.
- **Reconciliation check.** Before writing, the pipeline asserts that extracted = valid + quarantined row counts. A mismatch raises, nothing is written and the watermark doesn't move.
- **Additive marts, ratios on top.** The materialized views store only sums and counts; KPI views divide them (`NULLIF` guards division by zero). Totals can be re-aggregated to any date range (`SUM(a) / SUM(b)`); stored ratios can't.
- **Transformation separated from loading.** `build_*` functions transform DataFrames; `update_*` functions load the results into the warehouse. Both are tested: transformations with unit tests, loads with integration tests against a real Postgres.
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
  - same input twice (idempotency)
- The integration fixtures redirect the connection env vars with `monkeypatch`, abort if a URL doesn't point to a `test_` database, and reset every table and the watermark before each test.
- **CI:** GitHub Actions runs the full suite on every push and pull request, against the same two test databases started from the Compose file.

---

## Running it

**Requirements:** Docker with Docker Compose, Python 3.13 for the tests.

```bash
git clone https://github.com/Marianofb/out-of-the-highway.git
cd out-of-the-highway

cp .env.example .env
cp airflow/.env.example airflow/.env

docker compose up -d --build
```

- Airflow UI: http://localhost:8080 (user `airflow`, password `airflow`)
- Enable and trigger `ooth_dag`.
- To run the pipeline once without Airflow: `docker compose run --rm app`.
- Databases from the host: `client_db` on `localhost:5434`, `warehouse_db` on `localhost:5433`.

### Tests

```bash
docker compose --profile test up -d --wait test_client test_warehouse
pip install -r requirements.txt
pytest
```

---

## Project structure

```
.
├── .github/workflows/ci.yaml  # tests on every push
├── airflow/
│   ├── dags/ooth_dag.py       # DAG: seed → update → etl
│   ├── docker-compose.yaml    # Airflow services (included from the root compose)
│   ├── dockerfile             # Airflow image + project dependencies
│   └── .env.example
├── src/
│   ├── pipeline.py            # extract → validate → load → refresh
│   ├── validation.py          # Pandera schema (data contract)
│   ├── queries.py             # SQL builders
│   ├── database.py            # connection helpers
│   ├── seed_deliveries.py     # synthetic source data
│   └── config.py
├── tests/
│   ├── conftest.py
│   ├── test_unit.py
│   └── test_integration.py
├── init-client-db/init.sql     # source DDL
├── init-warehouse-db/init.sql  # facts, quarantine, control table, marts, KPI views
├── docker-compose.yaml
├── dockerfile
├── requirements.txt
├── pyproject.toml              # pytest config
└── .env.example
```

---

## Known limitations

- A quarantined row that later arrives corrected lands in the facts but stays in quarantine.

## Roadmap

- [x] Automated tests on every push (CI)
- [ ] Daily report with KPIs and pipeline health metrics
- [ ] Raw data history in Parquet and lower memory use on large loads
- [ ] Cloud deployment on AWS
