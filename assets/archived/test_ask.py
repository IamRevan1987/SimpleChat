import requests
import json
import sys

API_URL = "http://127.0.0.1:8001"

def test_ask():
    print(f"Testing Intelligent Librarian at {API_URL}...")
    
    # 1. Health & Status
    try:
        resp = requests.get(f"{API_URL}/health")
        print(f"Health: {resp.status_code}")
        print(f"Status: {json.dumps(resp.json(), indent=2)}")
    except Exception as e:
        print(f"Health Check Failed: {e}")
        return

    # 2. Ask Question
    query = "What information do you have about Python?"
    print(f"\nAsking Librarian: '{query}'")
    
    try:
        payload = {"query": query, "context_limit": 2}
        resp = requests.post(f"{API_URL}/ask", json=payload, timeout=60)
        
        if resp.status_code == 200:
            data = resp.json()
            print("\n--- Librarian Answer ---")
            print(data.get("answer"))
            print("\n--- Sources ---")
            print(data.get("sources"))
        else:
            print(f"Error {resp.status_code}: {resp.text}")
            
    except Exception as e:
        print(f"Ask Request Failed: {e}")

if __name__ == "__main__":
    test_ask()
