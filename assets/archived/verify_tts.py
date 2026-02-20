import sys
import os
import time
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

from core.config_manager import config_manager
from core.tts_engine import TTSEngine

def test_tts():
    print("Initializing TTS Engine...")
    try:
        tts = TTSEngine(config_manager)
        
        print(f"Voice Model: {tts.voice_model}")
        print(f"Piper Binary: {tts.piper_path}")
        
        if not tts.piper_path.exists():
            print("ERROR: Piper binary not found!")
            return
            
        if not tts.voice_model.exists():
            print("ERROR: Voice model not found!")
            return

        text = "Hello Revan. This is a test of the vocal core."
        print(f"Speaking: '{text}'")
        tts.speak(text)
        
        # Give it time to process and play
        time.sleep(5)
        
        print("Test Complete.")
        tts.stop()
        
    except Exception as e:
        print(f"Exception during TTS test: {e}")

if __name__ == "__main__":
    test_tts()
