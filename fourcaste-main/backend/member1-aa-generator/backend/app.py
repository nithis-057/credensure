"""
FastAPI Application for AA Data Generation
Exposes endpoints for frontend integration
"""

from fastapi import FastAPI, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from collections import OrderedDict
import pandas as pd
import json
import os
from datetime import datetime

from aa_data_generator import AADataGenerator, generate_for_profile
from ingestion import AADataIngestion, normalize_aa_data
from config import *
from unified_pipeline import analyze_aa_data

# Initialize FastAPI app
app = FastAPI(
    title="AA Data Generator API",
    description="Synthetic Account Aggregator-style financial data generation system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global cache for generated data with size limit
MAX_CACHE_SIZE = 10  # Keep only last 10 generations
data_cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()


# Pydantic Models for Request/Response
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    service: str


class GenerateDataRequest(BaseModel):
    profile: Optional[str] = Field(None, description="Specific profile to generate")
    num_users: Optional[int] = Field(None, ge=1, le=100, description="Number of users (1-100)")
    include_all_profiles: bool = Field(True, description="Generate all profiles")
    filter_upi: bool = Field(True, description="Filter to UPI transactions only")


class GenerateDataResponse(BaseModel):
    success: bool
    cache_key: str
    data: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    user_profiles: List[Dict[str, Any]]
    validation_report: Dict[str, Any]


class ErrorResponse(BaseModel):
    success: bool = False
    error: str


class DownloadRequest(BaseModel):
    cache_key: str


class ValidateRequest(BaseModel):
    transactions: List[Dict[str, Any]]


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - returns health status"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "AA Data Generator API"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "AA Data Generator API"
    }


@app.get("/api/profiles")
async def get_profiles():
    """Get available user profiles and their descriptions"""
    profiles = {}
    
    for profile_name, pattern in PROFILE_PATTERNS.items():
        is_trap = pattern.get('is_trap', False)
        profiles[profile_name] = {
            'name': profile_name,
            'count': USER_PROFILES.get(profile_name, 0),
            'is_false_positive_trap': is_trap,
            'description': _get_profile_description(profile_name)
        }
    
    return {
        'profiles': profiles,
        'total_users': TOTAL_USERS
    }


def _get_profile_description(profile_name: str) -> str:
    """Get human-readable description of profile"""
    descriptions = {
        'salaried': 'Monthly salary inflows, stable bill payments, weekend shopping',
        'retail_merchant': 'Many small inflows from customers, large supplier outflows',
        'gig_worker': 'Irregular income from multiple platforms, high variance',
        'mixed': 'Regular salary plus side hustle income',
        'social_butterfly': '⚠️ FALSE POSITIVE: Student collecting small amounts from many friends',
        'rent_splitter': '⚠️ FALSE POSITIVE: Receiving rent from roommates monthly',
        'casual_seller': '⚠️ FALSE POSITIVE: One-time burst of sales activity'
    }
    return descriptions.get(profile_name, 'Unknown profile')


