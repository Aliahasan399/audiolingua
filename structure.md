# 🌍 AudioLingua — Audio-to-Audio Language Converter

> **Mission:** Upload an audio file → get it back in 25+ languages.  
> **Budget:** Zero. All free, open-source, self-hosted components.  
> **Target user:** Travelers, language learners, content creators, global communicators.

---

## 1. System Architecture (High-Level)

```
┌─────────────┐     ┌─────────────────────────────────────────┐     ┌──────────────┐
│   Browser   │────▶│            FastAPI Backend              │────▶│  File System  │
│ (HTML/CSS/JS)│     │                                         │     │ (uploads +    │
│             │◀────│  ASR → Translation → TTS pipeline        │◀────│   output)     │
└─────────────┘     └─────────────────────────────────────────┘     └──────────────┘
                           │                   │
                           ▼                   ▼
                    ┌────────────┐     ┌──────────────┐
                    │ Whisper    │     │ Edge-TTS /   │
                    │ (local)    │     │ gTTS / Coqui │
                    └────────────┘     └──────────────┘
```

**Pipeline (one request):**

```
Upload .mp3/.wav
    │
    ▼
FFmpeg convert → 16 kHz mono WAV
    │
    ▼
Whisper ASR → transcript + source-language detection
    │
    ▼
Split transcript → sentence segments (with timestamps)
    │
    ▼
Translate each segment via Hugging Face NLLB / Hugging Face MarianMT
    │
    ▼
TTS each translated segment via edge-tts / gTTS / Coqui XTTS
    │
    ▼
Stitch segments → final .mp3 / .wav
    │
    ▼
Return download URL (auto-cleanup after 24 h)
```

---

## 2. Directory Tree

```
audio-lingua/
│
├── README.md                          # Project overview, setup, usage
├── structure.md                       # This file
├── requirements.txt                   # Python dependencies
├── .gitignore
├── .env.example                       # (empty — no paid keys needed)
│
├── backend/
│   ├── main.py                        # FastAPI app entry, lifespan, CORS
│   ├── config.py                      # Paths, supported formats, limits
│   │
│   ├── api/
│   │   ├── routes.py                  # POST /translate, GET /status/{id}, GET /download/{id}
│   │   └── schemas.py                 # Pydantic models (request/response)
│   │
│   ├── pipeline/
│   │   ├── orchestrator.py            # ⛓️ Coordinates the full ASR→Translate→TTS chain
│   │   ├── task_manager.py            # Background task queue + status tracking
│   │   └── progress.py                # SSE / WebSocket progress reporter
│   │
│   ├── audio/
│   │   ├── converter.py               # FFmpeg wrapper: normalize sample rate / channels
│   │   ├── segmenter.py               # Split audio by sentence boundaries
│   │   ├── stitcher.py                # Re-join TTS chunks into final file
│   │   └── formats.py                 # Supported I/O format registry
│   │
│   ├── asr/
│   │   ├── whisper_model.py           # Whisper model loader (tiny/base/small)
│   │   ├── transcribe.py              # Audio → text + timestamps
│   │   └── language_detect.py         # Auto-detect source language from audio
│   │
│   ├── translation/
│   │   ├── nllb_model.py              # Meta NLLB-200 (distilled 600M)
│   │   ├── marian_model.py            # MarianMT fallback for common pairs
│   │   ├── translator.py              # Unified translate(text, src, tgt) interface
│   │   └── languages.py               # ISO 639-1 → display name mapping (30 langs)
│   │
│   ├── tts/
│   │   ├── edge_tts_provider.py       # Microsoft Edge TTS (free, cloud, 100+ voices)
│   │   ├── gtts_provider.py           # gTTS fallback (free, simpler)
│   │   ├── xtts_provider.py           # Coqui XTTS-v2 (local, voice-cloning, 17 langs)
│   │   ├── synthesizer.py             # Unified synthesize(segments, voice, lang) interface
│   │   └── voice_map.py               # Language → recommended voice / provider
│   │
│   └── utils/
│       ├── file_handler.py            # Upload validation, temp path, cleanup cron
│       ├── cleanup.py                 # Background sweep of stale files (once/hour)
│       └── helpers.py                 # Hashing, slugify, timing decorators
│
├── frontend/
│   ├── index.html                     # SPA — upload + controls
│   ├── upload.html                    # (alternative simple page, fallback)
│   │
│   ├── css/
│   │   ├── style.css                  # Main styles (dark theme, responsive)
│   │   └── components.css             # Buttons, progress bar, player skin
│   │
│   ├── js/
│   │   ├── app.js                     # Router, state, init
│   │   ├── upload.js                  # Drag-drop, file validation, preview
│   │   ├── languages.js               # Language picker data + UI
│   │   ├── progress.js                # Poll status / SSE → progress bar
│   │   └── player.js                  # Waveform + audio playback (howler.js or native)
│   │
│   └── assets/
│       ├── icons/                     # Flag icons, mic icon, etc.
│       └── samples/                   # Demo .mp3 files for quick-test
│
├── data/
│   ├── uploads/                       # → .gitkeep (user uploads, cleaned hourly)
│   └── output/                        # → .gitkeep (converted files, cleaned hourly)
│
├── models/                            # → .gitkeep (cached HF models)
│
└── tests/
    ├── conftest.py                    # Pytest fixtures (test audio files, mock models)
    ├── test_asr.py                    # Whisper transcript accuracy
    ├── test_translation.py            # Translation round-trip sanity
    ├── test_tts.py                    # TTS output is valid audio
    ├── test_pipeline.py               # End-to-end ASR→Translate→TTS
    ├── test_api.py                    # HTTP endpoints (fastapi test client)
    └── fixtures/
        └── hello.wav                  # 2-second test audio
```

