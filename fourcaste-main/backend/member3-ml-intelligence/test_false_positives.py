# test_false_positives.py
from ml_model import predict_single_user, train_business_intent_model
from ml_model.utils import generate_mock_user_data
import pandas as pd
import json

# Train model first
train_data = generate_mock_user_data(1000)
model, features = train_business_intent_model(train_data, verbose=False)

# Create Social Butterfly case
social_butterfly = pd.DataFrame([{
    'avg_unique_payers': 12,
    'payer_entropy': 4.2,
    'credit_frequency': 18,
    'weekday_activity_ratio': 0.6,
    'weekend_activity_ratio': 0.4,
    'time_of_day_variance': 3.5,
    'median_retention_time': 8,
    'inflow_outflow_ratio': 1.1,
    'merchant_txn_ratio': 0.1,  # Low!
    'income_cv': 0.4,
    'cluster_id': 2,
    'avg_ticket_size': 250,  # Small amounts!
    'balance_volatility': 0.5
}])

result = predict_single_user(model, features, social_butterfly)
print("SOCIAL BUTTERFLY TEST:")
print(json.dumps(result, indent=2))