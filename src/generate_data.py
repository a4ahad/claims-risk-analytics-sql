import os
import numpy as np
import pandas as pd

np.random.seed(42)
os.makedirs("data/raw", exist_ok=True)

# 1. Providers (120 providers)
n_providers = 120
provider_ids = [f"PRV_{i:04d}" for i in range(1, n_providers + 1)]
outlier_providers = set(provider_ids[:6])  # 6 providers with abnormal billing

providers = pd.DataFrame({
    "provider_id": provider_ids,
    "specialty": np.random.choice(["Dental", "Physiotherapy", "Pharmacy", "Vision"], size=n_providers),
    "province": np.random.choice(["ON", "ON", "ON", "AB", "BC"], size=n_providers),
})

# 2. Members (1,500 members)
n_members = 1500
members = pd.DataFrame({
    "member_id": [f"MEM_{i:04d}" for i in range(1, n_members + 1)],
    "plan_tier": np.random.choice(["Basic", "Standard", "Premium"], size=n_members, p=[0.3, 0.5, 0.2]),
    "age_band": np.random.choice(["18-29", "30-44", "45-59", "60+"], size=n_members),
})

# 3. Base Claims (25,000 claims)
n_claims = 25000
claim_providers = np.random.choice(provider_ids, size=n_claims)
is_outlier = np.isin(claim_providers, list(outlier_providers))

amounts = np.where(
    is_outlier,
    np.round(np.random.uniform(350, 1400, size=n_claims), 2),
    np.round(np.random.uniform(45, 380, size=n_claims), 2),
)

claims = pd.DataFrame({
    "claim_id": [f"CLM_{i:06d}" for i in range(1, n_claims + 1)],
    "member_id": np.random.choice(members["member_id"], size=n_claims),
    "provider_id": claim_providers,
    "service_date": (pd.Timestamp("2026-01-01") + pd.to_timedelta(np.random.randint(0, 349, size=n_claims), unit="D")).strftime("%Y-%m-%d"),
    "claim_amount": amounts,
    "status": np.random.choice(["Approved", "Pending", "Denied"], size=n_claims, p=[0.82, 0.10, 0.08]),
})

# 4. Inject realistic data quality issues for Step 2 & 3
# 4a. 200 duplicate claims (same member, provider, date, amount, new claim_id)
dups = claims.sample(200, random_state=42).copy()
dups["claim_id"] = [f"CLM_{i:06d}" for i in range(n_claims + 1, n_claims + 201)]

# 4b. 50 dirty records (missing provider_id or negative amounts)
dirty = claims.sample(50, random_state=7).copy()
dirty["claim_id"] = [f"CLM_{i:06d}" for i in range(n_claims + 201, n_claims + 251)]
dirty.iloc[:25, dirty.columns.get_loc("provider_id")] = None
dirty.iloc[25:, dirty.columns.get_loc("claim_amount")] = -99.99

claims_raw = pd.concat([claims, dups, dirty], ignore_index=True)

providers.to_csv("data/raw/providers.csv", index=False)
members.to_csv("data/raw/members.csv", index=False)
claims_raw.to_csv("data/raw/claims.csv", index=False)

print(f"Providers: {len(providers):,}")
print(f"Members:   {len(members):,}")
print(f"Claims:    {len(claims_raw):,} | Raw Total: ${claims_raw['claim_amount'].sum():,.2f}")
