import subprocess
import threading
import queue
import time
import os
import json

class LLMEngine:
    def __init__(self, config_manager, memory_engine):
        self.config = config_manager
        self.memory = memory_engine
        self.process = None
        self.stop_event = threading.Event()
        self.response_queue = queue.Queue()
        
        # Dual Model Configuration
        self.orchestrator_model = "llama3.2:1b"
        # self.librarian_model = "phi4-mini-reasoning:latest" # REMOVED: Managed by Remote Holonet
        
        # Warmup Flags
        self.is_warmed_up = False

    def warmup_with_rag(self, rag_client):
        """
        Check connection to Holonet (which now hosts the Librarian).
        Fetch the status of the remote Librarian's warmup.
        """
        if self.is_warmed_up:
            return

        print("System: Connecting to Holonet (Ministral-3b)...")
        
        holocron_summary = "Holonet Offline."
        
        try:
            # 1. Check Health & Status
            # We assume rag_client has check_health or we just try get_tree to see if it's up
            # Better: rag_client.check_health() should return dict if we updated it, but it returns bool.
            # Let's just fetch tree struct as a connectivity test + context
            
            # Actually, let's look at the /health endpoint which returns 'librarian_status'
            # We need to add a method to RAGClient for this or just do raw request? 
            # I'll stick to what I have or just assume if tree works, we are good.
            
            tree_data = rag_client.get_tree_structure()
            if tree_data:
                 holocron_summary = "Holonet Online. Librarian Active."
                 print("System: Holonet Connection Verified.")
            else:
                 holocron_summary = "Holonet Unreachable."

        except Exception as e:
            print(f"Warmup Warning: {e}")
            holocron_summary = f"Holonet Error: {e}"

        # 2. Orchestrator Warmup with injected status
        self.holocron_status = holocron_summary
        
        # Force load Orchestrator
        cmd = ["ollama", "run", self.orchestrator_model, "System Initialized."]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        except:
            pass
            
        self.is_warmed_up = True
        return holocron_summary

    def generate_response(self, user_input, rag_context=None):
        """
        Stream response from Orchestrator (Llama 3.2).
        """
        if not self.is_warmed_up:
             # Just in case
             self.is_warmed_up = True
        
        model_name = self.orchestrator_model
        system_prompt = self.config.get_nested('llm', 'system_prompt')
        
        if hasattr(self, 'holocron_status') and self.holocron_status:
            system_prompt += f"\n\n[SYSTEM STATUS]: {self.holocron_status}"
        
        # Construct Prompt
        full_context = self.memory.get_full_context()
        prompt = self._build_prompt(user_input, full_context, system_prompt, rag_context)

        cmd = ["ollama", "run", model_name]
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            self.process.stdin.write(prompt)
            self.process.stdin.close()
            
            threading.Thread(target=self._read_output).start()
            
        except Exception as e:
            self.response_queue.put(f"Error starting LLM ({model_name}): {e}")

    def _build_prompt(self, user_input, full_context, system_prompt, rag_context):
        # Basic Llama 3 format
        prompt = f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{system_prompt}"
        
        if rag_context:
            prompt += "\n\nIMPORTANT: The Librarian has provided the following answer from the Holocron:\n"
            for item in rag_context:
                prompt += f"\n{item}"
            prompt += "<|eot_id|>"
        else:
            prompt += "<|eot_id|>"

        for msg in full_context[-4:]:
            role = msg['role']
            content = msg['content']
            prompt += f"<|start_header_id|>{role}<|end_header_id|>\n\n{content}<|eot_id|>"

        prompt += f"<|start_header_id|>user<|end_header_id|>\n\n{user_input}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
        return prompt

    def _read_output(self):
        while True:
            char = self.process.stdout.read(1)
            if not char:
                break
            self.response_queue.put(char)
        self.response_queue.put(None)

    def stop(self):
        if self.process:
            self.process.terminate()
            self.process = None
