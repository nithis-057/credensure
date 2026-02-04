# test_system.py (in parent directory, not inside ml_model/)
from ml_model import train_business_intent_model, predict_single_user
from ml_model.utils import generate_mock_user_data
import json

# Generate mock data with false-positive patterns
print("Generating mock data...")
train_data = generate_mock_user_data(n_samples=1000)

# Train model
print("\nTraining model...")
model, features = train_business_intent_model(train_data)

# Test on new users
print("\nTesting on new users...")
test_data = generate_mock_user_data(n_samples=5, seed=999)

for i in range(len(test_data)):
    user = test_data.iloc[[i]]
    result = predict_single_user(model, features, user)
    
    print(f"\n{'='*60}")
    print(f"USER {i+1}")
    print(json.dumps(result, indent=2))