---

## 3. Technology Stack — All Free

| Layer | Component | Tool | Cost |
|-------|-----------|------|------|
| **Server** | Web framework | FastAPI (Python 3.11) | Free |
| **Server** | ASGI server | Uvicorn + Gunicorn | Free |
| **ASR** | Speech-to-text | [Whisper](https://github.com/openai/whisper) (openai/whisper-small) | Free — runs on CPU, ~2× realtime |
| **Translation** | Neural MT | [NLLB-200-distilled-600M](https://huggingface.co/facebook/nllb-200-distilled-600M) | Free — 200 languages |
| **Translation** | Fallback | [MarianMT](https://huggingface.co/Helsinki-NLP) via Hugging Face | Free |
| **TTS** | Primary | [edge-tts](https://github.com/rany2/edge-tts) | Free — no API key, 100+ voices |
| **TTS** | Fallback | [gTTS](https://github.com/pndurette/gTTS) | Free |
| **TTS** | Premium fallback | [Coqui XTTS-v2](https://github.com/coqui-ai/TTS) | Free — local, voice-cloning |
| **Audio** | Processing | FFmpeg (system package) | Free |
| **Audio** | Python wrapper | pydub, librosa | Free |
| **Frontend** | UI framework | Vanilla JS + CSS3 (no cruft) | Free |
| **Frontend** | Icons | [Flag-icons](https://github.com/lipis/flag-icons) (CSS only) | Free |
| **Storage** | Temp files | Local filesystem + cron cleanup | Free |
| **Deploy** | Self-host | Any Linux VPS (2 GB RAM minimum) | Free if you own hardware |

---

## 4. Supported Languages (30)

```
en  English         es  Spanish          fr  French
de  German          it  Italian          pt  Portuguese
ru  Russian         ja  Japanese         ko  Korean
zh  Chinese (Simp)  zh-TW Chinese (Trad) ar  Arabic
hi  Hindi           bn  Bengali          tr  Turkish
nl  Dutch           pl  Polish           sv  Swedish
da  Danish          fi  Finnish          el  Greek
he  Hebrew          th  Thai             vi  Vietnamese
id  Indonesian      ms  Malay            ro  Romanian
cs  Czech           hu  Hungarian        uk  Ukrainian
```

Each language has:
- ISO 639-1 code → NLLB FLORES code mapping
- Available edge-tts voice name (or gTTS fallback)
- Flag icon for UI

---

## 5. API Endpoints

### `POST /api/translate`
**Request:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `file` | File | Audio (.mp3, .wav, .m4a, .ogg, .flac, .webm) |
| `source_lang` | str | ISO code or `"auto"` for auto-detect |
| `target_lang` | str | ISO code (required) |
| `voice` | str | Optional voice override |

**Response (202):**
```json
{
  "task_id": "abc123",
  "status": "processing",
  "estimated_seconds": 45
}
```

### `GET /api/status/{task_id}`
**Response:**
```json
{
  "task_id": "abc123",
  "status": "processing" | "completed" | "failed",
  "progress": 0.72,
  "stage": "translating",
  "error": null
}
```

### `GET /api/download/{task_id}`
Redirects to the converted `.mp3` file.

### `WebSocket /api/ws/{task_id}`
Real-time progress stream (optional enhancement).

---

## 6. Data Flow — Deep Dive

### 6.1 Upload & Validate
```
1. User drops .mp3 (max 50 MB)
2. Frontend shows file name + duration
3. User picks target language
4. Frontend POSTs to /api/translate
5. Backend validates format, generates task_id, spawns background task
6. Returns 202 with task_id
```

### 6.2 ASR Stage (Whisper)
```
1. Load whisper model (cached after first run)
2. Convert audio to 16 kHz mono WAV via FFmpeg
3. Run whisper.transcribe(audio)
4. Extract segments[] with {start, end, text}
5. Detect source language from whisper output
6. Store transcript in task state
```

### 6.3 Translation Stage
```
1. For each segment:
     a. Detect if translation model supports this language pair
     b. Run NLLB pipeline(segment.text, src_lang=source, tgt_lang=target)
     c. Fall back to MarianMT → googletrans if NLLB unavailable
2. Store translated_segments[]
3. Update progress to 60%
```

### 6.4 TTS Stage
```
1. Pick TTS provider (edge-tts primary, gTTS fallback)
2. Pick voice for target language
3. For each translated segment:
     a. Call synthesize(text, voice, lang)
     b. Save .mp3 chunk
4. Stitch all chunks via pydub into final file
5. Update progress to 100%
```

### 6.5 Delivery & Cleanup
```
1. Move final file to data/output/{task_id}.mp3
2. Clean up data/uploads/{task_id}/
3. Set status = "completed"
4. Cron job sweeps files older than 24 h every hour
```

---

## 7. Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Whisper small** over tiny/base | Better accuracy for accented speech; still runs on CPU ~2× realtime |
| **NLLB-200 distilled 600M** over full 3.3B | 5× faster, 90% quality, fits in 2 GB RAM |
| **edge-tts as primary TTS** | Free, 100+ voices, no model download, high quality |
| **gTTS as fallback TTS** | Works when edge-tts is blocked; supports 30+ languages |
| **File-based task queue** over Celery/Redis | Zero infrastructure dependencies; start simple |
| **Vanilla JS** over React/Vue | No build step, no node_modules, instant reload |
| **SSE / polling** over WebSocket | Simpler to implement; WebSocket as future upgrade |
| **FFmpeg on system** | Most capable audio Swiss-army knife, pre-installed on Linux |
| **Cron cleanup** over in-memory scheduler | Survives restarts; system-managed |

---

## 8. File Size & Format Matrix

| Format | Codec | Input? | Output? | Max Size |
|--------|-------|--------|---------|----------|
| .mp3   | MP3   | ✅     | ✅      | 50 MB    |
| .wav   | PCM   | ✅     | ✅      | 50 MB    |
| .m4a   | AAC   | ✅     | ❌      | 50 MB    |
| .ogg   | Vorbis| ✅     | ✅      | 50 MB    |
| .flac  | FLAC  | ✅     | ❌      | 50 MB    |
| .webm  | Opus  | ✅     | ❌      | 50 MB    |

Output is always `.mp3` (universal playback, good compression).

---

## 9. Error Handling Strategy

```
┌────────────────────────────────────────────────────┐
│  try:                                               │
│    whisper_output = transcribe(audio)               │
│  except RuntimeError as e:                          │
│    if "model not loaded" in str(e):                  │
│        download_model()  # first-run auto-download  │
│        whisper_output = transcribe(audio)            │
│    else:                                             │
│        return {"status": "failed", "error": str(e)}  │
│                                                      │
│  try:                                                │
│    translated = translate(segments, target)          │
│  except Exception:                                   │
│    translated = fallback_translate(segments, target)  │
│    # fallback = MarianMT → googletrans               │
└────────────────────────────────────────────────────┘
```

Every stage has a fallback. The user never sees a 500 — worst case they get the original language transcript instead of a voice translation.

---

## 10. Performance Budget (CPU — 4-core, 8 GB RAM)

| Stage | Time (1 min audio) | Memory |
|-------|---------------------|--------|
| FFmpeg convert | < 1 s | 50 MB |
| Whisper small transcribe | ~60–90 s | ~1.5 GB |
| NLLB translate (20 segments) | ~10–20 s | ~800 MB |
| edge-tts synthesize (20 segments) | ~15–30 s | 100 MB |
| Stitch + save | < 2 s | — |
| **Total** | **~90–140 s** | **~2.5 GB peak** |

> For a language pair NLLB doesn't support, swap to MarianMT (+5 s, −400 MB) or googletrans (+2 s, −700 MB).

---

## 11. Future-Free Enhancements (v2 roadmap, no money needed)

| Feature | How (all free) |
|---------|----------------|
| **Voice cloning** | Coqui XTTS-v2 — clone speaker voice from 10 s sample |
| **Batch processing** | Upload ZIP of audio files |
| **Video input** | Extract audio track via FFmpeg, process, re-mux |
| **Subtitles export** | Export translated .srt alongside audio |
| **Speaker diarization** | pyannote-audio (free HF model) |
| **PWA offline** | Service worker + IndexedDB + on-device Whisper (ONNX) |
| **WebRTC recording** | Record directly from browser mic |

---

## 12. Getting Started (3 commands)

```bash
git clone <repo-url> && cd audio-lingua
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Install system dep: sudo apt install ffmpeg
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` → upload an audio file → pick a language → done.

> 💡 **First run** downloads Whisper + NLLB models (~2 GB total). After that runs fully offline.
