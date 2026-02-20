import sys
import os
sys.path.append(os.getcwd())

from core.rag_client import RAGClient
from core.config_manager import config_manager

def verify_tree_retrieval():
    print("Connecting to Holonet API...")
    api_url = config_manager.get_nested('rag', 'api_url')
    client = RAGClient(api_url)
    
    print(f"Fetching Tree Structure from {api_url}...")
    try:
        tree = client.get_tree_structure()
        if tree:
            print("✔ Tree Retrieved Successfully")
            # print(tree) # Debug full tree
            
            # Simulate what LLMEngine does
            def format_node(node, depth=0):
                text = f"{'  ' * depth}- {node.get('title', 'Untitled')}\n"
                for child in node.get('nodes', []):
                    text += format_node(child, depth + 1)
                return text

            formatted = format_node(tree)
            print(f"--- Formatted Preview (First 200 chars) ---\n{formatted[:200]}...")
            print(f"Total formatted length: {len(formatted)} chars")
        else:
            print("✗ Tree retrieval returned None")
    except Exception as e:
        print(f"✗ Exception: {e}")

if __name__ == "__main__":
    verify_tree_retrieval()
