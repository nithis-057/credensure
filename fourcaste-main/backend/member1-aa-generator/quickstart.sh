#!/bin/bash

# AA Data Generator - Quickstart Script (FastAPI)
# This script automates the setup for the backend services

echo "🚀 Starting AA Data Generator Setup..."

# 1. Check for Python
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null
then
    echo "❌ Error: Python is not installed. Please install Python 3.8+."
    exit 1
fi

# 2. Create virtual environment
echo "📦 Creating virtual environment..."
python -m venv venv
source venv/Scripts/activate || source venv/bin/activate

# 3. Install 
echo "📥 Installing dependencies from backend/requirements.txt..."
pip install -r backend/requirements.txt

# 4. Setup environment variables
if [ ! -f .env ]; then
    echo "⚙️ Creating .env from .env.example..."
    cp .env.example .env
else
    echo "✅ .env already exists."
fi

# 5. Create necessary directories
echo "📁 Creating data directories..."
mkdir -p data/raw data/processed data/samples downloads

echo "===================================================="
echo "✅ SETUP COMPLETE!"
echo "===================================================="
echo "To start the FastAPI server:"
echo "  1. source venv/Scripts/activate (or venv/bin/activate)"
echo "  2. cd backend"
echo "  3. python app.py"
echo ""
echo "Interactive Docs: http://localhost:8000/docs"
echo "===================================================="
