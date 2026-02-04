# src/clustering.py
"""
Clustering Module
Groups users into 4 behavioral clusters using K-Means
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from typing import Tuple

class BehaviorClusterer:
    """Performs K-Means clustering on behavioral features"""
    
    def __init__(self, n_clusters: int = 4, random_state: int = 42):
        """
        Initialize clusterer
        
        Args:
            n_clusters: Number of clusters (default 4)
            random_state: Random seed for reproducibility
        """
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.scaler = StandardScaler()
        self.kmeans = None
        self.feature_columns = None
        
    def fit_predict(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """
        Fit K-Means and assign clusters
        
        Args:
            feature_df: DataFrame with features (user_id as index)
            
        Returns:
            DataFrame with added 'cluster_id' column
        """
        # Store feature columns
        self.feature_columns = feature_df.columns.tolist()
        
        print("🧹 Cleaning features...")
        cleaned_features = self._clean_features(feature_df)
        
        print("📏 Scaling features...")
        scaled_features = self._scale_features(cleaned_features)
        
        print("🎯 Running K-Means clustering...")
        cluster_labels = self._cluster(scaled_features)
        
        # Add cluster labels to original dataframe
        result_df = feature_df.copy()
        result_df['cluster_id'] = cluster_labels
        
        return result_df
    
    def _clean_features(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle Inf and NaN values
        
        Strategy:
        - Replace Inf with a large number (99999)
        - Replace -Inf with a small number (-99999)
        - Fill NaN with 0
        """
        cleaned = feature_df.copy()
        
        # Replace infinities
        cleaned = cleaned.replace([np.inf], 99999)
        cleaned = cleaned.replace([-np.inf], -99999)
        
        # Fill NaN with 0
        cleaned = cleaned.fillna(0)
        
        print(f"   - Replaced {(feature_df == np.inf).sum().sum()} Inf values")
        print(f"   - Replaced {(feature_df == -np.inf).sum().sum()} -Inf values")
        print(f"   - Filled {feature_df.isna().sum().sum()} NaN values")
        
        return cleaned
    
    def _scale_features(self, feature_df: pd.DataFrame) -> np.ndarray:
        """
        Standardize features to Mean=0, Variance=1
        
        Why? K-Means is sensitive to scale. Without scaling,
        features with large values dominate the clustering.
        """
        scaled = self.scaler.fit_transform(feature_df)
        
        print(f"   - Scaled {feature_df.shape[1]} features")
        print(f"   - Shape: {scaled.shape}")
        
        return scaled
    
    def _cluster(self, scaled_features: np.ndarray) -> np.ndarray:
        """
        Apply K-Means clustering
        
        Returns:
            Array of cluster labels (0 to K-1)
        """
        self.kmeans = KMeans(
            n_clusters=self.n_clusters,
            random_state=self.random_state,
            n_init=10,  # Number of times to run with different seeds
            max_iter=300
        )
        
        cluster_labels = self.kmeans.fit_predict(scaled_features)
        
        print(f"   - Created {self.n_clusters} clusters")
        print(f"   - Inertia (lower is better): {self.kmeans.inertia_:.2f}")
        
        return cluster_labels
    
    def generate_cluster_profile(self, clustered_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate mean feature values for each cluster
        
        This helps interpret what each cluster represents
        
        Args:
            clustered_df: DataFrame with features and cluster_id
            
        Returns:
            DataFrame with cluster_id as index and mean feature values
        """
        # Group by cluster and calculate mean
        profile = clustered_df.groupby('cluster_id')[self.feature_columns].mean()
        
        # Add cluster size
        cluster_sizes = clustered_df['cluster_id'].value_counts().sort_index()
        profile['cluster_size'] = cluster_sizes
        
        return profile


def save_clustered_data(clustered_df: pd.DataFrame, output_path: str):
    """Save clustered data to CSV"""
    clustered_df.to_csv(output_path)
    print(f"✅ Clustered data saved to {output_path}")


def save_cluster_profile(profile_df: pd.DataFrame, output_path: str):
    """Save cluster profile to CSV"""
    profile_df.to_csv(output_path)
    print(f"✅ Cluster profile saved to {output_path}")


# ========== MAIN EXECUTION ==========
if __name__ == "__main__":
    # Example usage
    print("🔧 Loading features...")
    features = pd.read_csv('../data/output/features.csv', index_col='internal_user_id')
    
    print("\n🎯 Clustering users...")
    clusterer = BehaviorClusterer(n_clusters=4, random_state=42)
    clustered_data = clusterer.fit_predict(features)
    
    print("\n📊 Generating cluster profiles...")
    cluster_profile = clusterer.generate_cluster_profile(clustered_data)
    
    print("\n🎭 Cluster Sanity Report:")
    print("="*80)
    print(cluster_profile.round(3))
    print("="*80)
    
    print("\n💾 Saving results...")
    save_clustered_data(clustered_data, '../data/output/clustered_features.csv')
    save_cluster_profile(cluster_profile, '../data/output/cluster_profile.csv')
    
    print("\n✅ Clustering complete!")