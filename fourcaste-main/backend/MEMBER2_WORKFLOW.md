# 📋 Member 2 Workflow: Behavioural Intelligence Layer

**Goal**: Transform raw transactional data (Member 1 Output) into a rich Behavioural Feature Vector and assigned User Persona (Cluster ID).

## 🏗️ Project Structure
We will create a new isolated directory for this module to maintain clean separation of concerns.

```text
backend/
├── member1-aa-generator/   # Existing (Source Data)
└── member2-features/       # NEW (Behavioural Layer)
    ├── data/               # Local data storage
    ├── venv/               # Virtual Environment
    ├── features.py         # Feature Engineering Engine
    ├── clustering.py       # K-Means Clustering Engine
    ├── pipeline.py         # Main execution script
    └── requirements.txt    # Dependencies (pandas, scikit-learn, numpy)
```

---

## 🔄 Step-by-Step Workflow

### Phase 1: Environment Setup
1.  **Create Directory**: Initialize `backend/member2-features`.
2.  **Environment**: Create a dedicated `venv` for Member 2.
3.  **Dependencies**: Install specific scientific computing libraries:
    *   `pandas` (Data manipulation)
    *   `scikit-learn` (Clustering & Preprocessing)
    *   `numpy` (Math operations)

### Phase 2: Data Ingestion
1.  **Locate Source**: Identify the latest `aa_data_YYYYMMDD_HHMMSS.json` from `member1-aa-generator/backend/data/raw/`.
2.  **Load**: Read the JSON data into a Pandas DataFrame.
3.  **Pre-process**:
    *   Ensure `timestamp` is converted to datetime objects.
    *   Sort by `internal_user_id` and `timestamp`.

### Phase 3: Feature Engineering (`features.py`)
This is the core computational layer. We will aggregate the **Transaction Level** data into **User Level** vectors.

**Input**: Transaction DataFrame (25,000 rows)
**Output**: Feature DataFrame (100 rows, one per user)

**The Locked Feature Set Implementation Strategy:**
For each `internal_user_id`, we will verify and compute:

1.  **`avg_unique_payers`**:
    *   *Logic*: Filter for `direction == 'credit'` -> Count distinct `counterparty_id` -> Average per month/period.
    *   *Insight*: Distinguishes businesses (many payers) from individuals (salary/few payers).
2.  **`payer_entropy`**:
    *   *Logic*: Calculate the Shannon Entropy of the distribution of incoming money from different counterparties.
    *   *Insight*: High entropy = Money from everywhere (Merchant). Low entropy = Money from one source (Salaried).
3.  **`credit_frequency`**:
    *   *Logic*: Count of `credit` transactions / Total days in dataset.
4.  **`weekday_activity_ratio`**:
    *   *Logic*: (Mon-Fri transaction count) / Total transaction count.
5.  **`weekend_activity_ratio`**:
    *   *Logic*: (Sat-Sun transaction count) / Total transaction count.
    *   *Insight*: High weekend activity often signals retail/lifestyle spending patterns.
6.  **`time_of_day_variance`**:
    *   *Logic*: Calculate the variance of the *hour* (0-23) of transactions.
    *   *Insight*: Businesses operate 9-5 (low variance). Gig workers/Students might operation 24/7 (high variance).
7.  **`median_retention_time`**:
    *   *Logic*: Time difference between a `credit` (inflow) and the next major `debit` (outflow).
8.  **`inflow_outflow_ratio`**:
    *   *Logic*: `Sum(Credits) / Sum(Debits)`.
9.  **`merchant_txn_ratio`**:
    *   *Logic*: Count of `is_merchant=True` transactions / Total transactions.
10. **`income_cv`**:
    *   *Logic*: Coefficient of Variation for credits. `StdDev(Credit Amounts) / Mean(Credit Amounts)`.
    *   *Insight*: Stable salary = Low CV. Freelancer/Business = High CV.

### Phase 4: Clustering (`clustering.py`)
Once we have the Feature Vector (100 users x 10 features):

1.  **Sanity Check**: Handle any `NaN` or `Infinity` values (e.g., division by zero protection).
2.  **Standardization (Crucial)**:
    *   Apply `StandardScaler` (Z-score normalization).
    *   *Why?* `avg_unique_payers` might be 50, but `income_cv` might be 0.5. K-Means needs them on the same scale.
3.  **K-Means Execution**:
    *   Run K-Means algorithm.
    *   **K=3** (Broad buckets).
    *   **K=4** (Detailed buckets, likely better for our specific profiles).
    *   *Random State*: Fixed for reproducibility.
4.  **Assignment**: Append a new column `cluster_id` to the User Feature DataFrame.

### Phase 5: Pipeline Integration & Handoff
1.  **Execution**: `pipeline.py` runs Feature Engineering -> Scaling -> Clustering.
2.  **Output**: Save the final result as `user_behaviour_profiles.json` in `member2-features/data/processed/`
    *   *Structure*: `{ user_id: "U001", cluster_id: 2, ...features... }`
3.  **Sanity Report**: Print a summary showing how many users fell into each cluster (e.g., "Cluster 0: 20 users, Cluster 1: 50 users...").

---

## ✅ Success Criteria
*   [ ] Directory `member2-features` created.
*   [ ] `features.py` computes all 10 features accurately without errors.
*   [ ] `clustering.py` successfully groups the 100 users into coherent clusters.
*   [ ] Final output maps U001-U100 to specific clusters matching their generated personas (e.g., all "Salaried" users should ideally land in the same cluster).
