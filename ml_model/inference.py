# ml_model/inference.py
"""
Inference script - CLI entry point for predictions
"""

import argparse
import pandas as pd
import pickle
import json
from pathlib import Path

from .pipeline import predict_single_user, predict_batch_users


def main():
    """Run inference on user data."""
    parser = argparse.ArgumentParser(
        description='Generate underwriting intelligence predictions'
    )
    parser.add_argument(
        '--model',
        type=str,
        required=True,
        help='Path to trained model pickle file'
    )
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Path to input CSV file with user features'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='predictions.json',
        help='Path to save predictions JSON (default: predictions.json)'
    )
    parser.add_argument(
        '--single',
        action='store_true',
        help='Process only first user (single prediction mode)'
    )
    
    args = parser.parse_args()
    
    # Load model
    print(f"Loading model from {args.model}...")
    with open(args.model, 'rb') as f:
        model_data = pickle.load(f)
        model = model_data['model']
        features = model_data['features']
    
    # Load user data
    print(f"Loading user data from {args.input}...")
    users_df = pd.read_csv(args.input)
    print(f"Loaded {len(users_df)} users")
    
    # Run inference
    if args.single:
        print("\nRunning inference for first user...")
        result = predict_single_user(model, features, users_df.iloc[[0]])
        results = result  # Single dict
    else:
        print(f"\nRunning inference for {len(users_df)} users...")
        results = predict_batch_users(model, features, users_df)
    
    # Save results
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n✓ Predictions saved to {output_path}")
    
    # Display first result
    if args.single:
        print("\n" + "="*60)
        print("PREDICTION OUTPUT")
        print("="*60)
        print(json.dumps(results, indent=2))
        print("="*60)
    else:
        print("\nFirst user prediction:")
        print(json.dumps(results[0], indent=2))


if __name__ == '__main__':
    main()