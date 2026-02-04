# run_pipeline.py
"""
Main entry point to run the complete pipeline
"""

import sys
from pathlib import Path


# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.pipeline import BehavioralIntelligencePipeline
from src.api_client import Member1Client

def main():
    """Run the complete behavioral intelligence pipeline"""
    
    # Configuration
    BASE_DIR = Path(__file__).parent
    INPUT_DIR = BASE_DIR / 'data' / 'input'
    OUTPUT_DIR = BASE_DIR / 'data' / 'output'
    
    print("🚀 Starting Behavioral Intelligence Pipeline...")
    print("="*50)
    
    # --- Step 1: Fetch Data from Member 1 ---
    print("\n[Step 1] Fetching fresh data from Member 1 API...")
    client = Member1Client()
    input_file = client.fetch_data(output_dir=str(INPUT_DIR))
    
    if not input_file:
        print("\n❌ Failed to fetch data from API.")
        print("💡 Tip: Make sure Member 1 server is running at http://localhost:8000")
        print("   Usage: cd ../member1-aa-generator/backend && python app.py")
        
        # Check if local fallback exists
        fallback_file = INPUT_DIR / 'transactions.json'
        if fallback_file.exists():
            print(f"\n⚠️  Falling back to local file: {fallback_file}")
            input_file = str(fallback_file)
        else:
            return

    # --- Step 2: Run Intelligence Pipeline ---
    print(f"\n[Step 2] Processing data: {input_file}")
    
    pipeline = BehavioralIntelligencePipeline(input_file, str(OUTPUT_DIR))
    pipeline.run()
    
    print("\n🎉 All done! Output ready for Member 3.")
    print(f"📦 Main output file: {OUTPUT_DIR / 'user_behaviour_profiles.json'}")

if __name__ == "__main__":
    main()