@app.post("/api/generate_aa_data")
def generate_aa_data(request: GenerateDataRequest):
    """
    Generate synthetic AA data
    
    Args:
        request: GenerateDataRequest with optional filters
        
    Returns:
        Generated data with metadata and validation report
    """
    try:
        profile = request.profile
        num_users = request.num_users
        include_all = request.include_all_profiles
        filter_upi = request.filter_upi
        
        # Generate data
        if profile and not include_all:
            print(f"Generating data for profile: {profile}")
            generator = AADataGenerator()
            
            # Override profiles
            original = USER_PROFILES.copy()
            USER_PROFILES.clear()
            USER_PROFILES[profile] = num_users or 10
            
            raw_data = generator.generate(num_rows=(num_users or 10) * 250)
            
            # Restore
            USER_PROFILES.clear()
            USER_PROFILES.update(original)
        else:
            print("Generating data for all profiles")
            generator = AADataGenerator()
            raw_data = generator.generate(num_rows=25000)
        
        # Normalize
        print("Normalizing data...")
        ingestion = AADataIngestion()
        ingestion.load_data(raw_data)
        normalized_data = ingestion.normalize(filter_upi=filter_upi)
        
        # Convert to JSON-serializable format
        result = normalized_data.to_dict(orient='records')
        
        # Cache for later retrieval with size management
        cache_key = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Evict oldest entry if cache is full
        if len(data_cache) >= MAX_CACHE_SIZE:
            data_cache.popitem(last=False)  # Remove oldest (FIFO)
        
        data_cache[cache_key] = {
            'data': normalized_data,
            'metadata': {
                'total_transactions': len(normalized_data),
                'total_users': int(normalized_data['internal_user_id'].nunique()),
                'upi_transactions': int(normalized_data['is_upi'].sum()) if 'is_upi' in normalized_data else len(normalized_data),
                'date_range': {
                    'start': str(normalized_data['timestamp'].min()),
                    'end': str(normalized_data['timestamp'].max())
                },
                'generated_at': datetime.now().isoformat()
            }
        }
        
        # Get user list with profiles
        user_profiles = []
        for user in generator.users:
            user_txns = normalized_data[
                normalized_data['internal_user_id'] == user['user_id']
            ]
            if len(user_txns) > 0:
                user_profiles.append({
                    'user_id': user['user_id'],
                    'profile': user['profile'],
                    'transaction_count': len(user_txns)
                })
        
        return {
            'success': True,
            'cache_key': cache_key,
            'data': result,
            'metadata': data_cache[cache_key]['metadata'],
            'user_profiles': user_profiles,
            'validation_report': ingestion.validation_report
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/user_data/{user_id}")
async def get_user_data(
    user_id: str,
    cache_key: str = Query(..., description="Cache key from generate_aa_data response")
):
    """
    Get transactions for a specific user
    
    Args:
        user_id: User ID (e.g., U001)
        cache_key: Cache key from previous generation
        
    Returns:
        User transactions and statistics
    """
    try:
        if not cache_key or cache_key not in data_cache:
            raise HTTPException(
                status_code=404,
                detail='Data not found. Generate data first.'
            )
        
        cached_data = data_cache[cache_key]['data']
        user_data = cached_data[cached_data['internal_user_id'] == user_id]
        
        if len(user_data) == 0:
            raise HTTPException(
                status_code=404,
                detail=f'User {user_id} not found'
            )
        
        return {
            'success': True,
            'user_id': user_id,
            'transactions': user_data.to_dict(orient='records'),
            'stats': {
                'total_transactions': len(user_data),
                'total_credits': int(len(user_data[user_data['direction'] == 'credit'])),
                'total_debits': int(len(user_data[user_data['direction'] == 'debit'])),
                'unique_counterparties': int(user_data['counterparty_id'].nunique()),
                'date_range': {
                    'start': str(user_data['timestamp'].min()),
                    'end': str(user_data['timestamp'].max())
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/download/{format}")
async def download_data(format: str, request: DownloadRequest):
    """
    Download generated data in specified format
    
    Args:
        format: 'json' or 'csv'
        request: DownloadRequest with cache_key
        
    Returns:
        File download
    """
    try:
        cache_key = request.cache_key
        
        if not cache_key or cache_key not in data_cache:
            raise HTTPException(
                status_code=404,
                detail='Data not found'
            )
        
        cached_data = data_cache[cache_key]['data']
        
        # Create downloads directory
        os.makedirs('./downloads', exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if format == 'json':
            filename = f'aa_data_{timestamp}.json'
            filepath = f'./downloads/{filename}'
            cached_data.to_json(filepath, orient='records', indent=2)
            
        elif format == 'csv':
            filename = f'aa_data_{timestamp}.csv'
            filepath = f'./downloads/{filename}'
            cached_data.to_csv(filepath, index=False)
            
        else:
            raise HTTPException(
                status_code=400,
                detail='Invalid format. Use json or csv'
            )
        
        return FileResponse(
            path=filepath,
            filename=filename,
            media_type='application/octet-stream'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/validate")
async def validate_data(request: ValidateRequest):
    """
    Validate uploaded AA data
    
    Args:
        request: ValidateRequest with transactions list
        
    Returns:
        Validation report and normalized data
    """
    try:
        transactions = request.transactions
        
        if not transactions:
            raise HTTPException(
                status_code=400,
                detail='No transactions provided'
            )
        
        # Run normalization
        ingestion = AADataIngestion()
        ingestion.load_data(transactions)
        normalized = ingestion.normalize(filter_upi=False)
        
        return {
            'success': True,
            'validation_report': ingestion.validation_report,
            'normalized_data': normalized.to_dict(orient='records')
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/demo/trap/{profile}")
def get_trap_demo(profile: str):
    """
    Get a demo dataset specifically designed to showcase false positive traps
    
    Args:
        profile: One of the trap profiles (social_butterfly, rent_splitter, casual_seller)
        
    Returns:
        Curated dataset that demonstrates the trap characteristics
    """
    try:
        trap_profiles = ['social_butterfly', 'rent_splitter', 'casual_seller']
        
        if profile not in trap_profiles:
            raise HTTPException(
                status_code=400,
                detail=f'Invalid trap profile. Must be one of: {trap_profiles}'
            )
        
        # Generate focused dataset for the trap
        print(f"Generating trap demo for {profile}...")
        df = generate_for_profile(profile, num_users=3)
        
        # Get statistics to highlight the trap characteristics
        ingestion = AADataIngestion()
        ingestion.load_data(df)
        normalized = ingestion.normalize(filter_upi=False)
        stats = ingestion.get_profile_stats()
        
        return {
            'success': True,
            'profile': profile,
            'description': _get_profile_description(profile),
            'sample_data': normalized.head(50).to_dict(orient='records'),
            'trap_characteristics': {
                'total_users': len(stats),
                'avg_unique_counterparties': float(stats['unique_counterparties'].mean()),
                'avg_transactions': float(stats['total_transactions'].mean()),
                'merchant_ratio': float(normalized['is_merchant'].mean()),
                'explanation': _get_trap_explanation(profile)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _get_trap_explanation(profile: str) -> str:
    """Get explanation of why this profile is a false positive trap"""
    explanations = {
        'social_butterfly': 'High entropy (many unique payers) but small amounts from friends, not customers. Looks like a business but is actually personal collections.',
        'rent_splitter': 'Regular monthly inflows that mimic business revenue, but are actually rent from roommates. Timing pattern is suspicious.',
        'casual_seller': 'Burst of transaction activity that looks like a new business, but then stops completely. One-time sale event, not ongoing business.'
    }
    return explanations.get(profile, 'Unknown trap type')


@app.get("/api/sample/{profile}")
async def get_sample(profile: str):
    """
    Get sample data for a specific profile
    
    Args:
        profile: Profile name (e.g., salaried, retail_merchant)
        
    Returns:
        Sample transactions for the profile
    """
    try:
        if profile not in USER_PROFILES:
            raise HTTPException(
                status_code=400,
                detail=f'Invalid profile: {profile}'
            )
        
        # Check if sample file exists
        sample_path = os.path.join(SAMPLE_DATA_PATH, f'{profile}_sample.json')
        
        if os.path.exists(sample_path):
            with open(sample_path, 'r') as f:
                sample_data = json.load(f)
        else:
            # Generate on the fly
            print(f"Generating sample for {profile}...")
            df = generate_for_profile(profile, num_users=5)
            sample_data = df.head(50).to_dict(orient='records')
        
        return {
            'success': True,
            'profile': profile,
            'sample': sample_data,
            'description': _get_profile_description(profile)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats")
async def get_stats(cache_key: str = Query(..., description="Cache key from generate_aa_data")):
    """
    Get statistics about available data
    
    Args:
        cache_key: Cache key from previous generation
        
    Returns:
        Statistical summary of the data
    """
    try:
        if not cache_key or cache_key not in data_cache:
            raise HTTPException(
                status_code=404,
                detail='No data available'
            )
        
        cached_data = data_cache[cache_key]['data']
        
        # Calculate stats
        total_txns = len(cached_data)
        credits = cached_data[cached_data['direction'] == 'credit']
        debits = cached_data[cached_data['direction'] == 'debit']
        
        stats = {
            'total_transactions': total_txns,
            'total_users': int(cached_data['internal_user_id'].nunique()),
            'upi_percentage': float((cached_data['is_upi'].sum() / total_txns * 100)) if 'is_upi' in cached_data else 100.0,
            'merchant_percentage': float((cached_data['is_merchant'].sum() / total_txns * 100)),
            'credit_debit_ratio': float(len(credits) / len(debits)) if len(debits) > 0 else 0.0,
            'date_range': {
                'start': str(cached_data['timestamp'].min()),
                'end': str(cached_data['timestamp'].max())
            },
            'total_volume': {
                'credits': float(credits['amount'].sum()),
                'debits': float(debits['amount'].sum())
            }
        }
        
        return {
            'success': True,
            'stats': stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@app.get("/api/behavioral_profiles")
async def get_behavioral_profiles():
    """
    Get the behavioral profiles generated by Member 2
    This is the handoff endpoint for Member 3
    """
    try:
        # Path to Member 2 Output
        # Assuming folder structure: backend/member1-aa-generator/backend/app.py
        # Target: backend/member2-behavioral-intelligence/data/output/user_behaviour_profiles.json
        
        base_dir = os.path.dirname(os.path.abspath(__file__))
        target_path = os.path.join(base_dir, '..', '..', 'member2-behavioral-intelligence', 'data', 'output', 'user_behaviour_profiles.json')
        target_path = os.path.normpath(target_path)
        
        if not os.path.exists(target_path):
            raise HTTPException(
                status_code=404,
                detail="Behavioral profiles not found. Has Member 2 run the pipeline?"
            )
            
        return FileResponse(
            path=target_path,
            media_type='application/json',
            filename='user_behaviour_profiles.json'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ UNIFIED ANALYSIS ENDPOINT (Member 4 Integration) ============

@app.post("/analyze")
async def analyze_aa_file(file: UploadFile = File(...)):
    """
    Unified Analysis Endpoint for Member 4 React Frontend.
    
    Accepts an AA JSON file upload and runs the complete pipeline:
    1. Parse and normalize transactions (Member 1)
    2. Extract behavioral features (Member 2)
    3. Run ML predictions (Member 3)
    4. Return formatted results for dashboard
    
    Args:
        file: Uploaded AA JSON file (FormData)
    
    Returns:
        List of user analysis results matching Member 4 schema
    """
    try:
        # Read and parse uploaded file
        content = await file.read()
        
        try:
            data = json.loads(content.decode('utf-8'))
        except json.JSONDecodeError as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON file: {str(e)}")
        
        # Handle different input formats
        if isinstance(data, dict):
            # If it's a dict with 'transactions' key
            if 'transactions' in data:
                transactions = data['transactions']
            # If it's a dict with 'data' key (from our generate endpoint)
            elif 'data' in data:
                transactions = data['data']
            else:
                # Assume it's a dict of users
                transactions = list(data.values()) if data else []
        elif isinstance(data, list):
            transactions = data
        else:
            raise HTTPException(status_code=400, detail="Expected JSON array or object with 'transactions' key")
        
        if not transactions:
            raise HTTPException(status_code=400, detail="No transactions found in uploaded file")
        
        # Run unified pipeline
        results = analyze_aa_data(transactions)
        
        return {
            "success": True,
            "total_users": len(results),
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/api/analyze")
async def analyze_aa_file_api(file: UploadFile = File(...)):
    """Alias for /analyze endpoint with /api prefix."""
    return await analyze_aa_file(file)

# Exception handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            'success': False,
            'error': 'Endpoint not found'
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            'success': False,
            'error': 'Internal server error'
        }
    )


if __name__ == '__main__':
    import uvicorn
    
    print("=" * 60)
    print("🚀 AA DATA GENERATOR API (FastAPI)")
    print("=" * 60)
    print(f"Host: {API_HOST}")
    print(f"Port: {API_PORT}")
    print(f"Reload: {API_RELOAD}")
    print("\nAvailable endpoints:")
    print("  GET  /")
    print("  GET  /health")
    print("  GET  /api/profiles")
    print("  POST /api/generate_aa_data")
    print("  GET  /api/user_data/{user_id}")
    print("  POST /api/download/{format}")
    print("  POST /api/validate")
    print("  GET  /api/sample/{profile}")
    print("  GET  /api/stats")
    print("\n📚 Documentation:")
    print(f"  Swagger UI: http://{API_HOST}:{API_PORT}/docs")
    print(f"  ReDoc: http://{API_HOST}:{API_PORT}/redoc")
    print("=" * 60)
    
    uvicorn.run(
        "app:app",
        host=API_HOST,
        port=API_PORT,
        reload=API_RELOAD
    )