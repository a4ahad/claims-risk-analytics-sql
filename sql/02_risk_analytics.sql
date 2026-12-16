-- Provider peer-benchmarking & outlier detection
CREATE OR REPLACE TABLE gold_provider_risk_summary AS
WITH provider_stats AS (
    SELECT
        provider_id,
        specialty,
        province,
        COUNT(*) AS claim_count,
        ROUND(SUM(claim_amount), 2) AS total_billed,
        ROUND(AVG(claim_amount), 2) AS avg_claim_amount,
        ROUND(SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS denial_rate_pct
    FROM gold_fact_claims
    GROUP BY provider_id, specialty, province
),
peer_benchmarks AS (
    SELECT
        *,
        ROUND(AVG(avg_claim_amount) OVER (PARTITION BY specialty), 2) AS specialty_avg,
        ROUND(STDDEV_POP(avg_claim_amount) OVER (PARTITION BY specialty), 2) AS specialty_stddev
    FROM provider_stats
)
SELECT
    provider_id,
    specialty,
    province,
    claim_count,
    total_billed,
    avg_claim_amount,
    specialty_avg,
    denial_rate_pct,
    ROUND((avg_claim_amount - specialty_avg) / NULLIF(specialty_stddev, 0), 2) AS z_score,
    CASE
        WHEN (avg_claim_amount - specialty_avg) / NULLIF(specialty_stddev, 0) >= 2.0 THEN 'HIGH_RISK'
        WHEN (avg_claim_amount - specialty_avg) / NULLIF(specialty_stddev, 0) >= 1.0 THEN 'MEDIUM_RISK'
        ELSE 'NORMAL'
    END AS risk_tier,
    DENSE_RANK() OVER (ORDER BY avg_claim_amount DESC) AS overall_avg_rank
FROM peer_benchmarks;

-- Member repeat-visit check using LAG()
CREATE OR REPLACE TABLE gold_member_velocity_alerts AS
WITH member_timeline AS (
    SELECT
        claim_id,
        member_id,
        provider_id,
        service_date,
        claim_amount,
        LAG(service_date) OVER (PARTITION BY member_id, provider_id ORDER BY service_date, claim_id) AS prev_service_date
    FROM gold_fact_claims
)
SELECT
    claim_id,
    member_id,
    provider_id,
    service_date,
    prev_service_date,
    DATEDIFF('day', prev_service_date, service_date) AS days_since_last_claim,
    claim_amount
FROM member_timeline
WHERE prev_service_date IS NOT NULL
  AND DATEDIFF('day', prev_service_date, service_date) <= 2;
