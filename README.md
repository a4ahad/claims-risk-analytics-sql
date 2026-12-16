<a href="https://github.com/a4ahad/claims-risk-analytics-sql/actions/workflows/ci.yml"><img src="https://github.com/a4ahad/claims-risk-analytics-sql/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>

# Claims Risk & Reconciliation Analytics (DuckDB + SQL)

A local analytics engineering project that simulates 25,250 health and dental insurance claims, runs a Bronze -> Silver -> Gold transformation in DuckDB, quarantines bad/duplicate records so every dollar reconciles back to source, and flags outlier providers and repeat-visit patterns using SQL window functions.

## Why I Built This
In most analytics and BI roles, two things come up repeatedly: proving that dashboard numbers tie back to source systems, and writing clean SQL to spot anomalies without hardcoding rules. This repo puts both into a reproducible local pipeline with automated `pytest` checks.

## Architecture
- **Bronze (`data/raw/*.csv`)**: 25,250 raw claims ($6,152,344.77), 120 providers, 1,500 members. Includes injected duplicates, missing provider IDs, and negative amounts.
- **Silver (`sql/01_bronze_silver_gold.sql`)**: Uses a CTE and `ROW_NUMBER()` window function to route records into `silver_claims` (25,000 valid rows / $6,100,736.77) and `silver_claims_rejected` (200 duplicates, 25 missing provider IDs, 25 negative amounts).
- **Gold (`sql/01_bronze_silver_gold.sql`, `sql/02_risk_analytics.sql`)**:
  - Star schema (`gold_fact_claims`, `gold_dim_provider`, `gold_dim_member`)
  - `gold_provider_risk_summary`: Peer-benchmarks each provider against their specialty average using `AVG() OVER (PARTITION BY specialty)`, `STDDEV_POP()`, and `DENSE_RANK()`, flagging 6 high-risk providers (`z_score >= 2.0`).
  - `gold_member_velocity_alerts`: Uses `LAG()` and `DATEDIFF()` to flag 28 rapid repeat visits (<= 2 days apart at the same provider).
- **Automated Tests (`tests/test_reconciliation.py`)**: 4 `pytest` checks verifying row-count reconciliation, exact `DECIMAL(12, 2)` dollar reconciliation, zero null keys, and zero duplicate `claim_id`s in Gold.

## Run Locally
~~~bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 src/generate_data.py
python3 src/run_pipeline.py
pytest -v
~~~
