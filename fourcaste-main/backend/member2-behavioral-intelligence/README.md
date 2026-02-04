# Member 2: Behavioral Intelligence Layer

**Developer**: Shyaam Karodiya  
**Role**: Financial Data Scientist  
**Project**: LOKI - Business Intent Detection

---

## 🎯 Overview

This module transforms raw UPI transaction logs into high-dimensional behavioral features and assigns cluster personas to estimate "Business Intent."

**Input**: 6-month transaction history (100 users) from Member 1  
**Output**: User behavior profiles with 10 features + cluster assignments for Member 3

---

## 📊 What This Does

### Step 1: Feature Engineering (10 Behavioral Clues)
1. **avg_unique_payers**: How many different people pay them?
2. **payer_entropy**: How diverse are their income sources?
3. **credit_frequency**: How often do they receive money?
4. **weekday_activity_ratio**: Do they work weekdays?
5. **weekend_activity_ratio**: Do they work weekends?
6. **time_of_day_variance**: Consistent timing or random?
7. **median_retention_time**: How fast do they spend money?
8. **inflow_outflow_ratio**: Earn more than spend?
9. **merchant_txn_ratio**: Receive from businesses?
10. **income_cv**: Stable or variable income?

### Step 2: Clustering
- Groups users into 4 behavioral personas using K-Means
- Automatically finds patterns in the 10 features

### Step 3: Output for Member 3
- JSON file with all features + cluster labels
- Ready for ML model training

---

## 🚀 Quick Start

### Installation
```bash
pip install -r requirements.txt
```

### Run Pipeline
```bash
python run_pipeline.py
```

### Expected Output
```
data/output/
├── user_behaviour_profiles.json  # Main output for Member 3
├── features.csv                  # Raw features
├── clustered_features.csv        # Features + clusters
└── cluster_profile.csv           # Cluster statistics
```

---

## 📁 File Structure
```
member2-behavioral-intelligence/
├── src/
│   ├── features.py          # Feature engineering
│   ├── clustering.py        # K-Means clustering
│   ├── pipeline.py          # End-to-end pipeline
│   └── utils.py             # Helper functions
├── data/
│   ├── input/
│   │   └── transactions.json    # From Member 1
│   └── output/
│       └── user_behaviour_profiles.json  # For Member 3
├── tests/
│   └── test_features.py     # Unit tests
├── run_pipeline.py          # Main entry point
├── requirements.txt         # Dependencies
└── README.md                # This file
```

---

## 🧪 Testing
```bash
cd tests
pytest test_features.py -v
```

---

## 📦 Output Format (for Member 3)
```json
{
  "U001": {
    "features": {
      "avg_unique_payers": 2.5,
      "payer_entropy": 1.8,
      "credit_frequency": 0.85,
      ...
    },
    "cluster_id": 0,
    "cluster_profile": {
      "avg_unique_payers": 2.1,
      "payer_entropy": 1.5,
      ...
    }
  },
  ...
}
```

---

## 🎭 Example Cluster Interpretations

**Cluster 0**: Salaried employees (stable income, weekday activity)  
**Cluster 1**: Gig workers (variable income, diverse payers)  
**Cluster 2**: Businesses (high merchant ratio, weekend activity)  
**Cluster 3**: False positives (trap profiles from Member 1)

---

## 🔧 Technologies Used

- **pandas**: Data manipulation
- **numpy**: Numerical operations
- **scikit-learn**: K-Means clustering
- **scipy**: Entropy calculation
- **pytest**: Testing

---

## 📞 Handoff to Member 3

**Input Required**: `data/input/transactions.json` from Member 1

**Output Delivered**: `data/output/user_behaviour_profiles.json`

**What Member 3 Should Do**:
1. Load `user_behaviour_profiles.json`
2. Use `features` as training data
3. Use `cluster_id` as additional feature or for analysis
4. Build ML model to predict business intent

---

## ✅ Checklist

- [x] Feature engineering (10 features)
- [x] Clustering (K-Means with K=4)
- [x] Pipeline automation
- [x] Output JSON for Member 3
- [x] Unit tests
- [x] Documentation

---

**Status**: ✅ Ready for handoff to Member 3