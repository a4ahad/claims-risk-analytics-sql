-- 1. BRONZE: Load raw CSVs as-is
CREATE OR REPLACE TABLE bronze_providers AS
SELECT * FROM read_csv_auto('data/raw/providers.csv');

CREATE OR REPLACE TABLE bronze_members AS
SELECT * FROM read_csv_auto('data/raw/members.csv');

CREATE OR REPLACE TABLE bronze_claims AS
SELECT * FROM read_csv_auto('data/raw/claims.csv');

-- 2. SILVER: Deduplicate & audit data quality using CTE + Window Function
CREATE OR REPLACE TABLE silver_claims_staged AS
WITH ranked AS (
    SELECT
        claim_id,
        member_id,
        provider_id,
        CAST(service_date AS DATE) AS service_date,
        CAST(claim_amount AS DECIMAL(12, 2)) AS claim_amount,
        status,
        ROW_NUMBER() OVER (
            PARTITION BY member_id, provider_id, service_date, claim_amount
            ORDER BY claim_id
        ) AS rn
    FROM bronze_claims
)
SELECT
    claim_id,
    member_id,
    provider_id,
    service_date,
    claim_amount,
    status,
    CASE
        WHEN provider_id IS NULL THEN 'MISSING_PROVIDER_ID'
        WHEN claim_amount <= 0 THEN 'NON_POSITIVE_AMOUNT'
        WHEN rn > 1 THEN 'DUPLICATE_CLAIM'
        ELSE 'VALID'
    END AS record_status
FROM ranked;

CREATE OR REPLACE TABLE silver_claims AS
SELECT
    claim_id,
    member_id,
    provider_id,
    service_date,
    claim_amount,
    status
FROM silver_claims_staged
WHERE record_status = 'VALID';

CREATE OR REPLACE TABLE silver_claims_rejected AS
SELECT *
FROM silver_claims_staged
WHERE record_status <> 'VALID';

-- 3. GOLD: Star Schema (Dimensions + Fact)
CREATE OR REPLACE TABLE gold_dim_provider AS
SELECT provider_id, specialty, province
FROM bronze_providers;

CREATE OR REPLACE TABLE gold_dim_member AS
SELECT member_id, plan_tier, age_band
FROM bronze_members;

CREATE OR REPLACE TABLE gold_fact_claims AS
SELECT
    c.claim_id,
    c.member_id,
    c.provider_id,
    p.specialty,
    p.province,
    m.plan_tier,
    c.service_date,
    DATE_TRUNC('month', c.service_date) AS service_month,
    c.claim_amount,
    c.status
FROM silver_claims c
LEFT JOIN gold_dim_provider p ON c.provider_id = p.provider_id
LEFT JOIN gold_dim_member m   ON c.member_id = m.member_id;
