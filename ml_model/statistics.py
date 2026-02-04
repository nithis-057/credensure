# ml_model/statistics.py
"""
Deterministic post-model statistics (NO ML)
"""

import pandas as pd
from typing import List

from .config import (
    INCOME_STABILITY_THRESHOLDS,
    CASHFLOW_RELIABILITY_THRESHOLDS,
    RISK_FLAG_THRESHOLDS
)


def compute_income_stability(row: pd.Series) -> str:
    """
    Deterministic income stability classification.
    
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
    
    # Low CV = stable income; High retention = consistent patterns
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
    
    Based on:
    - inflow_outflow_ratio
    - time_of_day_variance
    
    Args:
        row: Single user's feature row
        
    Returns:
        "Low" | "Medium" | "High"
    """
    inflow_outflow = row['inflow_outflow_ratio']
    time_variance = row['time_of_day_variance']
    
    high_thresholds = CASHFLOW_RELIABILITY_THRESHOLDS['high']
    medium_thresholds = CASHFLOW_RELIABILITY_THRESHOLDS['medium']
    
    # Balanced inflows/outflows + predictable timing = reliable
    if (high_thresholds['inflow_outflow_min'] <= inflow_outflow <= high_thresholds['inflow_outflow_max'] and 
        time_variance < high_thresholds['time_variance_max']):
        return "High"
    elif (medium_thresholds['inflow_outflow_min'] <= inflow_outflow <= medium_thresholds['inflow_outflow_max'] and 
          time_variance < medium_thresholds['time_variance_max']):
        return "Medium"
    else:
        return "Low"


def generate_conservative_risk_flags(row: pd.Series) -> List[str]:
    """
    Generate conservative risk flags based on deterministic rules.
    
    ⚠️ These are NOT rejections - only advisory signals for the lender.
    
    Args:
        row: Single user's feature row
        
    Returns:
        List of risk flag strings
    """
    flags = []
    thresholds = RISK_FLAG_THRESHOLDS
    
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
    
    return flags if flags else ["No significant flags"]