import subprocess
import threading
import queue
import time
import os
import re
from pathlib import Path

class TTSEngine:
    def __init__(self, config_manager):
        self.config = config_manager
        self.piper_path = Path("tts/piper_binary/piper").resolve()
        
        # Determine voice model - search in known directories
        model_name = self.config.get_nested('tts', 'voice_model')
        voice_dirs = [
            Path("tts/jarvis_voices"),
            Path("tts/alt_male_voice")
        ]
        
        self.voice_model = None
        for vdir in voice_dirs:
            candidate = (vdir / model_name).resolve()
            if candidate.exists():
                self.voice_model = candidate
                break
        
        if not self.voice_model:
            # Fallback logic if specific model not found
            print(f"TTS Warning: Requested model '{model_name}' not found. Searching for any .onnx fallback...")
            for vdir in voice_dirs:
                candidates = list(vdir.glob("*.onnx"))
                if candidates:
                    self.voice_model = candidates[0]
                    print(f"TTS Warning: Falling back to {self.voice_model.name}")
                    break
        
        if not self.voice_model:
             print("TTS Error: No voice models found in any directory.")

        self.input_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.piper_process = None
        self.aplay_process = None
        
        # Sentence Buffering
        self.sentence_buffer = ""
        self.split_pattern = re.compile(r'([.?!]+(?:\s|$))')
        
        # Start persistent processes
        self._start_piper()
        
        # Processing Thread
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()

    def _start_piper(self):
        """Start Piper as a persistent process reading from stdin and writing to stdout."""
        speed = self.config.get_nested('tts', 'speed') or 1.0
        volume = self.config.get_nested('tts', 'volume') or 1.0
        
        # Piper command
        cmd_piper = [
            str(self.piper_path),
            "--model", str(self.voice_model),
            "--output_raw",
            "--length_scale", str(1.0 / speed)
        ]
        
        # Add speaker ID for multi-speaker models (like emotional)
        if "emotional" in str(self.voice_model):
            cmd_piper.extend(["--speaker", "0"]) # Default to speaker 0 (Neutral/Amused usually)
        
        # FFmpeg for volume: reads raw s16le, outputs raw s16le
        # We use -af volume={volume}
        cmd_ffmpeg = [
            "ffmpeg", "-y",
            "-f", "s16le", "-ar", "22050", "-ac", "1",
            "-i", "pipe:0",
            "-af", f"volume={volume}",
            "-f", "s16le", "-ar", "22050", "-ac", "1",
            "pipe:1"
        ]

        # Aplay command
        cmd_aplay = ["aplay", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-c", "1"]
        
        try:
            self.piper_process = subprocess.Popen(
                cmd_piper,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=None, 
                bufsize=0 
            )
            
            # Pipe Piper -> FFmpeg
            self.ffmpeg_process = subprocess.Popen(
                cmd_ffmpeg,
                stdin=self.piper_process.stdout,
                stdout=subprocess.PIPE,
                stderr=None,
                bufsize=0
            )

            # Pipe FFmpeg -> Aplay
            self.aplay_process = subprocess.Popen(
                cmd_aplay,
                stdin=self.ffmpeg_process.stdout,
                stdout=subprocess.DEVNULL,
                stderr=None,
                bufsize=0
            ) 
            
            print(f"TTS Pipeline started: Piper({self.piper_process.pid}) -> FFmpeg({self.ffmpeg_process.pid}) -> Aplay({self.aplay_process.pid})") 
            
        except Exception as e:
            print(f"Error starting TTS pipeline: {e}")

    def speak(self, text):
        """Add text to the buffer. Text is chunked and streamed."""
        if not text or not self.config.get_nested('tts', 'enabled'):
            return
            
        self.input_queue.put(text)

    def _processing_loop(self):
        while not self.stop_event.is_set():
            try:
                chunk = self.input_queue.get(timeout=0.1)
                
                # Append to buffer
                self.sentence_buffer += chunk
                
                # Check for sentence boundaries
                parts = self.split_pattern.split(self.sentence_buffer)
                
                # If we have complete sentences (pairs of text+delimiter), send them
                while len(parts) > 2: # Keep at least one potential partial chunk at end
                    text = parts.pop(0)
                    delim = parts.pop(0)
                    sentence = (text + delim).strip()
                    if sentence:
                        self._stream_text(sentence)
                
                # Reassemble remaining buffer
                self.sentence_buffer = "".join(parts)
                
            except queue.Empty:
                # If queue is empty for a bit and we have a lingering buffer, flush it
                # (Logic: if > 500ms idle, flush?)
                # For now, simplistic flush if end of interaction signal? 
                continue

    def flush(self):
        """Force flush remaining buffer."""
        if self.sentence_buffer.strip():
            self._stream_text(self.sentence_buffer)
            self.sentence_buffer = ""

    def _stream_text(self, text):
        if self.piper_process and self.piper_process.poll() is None:
            try:
                # Send text to Piper
                # IMPORTANT: Piper expects one line per input usually, or JSON
                # Plain text followed by newline triggers synthesis
                clean_text = text.replace('\n', ' ') + '\n'
                self.piper_process.stdin.write(clean_text.encode('utf-8'))
                self.piper_process.stdin.flush()
            except Exception as e:
                print(f"TTS Stream Error: {e}")
                self._restart_pipeline()

    def _restart_pipeline(self):
        self.stop()
        self._start_piper()

    def stop(self):
        """Immediate stop."""
        self.sentence_buffer = ""
        with self.input_queue.mutex:
            self.input_queue.queue.clear()
            
        # Terminate in reverse order of pipeline
        if self.aplay_process:
            self.aplay_process.terminate()
            self.aplay_process = None
            
        if hasattr(self, 'ffmpeg_process') and self.ffmpeg_process:
            self.ffmpeg_process.terminate()
            self.ffmpeg_process = None

        if self.piper_process:
            self.piper_process.terminate()
            self.piper_process = None
            
        # Re-init for next use? Or leave dead?
        # Better to re-start on next speak call if needed, 
        # but _start_piper() is better called implicitly or explicitly.
        # For now, we just kill. The processing loop will fail writing and try reset?
        # Actually _restart_pipeline handles it.
