
import pandas as pd
import json
from datetime import datetime

def load_data(file_path):
    """Load JSON data into a DataFrame and ensure correct datatypes"""
    try:
        df = pd.read_json(file_path)
        # Ensure timestamp is datetime
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
        return df
    except Exception as e:
        print(f"Error loading data: {e}")
        raise e
