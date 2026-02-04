
import requests
import json
import time
import os
from pathlib import Path
from typing import Optional

class Member1Client:
    """
    Client to interact with Member 1's API.
    """
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url

    def fetch_data(self, output_dir: str, num_users=100, file_format="json") -> Optional[str]:
        """
        Automates the process of generating and downloading data from Member 1.
        Returns the absolute path to the downloaded file.
        """
        os.makedirs(output_dir, exist_ok=True)

        # 1. Trigger Data Generation (The "Order")
        print(f"🚀 Requesting generation for {num_users} users...")
        gen_url = f"{self.base_url}/api/generate_aa_data"
        
        try:
            gen_response = requests.post(gen_url, json={"num_users": num_users})
            
            if gen_response.status_code != 200:
                print(f"❌ Generation failed: {gen_response.text}")
                return None

            # Get the "Order Number" (cache_key)
            cache_key = gen_response.json().get("cache_key")
            print(f"✅ Order confirmed! Cache Key: {cache_key}")

            # 2. Download the Data (The "Pickup")
            # Small delay to ensure the server finished saving the file
            time.sleep(2) 
            
            print(f"💾 Downloading {file_format} file...")
            download_url = f"{self.base_url}/api/download/{file_format}"
            
            download_response = requests.post(download_url, json={"cache_key": cache_key})

            if download_response.status_code == 200:
                filename = f"transactions_{cache_key}.{file_format}"
                file_path = os.path.join(output_dir, filename)
                
                with open(file_path, "wb") as f:
                    f.write(download_response.content)
                    
                print(f"🎉 Success! Data saved to: {file_path}")
                return file_path
            else:
                print(f"❌ Download failed: {download_response.status_code}")
                return None
                
        except requests.exceptions.ConnectionError:
            print(f"❌ Connection Status: Member 1 Server ({self.base_url}) is NOT reachable.")
            print("   Please start the Member 1 server first!")
            return None
        except Exception as e:
            print(f"❌ An error occurred: {e}")
            return None
