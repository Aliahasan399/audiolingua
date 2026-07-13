---
title: AudioLingua
emoji: 🎙️
colorFrom: purple
colorTo: indigo
sdk: docker
pinned: false
app_port: 7860
---

# AudioLingua

AI-Powered Audio Translation & Voice Studio

## Features
- **Translate** — Audio translation with Whisper + NLLB
- **Text to Speech** — Natural TTS with Edge-TTS + XTTS-v2
- **Voice Clone** — Clone voices with XTTS-v2 (session-isolated)
- **Emotion Curve** — Fine-grained emotion control per segment
- **Podcast Studio** — AI-generated podcast scripts via NVIDIA NIM
- **Voice Dialogue** — Multi-turn voice conversations
- **Video Dubbing** — Dub videos into other languages
- **Emotion STT** — Speech-to-text with emotion detection
- **Audio Face Swap** — Swap voice characteristics between audio files

## Tech Stack
- **Backend:** FastAPI (Python)
- **TTS:** Edge-TTS + Coqui XTTS-v2
- **STT:** faster-whisper
- **Translation:** googletrans + NLLB
- **AI Scripts:** NVIDIA NIM (qwen/qwen3-next-80b-a3b-instruct)
- **Frontend:** HTML/CSS/JS (dark theme, glassmorphism)
