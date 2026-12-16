import duckdb

def run():
    con = duckdb.connect("data/claims_warehouse.duckdb")
    for path in ["sql/01_bronze_silver_gold.sql", "sql/02_risk_analytics.sql"]:
        with open(path, "r") as f:
            con.execute(f.read())

    flagged = con.execute("""
        SELECT provider_id, specialty, claim_count, avg_claim_amount, specialty_avg, z_score, risk_tier
        FROM gold_provider_risk_summary
        WHERE risk_tier = 'HIGH_RISK'
        ORDER BY z_score DESC
    """).fetchdf()

    velocity_cnt = con.execute("SELECT COUNT(*) FROM gold_member_velocity_alerts").fetchone()[0]

    print("\n--- High-Risk Providers (Z-Score >= 2.0) ---")
    print(flagged.to_string(index=False))
    print(f"\nMember repeat-visit alerts (<= 2 days): {velocity_cnt:,}")
    con.close()

if __name__ == "__main__":
    run()
