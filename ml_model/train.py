# ml_model/train.py
"""
Training script - CLI entry point for model training
"""

import argparse
import pandas as pd
import pickle
from pathlib import Path

from .model import train_business_intent_model
from .utils import generate_mock_user_data


def main():
    """Train the business-intent model and save it."""
    parser = argparse.ArgumentParser(
        description='Train business-intent XGBoost model'
    )
    parser.add_argument(
        '--input',
        type=str,
        help='Path to input CSV file (if not provided, uses mock data)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='model.pkl',
        help='Path to save trained model (default: model.pkl)'
    )
    parser.add_argument(
        '--n-samples',
        type=int,
        default=1000,
        help='Number of mock samples to generate (default: 1000)'
    )
    
    args = parser.parse_args()
    
    # Load or generate data
    if args.input:
        print(f"Loading data from {args.input}...")
        df = pd.read_csv(args.input)
    else:
        print(f"Generating {args.n_samples} mock samples...")
        df = generate_mock_user_data(n_samples=args.n_samples)
    
    print(f"Dataset shape: {df.shape}")
    
    # Train model
    print("\nTraining business-intent model...")
    model, features = train_business_intent_model(df, verbose=True)
    
    # Save model
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'wb') as f:
        pickle.dump({'model': model, 'features': features}, f)
    
    print(f"\n✓ Model saved to {output_path}")


if __name__ == '__main__':
    main()