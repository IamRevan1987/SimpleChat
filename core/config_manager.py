import json
import os
from pathlib import Path

CONFIG_PATH = Path("config/settings.json")

class ConfigManager:
    def __init__(self):
        self.config = self.load_config()

    def load_config(self):
        if not CONFIG_PATH.exists():
            return self.create_default_config()
        
        try:
            with open(CONFIG_PATH, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            print("Error decoding settings.json, reverting to defaults.")
            return self.create_default_config()

    def create_default_config(self):
        # This should match the content of the file we just created, 
        # but in dictionary form for fallback.
        default_config = {
            "app_name": "SimpleChat",
            "version": "1.0.0",
            "theme": "holocron_dark",
            "tts": {
                "enabled": True,
                "speed": 1.0,
                "volume": 1.0,
                "voice_model": "jenny.onnx"
            },
            "llm": {
                "model": "llama3.2:1b",
                "temperature": 0.2,
                "context_window": 4096,
                "system_prompt": "You are SimpleCore, a helpful AI assistant. You are running in a local environment. Keep your answers concise and helpful."
            },
            "memory": {
                "max_history": 20,
                "recursive_summary_trigger": 10
            },
            "rag": {
                "enabled": True,
                "api_url": "http://localhost:8001"
            }
        }
        self.save_config(default_config)
        return default_config

    def save_config(self, config=None):
        if config:
            self.config = config
        
        # Ensure directory exists
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        
        with open(CONFIG_PATH, 'w') as f:
            json.dump(self.config, f, indent=4)

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value
        self.save_config()

    def get_nested(self, *keys, default=None):
        """Retrieve a value from nested dictionaries."""
        val = self.config
        for key in keys:
            if isinstance(val, dict):
                val = val.get(key, default)
            else:
                return default
        return val

    def set_nested(self, value, *keys):
        """Set a value in nested dictionaries."""
        ref = self.config
        for key in keys[:-1]:
            ref = ref.setdefault(key, {})
        ref[keys[-1]] = value
        self.save_config()

# Global instance
config_manager = ConfigManager()
