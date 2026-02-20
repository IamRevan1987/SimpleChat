#!/bin/bash

# Ensure we are in the script's directory
cd "$(dirname "$0")"

# Activate environment if it exists (standard convention)
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Check if Ollama is running, if not, try to start it? 
# Requirement says "Ensure Ollama service active". 
# Usually it's a system service. checking `systemctl status ollama` might require sudo.
# We'll assume the user has it or we can check via `pgrep`.
if ! pgrep -x "ollama" > /dev/null; then
    echo "Ollama is not running. Attempting to start..."
    ollama serve &
    OLLAMA_PID=$!
    sleep 5
fi

# Launch Application
python3 main.py

# Cleanup on exit
# Requirement: "Trap exit to run ollama stop llama3.2:1b"
# Actually the app window close event does this, but good to have backup.
# But `ollama stop` stops the *model*, not the service.
ollama stop llama3.2:1b

echo "SimpleChat terminated."
