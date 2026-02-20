# SimpleChat / Charles Interface - Release Notes

## Version 0.0.1 (Holocron Initial Release)
**Date:** 2026-02-14

### Core Features
- **Identity**: "Charles" AI persona with visual branding.
- **RAG Integration**: Connects to `Ancient_Holocron` API via `/search`.
- **RAG Triggers**: Selective lookup based on Keywords (Notes, Python, NIST, etc.).
- **TTS**: Parallel streaming with "Jarvis" voice (sentence-buffered).
- **Volume Control**: FFmpeg-based audio scaling.

### User Interface
- **Theme**: Dark Sci-Fi "Ancient Holocron" aesthetic (Neon Green/Blue/Gold).
- **Controls**: Speed and Volume sliders, Stop button (immediate halt).
- **Visuals**: Rotating Holocron asset.

### Technical
- **Engine**: Ollama (`llama3.2:1b`) with subprocess management.
- **Flow**: User Input -> Trigger Check -> RAG Search -> LLM Generation -> TTS/Text Output.
