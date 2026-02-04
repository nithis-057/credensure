# src/pipeline.py
"""
End-to-End Pipeline
Combines feature engineering and clustering
Produces final output for Member 3 (ML Lead)
"""

import pandas as pd
import json
from pathlib import Path
from features import FeatureEngineer, load_transaction_data
from clustering import BehaviorClusterer

class BehavioralIntelligencePipeline:
    """Complete pipeline from raw transactions to clustered profiles"""
    
    def __init__(self, input_path: str, output_dir: str):
        """
        Initialize pipeline
        
        Args:
            input_path: Path to transaction JSON from Member 1
            output_dir: Directory to save outputs
        """
        self.input_path = input_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.raw_data = None
        self.features = None
        self.clustered_data = None
        self.cluster_profile = None
        
    def run(self):
        """Execute full pipeline"""
        print("="*80)
        print("🚀 BEHAVIORAL INTELLIGENCE PIPELINE")
        print("="*80)
        
        # Step 1: Load data
        print("\n📥 STEP 1: Loading transaction data...")
        self.raw_data = load_transaction_data(self.input_path)
        print(f"   ✓ Loaded {len(self.raw_data)} transactions")
        print(f"   ✓ Found {self.raw_data['internal_user_id'].nunique()} unique users")
        
        # Step 2: Feature engineering
        print("\n🔧 STEP 2: Feature Engineering...")
        engineer = FeatureEngineer(self.raw_data)
        self.features = engineer.calculate_all_features()
        print(f"   ✓ Calculated {len(self.features.columns)} features")
        print(f"   ✓ Processed {len(self.features)} users")
        
        # Step 3: Clustering
        print("\n🎯 STEP 3: Clustering...")
        clusterer = BehaviorClusterer(n_clusters=4, random_state=42)
        self.clustered_data = clusterer.fit_predict(self.features)
        self.cluster_profile = clusterer.generate_cluster_profile(self.clustered_data)
        print(f"   ✓ Assigned users to 4 clusters")
        
        # Step 4: Generate outputs
        print("\n💾 STEP 4: Saving outputs...")
        self._save_outputs()
        
        # Step 5: Generate report
        print("\n📊 STEP 5: Generating summary report...")
        self._generate_report()
        
        print("\n" + "="*80)
        print("✅ PIPELINE COMPLETE!")
        print("="*80)
        
    def _save_outputs(self):
        """Save all outputs to files"""
        
        # 1. Save raw features (CSV)
        features_path = self.output_dir / 'features.csv'
        self.features.to_csv(features_path)
        print(f"   ✓ Saved features to {features_path}")
        
        # 2. Save clustered data (CSV)
        clustered_path = self.output_dir / 'clustered_features.csv'
        self.clustered_data.to_csv(clustered_path)
        print(f"   ✓ Saved clustered data to {clustered_path}")
        
        # 3. Save cluster profile (CSV)
        profile_path = self.output_dir / 'cluster_profile.csv'
        self.cluster_profile.to_csv(profile_path)
        print(f"   ✓ Saved cluster profile to {profile_path}")
        
        # 4. Save final JSON for Member 3 (MAIN OUTPUT)
        self._save_member3_handoff()
        
    def _save_member3_handoff(self):
        """
        Create the main output JSON for Member 3
        
        Format:
        {
            "user_id": {
                "features": {...},
                "cluster_id": 0,
                "cluster_profile": {...}
            }
        }
        """
        handoff_data = {}
        
        for user_id in self.clustered_data.index:
            user_row = self.clustered_data.loc[user_id]
            cluster_id = int(user_row['cluster_id'])
            
            # Get feature values (exclude cluster_id)
            feature_dict = user_row.drop('cluster_id').to_dict()
            
            # Get cluster profile
            cluster_profile_dict = self.cluster_profile.loc[cluster_id].to_dict()
            
            handoff_data[user_id] = {
                'features': feature_dict,
                'cluster_id': cluster_id,
                'cluster_profile': cluster_profile_dict
            }
        
        # Save as JSON
        output_path = self.output_dir / 'user_behaviour_profiles.json'
        with open(output_path, 'w') as f:
            json.dump(handoff_data, f, indent=2)
        
        print(f"   ✓ Saved Member 3 handoff to {output_path}")
        print(f"   📦 Format: JSON with {len(handoff_data)} user profiles")
        
    def _generate_report(self):
        """Print summary statistics and insights"""
        
        print("\n" + "="*80)
        print("📈 CLUSTER ANALYSIS REPORT")
        print("="*80)
        
        print("\n🎭 Cluster Sizes:")
        cluster_sizes = self.clustered_data['cluster_id'].value_counts().sort_index()
        for cluster_id, size in cluster_sizes.items():
            percentage = (size / len(self.clustered_data)) * 100
            print(f"   Cluster {cluster_id}: {size} users ({percentage:.1f}%)")
        
        print("\n📊 Feature Statistics Per Cluster:")
        print(self.cluster_profile.round(3).to_string())
        
        print("\n🔍 Cluster Interpretations (Auto-generated):")
        self._interpret_clusters()
        
    def _interpret_clusters(self):
        """Provide interpretations of what each cluster might represent"""
        
        for cluster_id in range(4):
            profile = self.cluster_profile.loc[cluster_id]
            
            print(f"\n   🎯 Cluster {cluster_id}:")
            
            # Interpretation logic based on feature values
            if profile['weekday_activity_ratio'] > 0.7:
                print("      - High weekday activity (likely salaried)")
            elif profile['weekend_activity_ratio'] > 0.3:
                print("      - Significant weekend activity (possible business)")
            
            if profile['payer_entropy'] > 2.5:
                print("      - High payer diversity (many income sources)")
            elif profile['payer_entropy'] < 1.0:
                print("      - Low payer diversity (few income sources)")
            
            if profile['income_cv'] < 0.3:
                print("      - Stable income (low variability)")
            elif profile['income_cv'] > 1.0:
                print("      - Variable income (high variability)")
            
            if profile['merchant_txn_ratio'] > 0.5:
                print("      - High merchant transactions (B2B possible)")


# ========== MAIN EXECUTION ==========
if __name__ == "__main__":
    import sys
    
    # Check command line arguments
    if len(sys.argv) < 2:
        print("Usage: python pipeline.py <input_json_path>")
        print("Example: python pipeline.py ../data/input/transactions.json")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_dir = '../data/output'
    
    # Run pipeline
    pipeline = BehavioralIntelligencePipeline(input_path, output_dir)
    pipeline.run()