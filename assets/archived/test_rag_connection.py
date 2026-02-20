import requests
import sys

def test_rag_connection():
    api_url = "http://localhost:8000"
    print(f"Testing connection to Holonet API at {api_url}...")
    
    try:
        # Check health
        print("Checking /health endpoint...")
        response = requests.get(f"{api_url}/health", timeout=2)
        if response.status_code == 200:
            print("Health check PASSED.")
            print(f"Response: {response.json()}")
        else:
            print(f"Health check FAILED. Status: {response.status_code}")
            return False

        # Check query
        print("\nChecking /query endpoint...")
        payload = {
            "query": "test query",
            "include_reasoning": False,
            "max_nodes": 1
        }
        response = requests.post(f"{api_url}/query", json=payload, timeout=5)
        if response.status_code == 200:
            print("Query check PASSED.")
            print(f"Response: {response.json()}")
            return True
        else:
            print(f"Query check FAILED. Status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.RequestException as e:
        print(f"Connection Error: {e}")
        return False

if __name__ == "__main__":
    success = test_rag_connection()
    sys.exit(0 if success else 1)
