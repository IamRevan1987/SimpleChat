# Charles Interface (SimpleChat v0.1.0)

Charles Interface is a privacy-first, fully local AI assistant designed to converse, remember context, and access an external knowledge graph (the "Holonet"). It is built with a PySide6 GUI and uses advanced real-time Text-to-Speech (TTS) streaming.

## Features

- **Local Intelligence (LLM)**: Powered by local inference (e.g., Ollama running `llama3.2:1b`), ensuring complete privacy of your interactions.
- **RAG Integration (Holonet)**: Seamlessly connects to a companion backend service ("The Librarian" running on Holonet, port 8000) to retrieve facts from your personal notes and document collections.
- **Smart Memory Management**: Maintains a customizable rolling chat history and generates recursive summaries when the context window reaches its limit, ensuring the AI never forgets the core context of long conversations.
- **Holocron Dark Theme UX**: A cohesive, immersive PyQt-based GUI featuring a stylized chat interface and dedicated right-hand control panel for real-time visualization and parameter tuning.
- **Next-Gen VocalCore (TTS)**: A meticulously engineered, highly responsive Text-to-Speech engine capable of streaming audio as the LLM generates tokens.

## VocalCore: The Active TTS Build

The TTS system, internally dubbed **VocalCore**, is designed for absolute minimal latency while maintaining high-fidelity output. It operates as a persistent, multi-stage Linux streaming pipeline managed seamlessly by Python.

### Architecture
- **Engine**: **Piper TTS** (Vits-based neural synthesis) using ONNX models.
- **Current Voice**: `en_US-lessac-high.onnx` (High-quality US English female voice). It supports multi-speaker models and dynamically passes speaker IDs (like for Thorsten Emotional).
- **Audio Pipeline**:
  1.  **Piper Subprocess**: A persistent shell process that reads incoming text from `stdin` and outputs raw synthetic audio (`s16le` format) to `stdout`.
  2.  **FFmpeg Filter Subprocess**: Catches Piper's raw stream and applies real-time, hardware-agnostic digital volume scaling (`-af volume=v`).
  3.  **Aplay Subprocess**: The terminal player responsible for piping the final processed buffer directly to the system's soundcard (`22050 Hz`, Mono, `S16_LE`).

### TTS Features
- **Streaming Chunker**: Uses a regex-based `split_pattern` to detect sentence boundaries from the LLM stream. It queues and synthesizes text line-by-line while the LLM is still typing, eliminating the "wait for full answer" delay.
- **Precision Speed Control**: A slider mapped to discrete, human-friendly increments (`0.5x, 0.75x, 1.0x, 1.25x, 1.5x, 1.75x, 2.0x, 2.5x`) dynamically injected into Piper's `--length_scale`.
- **Absolute Volume Control**: A `0-100%` slider that adjusts the `ffmpeg` amplification.
- **Live Updates**: Any changes made via the GUI sliders instantly rebuild the audio pipeline so the very next spoken phrase reflects the updated parameters.

## How It's Used

### Prerequisites
- Linux OS with `aplay` (ALSA), `ffmpeg`, and `piper` installed on the system PATH.
- `uvicorn`/Python backend for the Holonet RAG service (expected on `127.0.0.1:8000`).
- Local LLM runner (like Ollama).

### Launching the Application
Do not execute `main.py` directly; instead, use the unified boot script from the project root:

```bash
./chat.sh
```

**The `chat.sh` Script Will:**
1. Check process requirements and start necessary local LLM services (e.g., booting up the Ollama model).
2. Launch the `PySide6` interface (`main.py`).
3. Connect the TTS pipeline (VocalCore).

### Interacting
1.  **Warmup**: Upon launch, the engine pings Holonet to ensure RAG connectivity and synthesizes a localized greeting via TTS.
2.  **Chat**: Type in the bottom command bar. Charles will respond, and if appropriate, query Holonet to augment his response with your personal documents.
3.  **Controls**: Use the right-side panel to adjust VocalCore speed and volume.
4.  **Shutdown**: Use the "Exit Protocol" button to cleanly terminate the session, kill the TTS pipes, and shut down the local model.
