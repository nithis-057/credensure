# ml_model/statistics.py
"""
Deterministic post-model statistics (NO ML)
Enhanced with false-positive pattern detection
"""

import pandas as pd
from typing import List, Dict, Tuple

from .config import (
    INCOME_STABILITY_THRESHOLDS,
    CASHFLOW_RELIABILITY_THRESHOLDS,
    RISK_FLAG_THRESHOLDS,
    FALSE_POSITIVE_PATTERNS
)


def detect_false_positive_patterns(row: pd.Series) -> Tuple[List[str], float]:
    """
    Detect if user matches false-positive behavioral patterns.
    
    These are legitimate personal behaviors that should NOT be 
    confidently classified as business income:
    - Social Butterfly: High payer diversity, small amounts
    - Rent Splitter: Regular inflows from roommates
    - Casual Seller: Burst activity, then stops
    
    Args:
        row: Single user's feature row
        
    Returns:
        Tuple of (list of matched patterns, maximum penalty to apply)
    """
    matched_patterns = []
    max_penalty = 0.0
    
    for pattern_name, pattern_config in FALSE_POSITIVE_PATTERNS.items():
        conditions = pattern_config['conditions']
        all_conditions_met = True
        
        # Check each condition
        for feature_check, threshold in conditions.items():
            parts = feature_check.split('_')
            
            # Extract feature name and comparison operator
            if parts[-1] in ['min', 'max']:
                operator = parts[-1]
                feature = '_'.join(parts[:-1])
            else:
                continue
            
            # Skip if feature not available
            if feature not in row.index:
                all_conditions_met = False
                break
            
            value = row[feature]
            
            # Apply condition
            if operator == 'min' and value < threshold:
                all_conditions_met = False
                break
            elif operator == 'max' and value > threshold:
                all_conditions_met = False
                break
        
        # If all conditions met, add to matched patterns
        if all_conditions_met:
            matched_patterns.append(pattern_name)
            max_penalty = max(max_penalty, pattern_config['penalty'])
    
    return matched_patterns, max_penalty


def compute_income_stability(row: pd.Series) -> str:
    """
    Deterministic income stability classification.
    Enhanced with stricter thresholds.
    
    Based on:
    - income_cv (coefficient of variation)
    - median_retention_time
    
    Args:
        row: Single user's feature row
        
    Returns:
        "Low" | "Medium" | "High"
    """
    income_cv = row['income_cv']
    retention_time = row['median_retention_time']
    
    high_thresholds = INCOME_STABILITY_THRESHOLDS['high']
    medium_thresholds = INCOME_STABILITY_THRESHOLDS['medium']
    
    # Stricter criteria for "High"
    if (income_cv < high_thresholds['income_cv_max'] and 
        retention_time > high_thresholds['retention_time_min']):
        return "High"
    elif (income_cv < medium_thresholds['income_cv_max'] and 
          retention_time > medium_thresholds['retention_time_min']):
        return "Medium"
    else:
        return "Low"


def compute_cashflow_reliability(row: pd.Series) -> str:
    """
    Deterministic cashflow reliability classification.
    Enhanced with stricter balance requirements.
    
    Based on:
    - inflow_outflow_ratio
    - time_of_day_variance
    - balance_volatility (if available)
    
    Args:
        row: Single user's feature row
        
    Returns:
        "Low" | "Medium" | "High"
    """
    inflow_outflow = row['inflow_outflow_ratio']
    time_variance = row['time_of_day_variance']
    
    high_thresholds = CASHFLOW_RELIABILITY_THRESHOLDS['high']
    medium_thresholds = CASHFLOW_RELIABILITY_THRESHOLDS['medium']
    
    # Additional check for balance volatility if available
    balance_penalty = False
    if 'balance_volatility' in row.index and row['balance_volatility'] > 0.6:
        balance_penalty = True
    
    # Stricter criteria with balance consideration
    if (high_thresholds['inflow_outflow_min'] <= inflow_outflow <= high_thresholds['inflow_outflow_max'] and 
        time_variance < high_thresholds['time_variance_max'] and
        not balance_penalty):
        return "High"
    elif (medium_thresholds['inflow_outflow_min'] <= inflow_outflow <= medium_thresholds['inflow_outflow_max'] and 
          time_variance < medium_thresholds['time_variance_max']):
        return "Medium"
    else:
        return "Low"


def generate_conservative_risk_flags(row: pd.Series) -> List[str]:
    """
    Generate conservative risk flags based on deterministic rules.
    Enhanced with false-positive pattern detection.
    
    ⚠️ These are NOT rejections - only advisory signals for the lender.
    
    Args:
        row: Single user's feature row
        
    Returns:
        List of risk flag strings
    """
    flags = []
    thresholds = RISK_FLAG_THRESHOLDS
    
    # CRITICAL: Check for false-positive patterns FIRST
    fp_patterns, fp_penalty = detect_false_positive_patterns(row)
    
    if fp_patterns:
        for pattern in fp_patterns:
            pattern_desc = FALSE_POSITIVE_PATTERNS[pattern]['description']
            flags.append(f"⚠️ Pattern detected: {pattern_desc}")
    
    # Very low income stability
    if row['income_cv'] > thresholds['high_income_volatility']:
        flags.append("High income volatility detected")
    
    # Extreme inflow/outflow imbalance
    if row['inflow_outflow_ratio'] < thresholds['low_inflow_outflow']:
        flags.append("Significant outflow exceeds inflow")
    elif row['inflow_outflow_ratio'] > thresholds['high_inflow_outflow']:
        flags.append("Unusually high inflow-to-outflow ratio")
    
    # Low transaction diversity
    if row['payer_entropy'] < thresholds['low_payer_entropy']:
        flags.append("Limited payer diversity")
    
    # Very low retention
    if row['median_retention_time'] < thresholds['low_retention_time']:
        flags.append("Low cash retention pattern")
    
    # Irregular activity timing
    if row['time_of_day_variance'] > thresholds['high_time_variance']:
        flags.append("Irregular transaction timing")
    
    # Low merchant activity despite high transaction volume
    if (row.get('merchant_txn_ratio', 0) < 0.15 and 
        row.get('credit_frequency', 0) > 12):
        flags.append("High transaction volume with minimal merchant activity")
    
    # High balance volatility
    if 'balance_volatility' in row.index and row['balance_volatility'] > 0.7:
        flags.append("High balance volatility pattern")
    
    # Small ticket sizes with high frequency
    if ('avg_ticket_size' in row.index and 
        row['avg_ticket_size'] < 500 and 
        row.get('credit_frequency', 0) > 15):
        flags.append("Small transaction amounts despite high frequency")
    
    return flags if flags else ["No significant flags"]