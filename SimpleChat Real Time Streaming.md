# Doris Real-Time Streaming Refactor Plan

## Objective

Achieve near-instant perceived responses (\<500ms) by implementing full
token-level streaming across text display and TTS playback while
maintaining CPU stability and dual-model orchestration.

------------------------------------------------------------------------

# 1. Target Architecture Overview

## Current Limitation

-   LLM blocks until full completion.
-   UI displays full message only after inference.
-   TTS begins only after full response.
-   Global LLM/TTS lock prevents overlap.

## Refactored Streaming Pipeline

LLM Token Stream → Immediate UI Display → Sentence Buffer → Persistent
Piper Stream → Audio Playback (Callback-Driven)

------------------------------------------------------------------------

# 2. Dual-Model Orchestration

## Overseer Model (Always Warm)

Model: llama3.2:1b\
Responsibilities: - Routing - Context compression - Conversational
flow - Token streaming generation

## Heavy Model (Lazy Load)

Model: 4B qwen2.5:4b or ministral-3:3b)\
Responsibilities: - Multi-step reasoning - Deep technical answers - RAG
answer polishing + local recursive memory between sessions.

## ModelRouter Design

class ModelRouter: def route(text): if rag_trigger(text): return "rag"
if complexity_score(text) \> threshold: return "heavy" return "overseer"

Complexity scoring may be performed by llama3.2:1b classification.

------------------------------------------------------------------------

# 3. True Token Streaming Implementation

## Replace invoke() with stream()

Old: reply = self.llm.invoke(history)

New: for token in self.llm.stream(history): yield token

## Worker Thread Update

Instead of emitting full reply: done.emit(reply)

Emit tokens: token.emit(token)

UI appends tokens live.

------------------------------------------------------------------------

# 4. Sentence-Level TTS Streaming

## Sentence Buffer Logic

buffer = "" terminals = re.compile(r'\[.?!\]+')

for token in token_stream: buffer += token match =
terminals.search(buffer) if match: sentence = buffer\[:match.end()\]
send_to_tts(sentence) buffer = buffer\[match.end():\]

------------------------------------------------------------------------

# 5. Persistent Piper Process

Problem: Spawning Piper per chunk adds 80--120ms latency.

Solution: - Launch Piper once at boot - Keep stdin open - Stream
sentences continuously

Pseudo-structure:

self.piper = subprocess.Popen(..., stdin=PIPE, stdout=PIPE)

def stream_sentence(text): self.piper.stdin.write(text.encode())
self.piper.stdin.flush()

------------------------------------------------------------------------

# 6. Remove Global LLM/TTS Lock

Current: LLM and TTS cannot overlap.

Refactor: - Lock only per LLM inference - Lock only per TTS write - CPU
limits enforce contention control

Recommended thread caps: OMP_NUM_THREADS=6 MKL_NUM_THREADS=6
torch.set_num_threads(6)

Reserve 2 cores for UI + audio.

------------------------------------------------------------------------

# 7. Replace 50ms Pump Timer

Current: Polling-based audio pumping causes jitter.

Refactor: - Implement ring buffer - Use QAudioSink callback-driven
writing - Feed bytes only when requested

------------------------------------------------------------------------

# 8. Adaptive Chunking Strategy

Replace fixed \~80-char chunks with semantic splitting:

re.split(r'(?\<=\[.!?\])`\s`{=tex}+\|(?\<=,)`\s`{=tex}+(?=\[A-Z\])',
text)

Chunk targets: - Greeting: Full sentence - Technical: 12--18 words -
Lists: Per bullet - Emotional tone: Smaller chunks

------------------------------------------------------------------------

# 9. Context Optimization

Instead of loading raw N turns:

1.  Keep last 6 raw turns.
2.  Summarize older history using llama3.2:1b.
3.  Store summary as system message.

Reduces token usage and improves latency.

------------------------------------------------------------------------

# 10. Startup Warm Sequence

At boot:

1.  Load llama3.2:1b
2.  Pre-warm Piper with silent synthesis and a greeting
3.  Load RAG triggers from JSON
4.  Initialize ModelRouter

------------------------------------------------------------------------

# 11. Expected Gains

First-token latency: -35% Speech smoothness: Major improvement CPU
spikes: Reduced VRAM stability: Improved Perceived intelligence:
Significant

------------------------------------------------------------------------

# End State

User presses Enter: \~200--400ms → text appears \~400--600ms → speech
begins Speech overlaps ongoing generation

Doris transitions from reactive to truly conversational.
