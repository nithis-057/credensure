# server.py
"""
FastAPI server for ML Intelligence predictions.
Exposes business-intent probability endpoints for Member 3.

Run: python server.py
"""

import os
import sys
import pickle
import json
from pathlib import Path
from typing import Dict, List, Optional

# Ensure the module directory is in path for imports
MODULE_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(MODULE_DIR))

# Now patch the config imports in other modules
# This is needed because model.py, pipeline.py etc use "from .config import ..."
import importlib
import types

# Create a simple config module wrapper
def _load_config():
    config_path = MODULE_DIR / "config.py"
    with open(config_path, 'r') as f:
        config_code = f.read()
    config_module = types.ModuleType('config')
    exec(config_code, config_module.__dict__)
    return config_module

config = _load_config()

# Patch into both 'config' and module relative paths
sys.modules['config'] = config

# Now we can safely import our modules with some modifications
import numpy as np
import pandas as pd
import xgboost as xgb

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel
except ImportError:
    print("ERROR: FastAPI not installed. Run: pip install fastapi uvicorn")
    sys.exit(1)

from datetime import datetime

# Direct imports of data_loader (no relative imports)
from data_loader import load_member2_profiles, get_user_features, get_all_user_ids

# Configuration
SERVER_HOST = os.getenv("ML_SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("ML_SERVER_PORT", "8001"))
MODEL_PATH = MODULE_DIR / "models" / "business_intent_model.pkl"

# Initialize FastAPI app
app = FastAPI(
    title="Member 3 - ML Intelligence API",
    description="Business Intent Probability Predictions from Behavioral Features",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ INLINE IMPLEMENTATIONS (avoid import issues) ============

def train_model_inline(df: pd.DataFrame, verbose: bool = True):
    """Train XGBoost model inline to avoid import issues."""
    from sklearn.model_selection import train_test_split
    
    # Features to use
    feature_cols = [col for col in df.columns if col not in ['user_id']]
    
    X = df[feature_cols].copy()
    
    # Generate synthetic labels using heuristics
    scores = np.zeros(len(df))
    
    if 'merchant_txn_ratio' in df.columns:
        scores += np.clip(df['merchant_txn_ratio'], 0, 1) * 0.25
    
    if 'avg_unique_payers' in df.columns:
        pq = df['avg_unique_payers'].quantile(0.9)
        if pq > 0:
            scores += np.clip(df['avg_unique_payers'] / pq, 0, 1) * 0.15
    
    if 'payer_entropy' in df.columns:
        eq = df['payer_entropy'].quantile(0.9)
        if eq > 0:
            scores += np.clip(df['payer_entropy'] / eq, 0, 1) * 0.12
    
    if 'credit_frequency' in df.columns:
        fq = df['credit_frequency'].quantile(0.9)
        if fq > 0:
            scores += np.clip(df['credit_frequency'] / fq, 0, 1) * 0.10
    
    if 'weekend_activity_ratio' in df.columns:
        scores += np.clip(1 - df['weekend_activity_ratio'], 0, 1) * 0.08
    
    if 'inflow_outflow_ratio' in df.columns:
        optimal = 1 - np.abs(df['inflow_outflow_ratio'] - 1.1) / 2.0
        scores += np.clip(optimal, 0, 1) * 0.12
    
    if 'median_retention_time' in df.columns:
        rq = df['median_retention_time'].quantile(0.8)
        if rq > 0:
            scores += np.clip(df['median_retention_time'] / rq, 0, 1) * 0.10
    
    y = np.clip(scores + np.random.normal(0, 0.03, len(scores)), 0, 1)
    
    # Train/test split
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train XGBoost
    model = xgb.XGBRegressor(
        objective='reg:squarederror',
        n_estimators=150,
        max_depth=3,
        learning_rate=0.03,
        subsample=0.7,
        colsample_bytree=0.7,
        random_state=42,
        eval_metric='rmse'
    )
    
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    
    if verbose:
        y_pred = model.predict(X_val)
        rmse = np.sqrt(np.mean((y_val - y_pred)**2))
        print(f"✓ Model trained - Validation RMSE: {rmse:.4f}")
    
    return model, feature_cols


def predict_user_inline(model, features, user_df):
    """Predict for a single user inline."""
    available = [f for f in features if f in user_df.columns]
    X = user_df[available]
    
    prob = float(model.predict(X)[0])
    prob = prob * 0.85  # Conservative bias
    prob = np.clip(prob, 0.0, 1.0)
    
    row = user_df.iloc[0]
    
    # Income stability
    income_cv = row.get('income_cv', 0.5)
    retention = row.get('median_retention_time', 10)
    if income_cv < 0.25 and retention > 18:
        income_stability = "High"
    elif income_cv < 0.5 and retention > 10:
        income_stability = "Medium"
    else:
        income_stability = "Low"
    
    # Cashflow reliability
    inflow_outflow = row.get('inflow_outflow_ratio', 1.0)
    time_var = row.get('time_of_day_variance', 3.0)
    if 0.85 <= inflow_outflow <= 1.3 and time_var < 2.5:
        cashflow = "High"
    elif 0.6 <= inflow_outflow <= 1.8 and time_var < 4.5:
        cashflow = "Medium"
    else:
        cashflow = "Low"
    
    # Risk flags
    flags = []
    if income_cv > 0.7:
        flags.append("High income volatility detected")
    if inflow_outflow < 0.4:
        flags.append("Significant outflow exceeds inflow")
    elif inflow_outflow > 2.5:
        flags.append("Unusually high inflow-to-outflow ratio")
    if row.get('payer_entropy', 1) < 0.6:
        flags.append("Limited payer diversity")
    if not flags:
        flags = ["No significant flags"]
    
    # Explanations
    explanations = []
    if 'merchant_txn_ratio' in row.index:
        val = row['merchant_txn_ratio']
        direction = "increases" if val > 0.3 else "decreases"
        explanations.append(f"Merchant transaction ratio ({val:.2f}) {direction} business probability")
    if 'payer_entropy' in row.index:
        val = row['payer_entropy']
        direction = "increases" if val > 2 else "decreases"
        explanations.append(f"Payer diversity (entropy: {val:.2f}) {direction} business probability")
    if 'income_cv' in row.index:
        val = row['income_cv']
        direction = "decreases" if val > 0.5 else "increases"
        explanations.append(f"Income variability (CV: {val:.2f}) {direction} business probability")
    
    return {
        "business_intent_probability": round(prob, 4),
        "income_stability": income_stability,
        "cashflow_reliability": cashflow,
        "risk_flags": flags,
        "explanations": explanations
    }


# Response Models
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    service: str
    model_loaded: bool


class TrainResponse(BaseModel):
    success: bool
    message: str
    num_users_trained: int
    model_path: str


# Global model cache
_model_cache = {
    "model": None,
    "features": None,
    "profiles_df": None
}


def ensure_models_dir():
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_model():
    if not MODEL_PATH.exists():
        return None, None
    with open(MODEL_PATH, 'rb') as f:
        data = pickle.load(f)
        return data.get('model'), data.get('features')


def get_model():
    if _model_cache["model"] is None:
        model, features = load_model()
        _model_cache["model"] = model
        _model_cache["features"] = features
    return _model_cache["model"], _model_cache["features"]


def get_profiles_df():
    if _model_cache["profiles_df"] is None:
        _model_cache["profiles_df"] = load_member2_profiles()
    return _model_cache["profiles_df"]


# ============ ENDPOINTS ============

@app.get("/", response_model=HealthResponse)
async def root():
    model, _ = get_model()
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "ML Intelligence API (Member 3)",
        "model_loaded": model is not None
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    model, _ = get_model()
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "ML Intelligence API (Member 3)",
        "model_loaded": model is not None
    }


@app.post("/api/ml/train")
async def train_model():
    """Train the ML model using Member 2's data."""
    try:
        print("Loading Member 2 profiles...")
        profiles_df = load_member2_profiles()
        
        print(f"Training on {len(profiles_df)} users...")
        model, features = train_model_inline(
            profiles_df.drop(columns=['user_id'], errors='ignore'),
            verbose=True
        )
        
        ensure_models_dir()
        with open(MODEL_PATH, 'wb') as f:
            pickle.dump({'model': model, 'features': features}, f)
        
        _model_cache["model"] = model
        _model_cache["features"] = features
        _model_cache["profiles_df"] = profiles_df
        
        print(f"✓ Model saved to {MODEL_PATH}")
        
        return {
            "success": True,
            "message": "Model trained and saved successfully",
            "num_users_trained": len(profiles_df),
            "model_path": str(MODEL_PATH)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@app.get("/api/ml/predict/{user_id}")
async def predict_user(user_id: str):
    """Get business-intent prediction for a single user."""
    try:
        model, features = get_model()
        
        if model is None:
            raise HTTPException(
                status_code=400,
                detail="Model not trained. Call POST /api/ml/train first."
            )
        
        profiles_df = get_profiles_df()
        
        try:
            user_data = get_user_features(user_id, profiles_df)
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
        
        result = predict_user_inline(model, features, user_data)
        result["user_id"] = user_id
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/ml/predict_batch")
async def predict_all_users():
    """Get predictions for all users."""
    try:
        model, features = get_model()
        
        if model is None:
            raise HTTPException(
                status_code=400,
                detail="Model not trained. Call POST /api/ml/train first."
            )
        
        profiles_df = get_profiles_df()
        user_ids = get_all_user_ids(profiles_df)
        
        predictions = {}
        for user_id in user_ids:
            try:
                user_data = get_user_features(user_id, profiles_df)
                result = predict_user_inline(model, features, user_data)
                result["user_id"] = user_id
                predictions[user_id] = result
            except Exception as e:
                predictions[user_id] = {"error": str(e)}
        
        return {
            "success": True,
            "total_users": len(predictions),
            "predictions": predictions
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/ml/feature_importance")
async def get_importance():
    """Get feature importance from trained model."""
    try:
        model, features = get_model()
        
        if model is None:
            raise HTTPException(
                status_code=400,
                detail="Model not trained. Call POST /api/ml/train first."
            )
        
        importance = model.feature_importances_
        result = [
            {"feature": f, "importance": float(i)} 
            for f, i in sorted(zip(features, importance), key=lambda x: -x[1])
        ]
        
        return {"success": True, "features": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/ml/users")
async def list_users():
    """List all user IDs."""
    try:
        profiles_df = get_profiles_df()
        user_ids = get_all_user_ids(profiles_df)
        return {"success": True, "total_users": len(user_ids), "user_ids": user_ids}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Exception handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(status_code=404, content={"success": False, "error": "Not found"})


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(status_code=500, content={"success": False, "error": "Internal error"})


if __name__ == '__main__':
    import uvicorn
    
    print("=" * 60)
    print("🤖 ML INTELLIGENCE API (Member 3)")
    print("=" * 60)
    print(f"Host: {SERVER_HOST}")
    print(f"Port: {SERVER_PORT}")
    print(f"Model Path: {MODEL_PATH}")
    print("\nEndpoints:")
    print("  GET  /health")
    print("  POST /api/ml/train")
    print("  GET  /api/ml/predict/{user_id}")
    print("  GET  /api/ml/predict_batch")
    print("  GET  /api/ml/feature_importance")
    print("  GET  /api/ml/users")
    print(f"\n📚 Docs: http://localhost:{SERVER_PORT}/docs")
    print("=" * 60)
    
    uvicorn.run("server:app", host=SERVER_HOST, port=SERVER_PORT, reload=True)
