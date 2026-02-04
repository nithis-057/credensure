from ml_model import (
    train_business_intent_model,
    predict_single_user
)
from ml_model.utils import generate_mock_user_data
import json


def main():
    """Demonstrate complete training and inference workflow."""
    
    print("="*70)
    print("PRIVACY-FIRST PRE-UNDERWRITING INTELLIGENCE SYSTEM")
    print("ML Model Component Demo")
    print("="*70)
    
    # Step 1: Generate mock data (in production, this comes from Feature Engineering)
    print("\n1. Generating mock user data...")
    train_df = generate_mock_user_data(n_samples=1000)
    print(f"   ✓ Generated {len(train_df)} training samples")
    
    # Step 2: Train model
    print("\n2. Training business-intent model...")
    model, features = train_business_intent_model(train_df, verbose=True)
    
    # Step 3: Create test user
    print("\n3. Creating test user for inference...")
    test_user = generate_mock_user_data(n_samples=1, seed=999)
    print("   Test user features:")
    for col in features:
        print(f"   - {col}: {test_user[col].iloc[0]:.2f}")
    
    # Step 4: Run inference
    print("\n4. Running inference pipeline...")
    result = predict_single_user(model, features, test_user)
    
    # Step 5: Display results
    print("\n" + "="*70)
    print("UNDERWRITING INTELLIGENCE OUTPUT")
    print("="*70)
    print(json.dumps(result, indent=2))
    print("="*70)
    
    print("\n✓ Demo completed successfully!")
    print("\nNOTE: This system does NOT approve/reject loans.")
    print("Final lending decisions remain with the bank/NBFC.")


if __name__ == "__main__":
    main()