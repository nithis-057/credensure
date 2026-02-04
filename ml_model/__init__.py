# ml_model/__init__.py
"""
Privacy-First Pre-Underwriting Intelligence System
ML Model Package
"""

from .model import train_business_intent_model, predict_probability
from .statistics import (
    compute_income_stability, 
    compute_cashflow_reliability, 
    generate_conservative_risk_flags
)
from .explainability import get_shap_explanations
from .pipeline import predict_single_user
from .utils import create_synthetic_labels, format_feature_explanation

__version__ = "1.0.0"

__all__ = [
    'train_business_intent_model',
    'predict_probability',
    'compute_income_stability',
    'compute_cashflow_reliability',
    'generate_conservative_risk_flags',
    'get_shap_explanations',
    'predict_single_user',
    'create_synthetic_labels',
    'format_feature_explanation'
]