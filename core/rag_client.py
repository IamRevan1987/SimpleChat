import requests
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class RAGClient:
    def __init__(self, api_url):
        self.api_url = api_url.rstrip('/')

    def check_health(self):
        try:
            response = requests.get(f"{self.api_url}/health", timeout=2)
            return response.status_code == 200
        except requests.RequestException:
            return False

    def get_tree_structure(self):
        """Fetch the full tree skeleton (titles only)."""
        try:
            response = requests.get(f"{self.api_url}/tree", timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logging.error(f"Failed to fetch tree: {e}")
            return None

    def search_nodes(self, query, limit=5):
        """Basic keyword search on the server to get candidate nodes."""
        try:
            payload = {"query": query, "limit": limit}
            response = requests.post(f"{self.api_url}/search", json=payload, timeout=5)
            response.raise_for_status()
            return response.json().get('results', [])
        except requests.RequestException as e:
            logging.error(f"Search failed: {e}")
            return []

    def get_node_content(self, node_id):
        """Fetch full content for a specific node."""
        try:
            payload = {"node_id": node_id}
            response = requests.post(f"{self.api_url}/node", json=payload, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logging.error(f"Failed to fetch node {node_id}: {e}")
            return None

    def ask_librarian(self, query):
        """
        Send a query to the Holonet Librarian (Ministral-3b).
        Returns the answer text.
        """
        try:
            payload = {"query": query, "context_limit": 3}
            # Search + Generate might take longer, increase timeout
            response = requests.post(f"{self.api_url}/ask", json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data.get("answer", "No answer returned.")
        except requests.RequestException as e:
            logging.error(f"Librarian query failed: {e}")
            return f"Error consulting Librarian: {e}"
