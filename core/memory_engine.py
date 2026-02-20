import json
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

MEMORY_FILE = Path("memories/recursive_log.json")

class MemoryEngine:
    def __init__(self, max_history=20):
        self.max_history = max_history
        self.current_context = []
        self.recursive_summary = ""
        self.load_memory()

    def load_memory(self):
        if not MEMORY_FILE.exists():
            return

        try:
            with open(MEMORY_FILE, 'r') as f:
                data = json.load(f)
                self.current_context = data.get("context", [])
                self.recursive_summary = data.get("summary", "")
        except json.JSONDecodeError:
            logging.error("Failed to decode memory file.")

    def save_memory(self):
        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "context": self.current_context,
            "summary": self.recursive_summary
        }
        with open(MEMORY_FILE, 'w') as f:
            json.dump(data, f, indent=4)

    def add_interaction(self, user_text, ai_text):
        self.current_context.append({"role": "user", "content": user_text})
        self.current_context.append({"role": "assistant", "content": ai_text})
        
        # Simple truncation for now (TODO: Implement actual summarization with LLM)
        if len(self.current_context) > self.max_history:
             # Basic rolling window: remove oldest pair
             # In a real recursive system, we'd summarize these into self.recursive_summary
            self.current_context = self.current_context[-self.max_history:]
        
        self.save_memory()

    def get_full_context(self):
        # Format for Llama 3 prompt construction
        # We inject the recursive summary as a system note or initial context
        messages = []
        if self.recursive_summary:
            messages.append({"role": "system", "content": f"Previous conversation summary: {self.recursive_summary}"})
        
        messages.extend(self.current_context)
        return messages

    def clear_memory(self):
        self.current_context = []
        self.recursive_summary = ""
        self.save_memory()
        logging.info("Memory cleared.")

