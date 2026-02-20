import sys
import os
sys.path.append(os.getcwd())

from core.rag_client import RAGClient
from core.model_router import ModelRouter
from core.config_manager import config_manager

def test_rag_connection():
    print("Testing RAG Client...")
    api_url = config_manager.get_nested('rag', 'api_url')
    print(f"API URL: {api_url}")
    client = RAGClient(api_url)
    
    if client.check_health():
        print("✔ RAG API is HEALTHY")
    else:
        print("✗ RAG API is UNREACHABLE")
        return False
        
    print("Testing Search...")
    results = client.search_nodes("python", limit=1)
    if results:
        print(f"✔ Search returned {len(results)} results.")
        # print(results)
    else:
        print("⚠ Search returned no results (might be empty DB or error)")
        
    return True

def test_router():
    print("\nTesting Model Router...")
    router = ModelRouter()
    
    cases = [
        ("Hello there", "GENERAL"),
        ("What is the Holocron?", "RAG"),
        ("Tell me about NIST SP 800-61", "RAG"),
        ("Write some Python code", "RAG"), 
        ("How are you?", "GENERAL")
    ]
    
    for text, expected in cases:
        result = router.classify(text)
        status = "✔" if result == expected else f"✗ (Expected {expected}, got {result})"
        print(f"{status} Input: '{text}' -> {result}")

if __name__ == "__main__":
    test_router()
    test_rag_connection()
