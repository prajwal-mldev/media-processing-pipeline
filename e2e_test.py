import time
import requests
import sys
import os

BASE_URL = "http://localhost:8000/api/v1"

def run_e2e():
    print("Starting E2E Upload and Queue flow test")
    
    # 1. Provide an image
    dummy_image_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 50
    files = {"file": ("e2e_test.png", dummy_image_data, "image/png")}
    
    # 2. Upload
    try:
        response = requests.post(f"{BASE_URL}/images/upload", files=files)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        print("ERROR: FastAPI server does not appear to be running on localhost:8000.")
        print("Please ensure docker-compose up -d is running and API is available.")
        sys.exit(1)
        
    data = response.json()
    image_id = data.get("image_id")
    status = data.get("status")
    
    print(f"Uploaded successfully. Job ID: {image_id}, Initial Status: {status}")
    
    # 3. Poll for status change
    max_retries = 20
    for i in range(max_retries):
        resp = requests.get(f"{BASE_URL}/images/{image_id}/status")
        resp_data = resp.json()
        current_status = resp_data.get("status")
        print(f"Poll {i+1}: Status is {current_status}")
        
        if current_status == "completed":
            print("\nE2E Pipeline Test PASSED! 🚀")
            sys.exit(0)
        elif current_status == "failed":
            print("\nE2E Pipeline Test FAILED at worker level. ❌")
            sys.exit(2)
            
        time.sleep(2)
        
    print("\nE2E Pipeline Test TIMEOUT. Task never completed. ❌")
    sys.exit(3)

if __name__ == "__main__":
    run_e2e()
