import duckdb
import pytest

@pytest.fixture(scope="module")
def con():
    conn = duckdb.connect("data/claims_warehouse.duckdb", read_only=True)
    yield conn
    conn.close()

def test_row_count_reconciliation(con):
    raw_cnt = con.execute("SELECT COUNT(*) FROM bronze_claims").fetchone()[0]
    gold_cnt = con.execute("SELECT COUNT(*) FROM gold_fact_claims").fetchone()[0]
    rej_cnt = con.execute("SELECT COUNT(*) FROM silver_claims_rejected").fetchone()[0]
    assert raw_cnt == gold_cnt + rej_cnt

def test_dollar_amount_reconciliation(con):
    raw_sum = con.execute("SELECT ROUND(SUM(CAST(claim_amount AS DECIMAL(12, 2))), 2) FROM bronze_claims").fetchone()[0]
    gold_sum = con.execute("SELECT ROUND(SUM(claim_amount), 2) FROM gold_fact_claims").fetchone()[0]
    rej_sum = con.execute("SELECT ROUND(SUM(claim_amount), 2) FROM silver_claims_rejected").fetchone()[0]
    assert raw_sum == gold_sum + rej_sum

def test_no_null_keys_in_gold(con):
    nulls = con.execute("""
        SELECT COUNT(*) FROM gold_fact_claims
        WHERE claim_id IS NULL OR member_id IS NULL OR provider_id IS NULL
    """).fetchone()[0]
    assert nulls == 0

def test_no_duplicate_claim_ids_in_gold(con):
    dups = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT claim_id FROM gold_fact_claims GROUP BY claim_id HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    assert dups == 0
