# Interface Communication System

This document outlines the architecture of the **Holocron Archive's** communication interface, specifically focusing on the Text-To-Speech (TTS) pipeline and the role of the primary AI model involved in orchestration.

## TTS Architecture & Data Path

The speed of the voice response is achieved through a streaming data path that processes text in "chunks" rather than waiting for the full response to be generated.

### The Conversion Pipeline

1.  **Generation (LLM)**: The AI model (Llama, Ministral, etc.) generates text token by token.
2.  **Bridge (UIBridge)**: The `UIBridge` captures these tokens immediately and yields them to the TTS Service.
3.  **Buffering (TTSService)**: The service accumulates tokens until a complete sentence is formed.
4.  **Synthesis (Piper)**: The sentence is sent to the `piper` neural TTS engine, which generates raw audio data.
5.  **Playback (Aplay)**: The raw audio is piped directly to `aplay` for immediate output to the speakers.

```mermaid
graph LR
    A[LLM Generation] -->|Tokens| B(UI Bridge)
    B -->|Text Chunks| C{TTS Service Buffer}
    C -->|Full Sentence| D[Piper Process]
    D -->|Raw Audio Stream| E[Aplay]
    E -->|Sound| F((Speakers))
```

### Chunking for Speed

To ensure the user doesn't wait for a long paragraph to finish generating before hearing audio, the system uses **Sentence-Level Chunking**.

**Code Logic (`tts_service.py`):**
The system uses regular expressions to detect sentence terminators (`.`, `?`, `!`, `\n`).

```python
# Simplified Logic Representation
buffer = ""
terminals = re.compile(r'[.?!]+')

for chunk in text_iterator:
    buffer += chunk
    
    # Check if we have reached the end of a sentence
    match = terminals.search(buffer)
    if match:
        # Extract the complete sentence
        sentence = buffer[:match.end()]
        
        # Send ONLY this sentence to Piper immediately
        piper_process.stdin.write(sentence)
        
        # Keep the remainder for the next sentence
        buffer = buffer[match.end():]
```

This ensures that as soon as the AI finishes a thought, the voice begins speaking, creating a fluid, conversational experience.

## The Role of Llama 3.2:1b

**Llama 3.2:1b** serves as the **"Overseer"** and default intelligence of the system.

### Why Llama 3.2:1b?
-   **Speed**: It is a lightweight (1 billion parameter) model effectively optimized for speed.
-   **Low Overhead**: It consumes minimal VRAM, allowing it to remain loaded in memory alongside other system processes.
-   **Responsiveness**: Because it is always "warm" (loaded), it can respond to general queries instantly without the loading time associated with larger models.

### Operational Workflow
When the app starts, `llama3.2:1b` is loaded by default.

1.  **Router Oversight**: 
    While the system currently uses high-speed keyword analysis for routing (e.g., detecting "vision" or "translation" intent), Llama 3.2:1b stands ready to handle any request that falls through these specific filters. It maintains the conversational context.

2.  **Task Delegation**:
    -   **General Chat**: Llama 3.2:1b handles it directly.
    -   **Vision Tasks**: If the user asks to "analyze this image", the system allows `ministral-3:3b` to take over temporarily.
    -   **Translation**: Complex translation tasks are handed off to `llama3.1`.

Once a specialized task is complete, the system reverts to the lightweight overseer state, ensuring the interface remains snappy and responsive.
