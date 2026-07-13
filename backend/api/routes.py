"""FastAPI route definitions for the AudioLingua translation API."""

import os
import uuid

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Header
from fastapi.responses import FileResponse

from backend.config import UPLOAD_DIR, OUTPUT_DIR, SUPPORTED_INPUT, MAX_FILE_SIZE
from backend.api.schemas import (
    TaskResponse, StatusResponse, TTSRequest, TTSResponse,
    CloneVoiceResponse, VoiceProfileInfo, VoiceListResponse,
    EmotionCurveRequest, EmotionCurvePoint, EmotionCurveResponse,
    PodcastRequest, PodcastTurn, PodcastResponse,
    DialogueCreateRequest, DialogueCreateResponse,
    DialogueSendRequest, DialogueSendResponse,
    DubResponse, EmotionSttResponse, FaceSwapResponse,
)
from backend.pipeline.task_manager import TaskManager

router = APIRouter(prefix="/api")


@router.post("/translate", response_model=TaskResponse, status_code=202)
async def translate(
    file: UploadFile = File(...),
    source_lang: str = Form(default="auto"),
    target_lang: str = Form(...),
    voice: str = Form(default="default"),
    emotion: str = Form(default="neutral"),
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Upload an audio file and start a translation pipeline task."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_INPUT:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. "
                   f"Supported: {', '.join(sorted(SUPPORTED_INPUT))}",
        )
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {MAX_FILE_SIZE // (1024*1024)} MB.",
        )
    task_id = TaskManager.create_task("", source_lang, target_lang, voice, emotion)
    dest_path = os.path.join(UPLOAD_DIR, f"{task_id}{ext}")
    with open(dest_path, "wb") as f:
        f.write(content)
    extra = {"file_path": dest_path}
    if voice and voice.startswith("clone_") and x_session_id:
        extra["vc_session_id"] = x_session_id
    TaskManager.update_status(task_id, **extra)
    TaskManager.start_pipeline(task_id)
    return TaskResponse(task_id=task_id, status="queued")


@router.post("/tts", response_model=TTSResponse, status_code=202)
async def text_to_speech(
    req: TTSRequest,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Convert text to speech audio."""
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty.")
    if len(text) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Text exceeds maximum length of 5000 characters.",
        )
    task_id = TaskManager.create_task("", "auto", req.target_lang, req.voice, req.emotion)
    extra = {"text": text}
    if req.voice and req.voice.startswith("clone_") and x_session_id:
        extra["vc_session_id"] = x_session_id
    TaskManager.update_status(task_id, **extra)
    if req.voice and not req.voice.startswith("clone_"):
        TaskManager.start_tts(task_id)
    else:
        TaskManager.start_cloned_tts(task_id)
    return TTSResponse(task_id=task_id, status="queued")


@router.get("/voices")
async def list_system_voices():
    """Return all available system voice profiles."""
    from backend.tts.voices import VOICE_OPTIONS
    return {"voices": VOICE_OPTIONS}


@router.get("/status/{task_id}", response_model=StatusResponse)
async def get_status(task_id: str):
    """Return the current status and progress of a task."""
    status = TaskManager.get_status(task_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    resp = StatusResponse(
        task_id=status["task_id"],
        status=status["status"],
        progress=status["progress"],
        stage=status["stage"],
        error=status.get("error"),
        warning=status.get("warning"),
    )
    # Include stt_result and emotion_breakdown if present
    if "stt_result" in status:
        resp.stt_result = status["stt_result"]
    if "stt_emotion_breakdown" in status:
        resp.emotion_breakdown = status["stt_emotion_breakdown"]
    return resp


@router.get("/download/{task_id}")
async def download(task_id: str, format: str = "mp3"):
    """Download the finished translated audio or video file for a task."""
    # First check the task's stored output_path (set by pipeline)
    status = TaskManager.get_status(task_id)
    if status and status.get("output_path") and os.path.isfile(status["output_path"]):
        fp = status["output_path"]
        ext = os.path.splitext(fp)[1].lower()
        media_type = "video/mp4" if ext == ".mp4" else "audio/mpeg"
        return FileResponse(fp, media_type=media_type)

    # Fallback: try known filename patterns
    for ext in (f".{format}", ".mp3", ".mp4"):
        file_path = os.path.join(OUTPUT_DIR, f"{task_id}{ext}")
        if os.path.isfile(file_path):
            media_type = "video/mp4" if ext == ".mp4" else "audio/mpeg"
            return FileResponse(file_path, media_type=media_type)
        # Also try the _dubbed.mp4 pattern (dubbing pipeline)
        dubbed_path = os.path.join(OUTPUT_DIR, f"{task_id}_dubbed.mp4")
        if os.path.isfile(dubbed_path):
            return FileResponse(dubbed_path, media_type="video/mp4")
    raise HTTPException(status_code=404, detail="Output file not found.")


# ─── Voice Cloning Routes ───────────────────────────────────────────────────


# ─── Session helpers ─────────────────────────────────────────────────────

def _get_session_id(x_session_id: str | None) -> str:
    """Get or raise on missing session ID."""
    if not x_session_id or x_session_id.strip() == "":
        raise HTTPException(
            status_code=400,
            detail="X-Session-Id header is required for voice clone operations.",
        )
    return x_session_id.strip()


@router.post("/vc/register", response_model=CloneVoiceResponse, status_code=201)
async def register_clone_voice(
    file: UploadFile = File(...),
    name: str = Form(...),
    language: str = Form(default="en"),
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Upload a reference audio sample to create a voice clone (session-scoped)."""
    session_id = _get_session_id(x_session_id)
    from backend.audio.converter import to_wav
    from backend.vc import register_voice, SUPPORTED_LANGUAGES

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_INPUT:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format '{ext}'. "
                   f"Supported: {', '.join(sorted(SUPPORTED_INPUT))}",
        )
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {MAX_FILE_SIZE // (1024*1024)} MB.",
        )

    # Validate language is supported by OpenVoice V2
    if language not in SUPPORTED_LANGUAGES:
        supported = ", ".join(
            f"{info['flag']} {info['name']} ({code})"
            for code, info in SUPPORTED_LANGUAGES.items()
        )
        raise HTTPException(
            status_code=400,
            detail=f"Language '{language}' is not supported for voice cloning. "
                   f"Supported languages: {supported}",
        )
    temp_path = os.path.join(UPLOAD_DIR, f"vc_temp_{os.urandom(4).hex()}{ext}")
    with open(temp_path, "wb") as f:
        f.write(content)
    wav_path = to_wav(temp_path)
    voice_id = register_voice(name, wav_path, session_id, language)
    try:
        os.remove(temp_path)
    except OSError:
        pass
    try:
        os.remove(wav_path)
    except OSError:
        pass
    if not voice_id:
        raise HTTPException(status_code=400, detail="Failed to register voice. The audio may be too short or speech not detected. Use 10-30 seconds of clear speech.")
    return CloneVoiceResponse(voice_id=voice_id, name=name, status="created")


@router.get("/vc/voices", response_model=VoiceListResponse)
async def list_cloned_voices(
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """List voice clones for the current session only."""
    session_id = _get_session_id(x_session_id)
    from backend.vc import list_voices
    profiles = list_voices(session_id)
    return VoiceListResponse(voices=[VoiceProfileInfo(**p) for p in profiles])


@router.delete("/vc/voices/{voice_id}", status_code=204)
async def delete_cloned_voice(
    voice_id: str,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Delete a voice clone profile (session-scoped)."""
    session_id = _get_session_id(x_session_id)
    from backend.vc import delete_voice
    if not delete_voice(session_id, voice_id):
        raise HTTPException(status_code=404, detail="Voice profile not found.")


@router.delete("/vc/session", status_code=204)
async def clear_session_voices(
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Delete ALL voice clones for the current session."""
    session_id = _get_session_id(x_session_id)
    from backend.vc import delete_session
    delete_session(session_id)


# ─── OpenVoice V2 Routes ──────────────────────────────────────────────────────


@router.get("/vc/engines")
async def list_vc_engines():
    """List available voice cloning engines and their supported languages."""
    from backend.vc import get_vc_status

    st = get_vc_status()

    engines = {
        "openvoice_v2": {
            "name": "OpenVoice V2",
            "available": st["available"],
            "loaded": st["loaded"],
            "languages": [
                {"code": "en", "name": "English", "flag": "🇬🇧", "accents": ["US", "UK", "Australian", "Indian", "Default"]},
                {"code": "es", "name": "Spanish", "flag": "🇪🇸"},
                {"code": "fr", "name": "French", "flag": "🇫🇷"},
                {"code": "zh", "name": "Chinese", "flag": "🇨🇳"},
                {"code": "ja", "name": "Japanese", "flag": "🇯🇵"},
                {"code": "ko", "name": "Korean", "flag": "🇰🇷"},
            ],
            "note": "6 languages — lightweight, runs on HF Space (~1 GB RAM)",
        },
    }
    return {"engines": engines}


@router.get("/vc/openvoice/status")
async def openvoice_status():
    """Get OpenVoice V2 module status."""
    from backend.vc import get_vc_status
    return get_vc_status()


# ─── Emotion Curve Route ─────────────────────────────────────────────────────


@router.post("/emotion-curve", response_model=TaskResponse, status_code=202)
async def emotion_curve(
    req: EmotionCurveRequest,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Process text through an emotion curve — returns task_id for polling.

    Accepts text + curve (list of {second, emotion} waypoints) OR
    text + segments (list of emotion strings for each sentence chunk).
    Creates a TTS task with emotion-tagged segments.
    """
    from backend.emotion_curve import EmotionCurveProcessor

    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    # Accept both curve format and segments format
    if hasattr(req, 'curve') and req.curve:
        curve = [{"second": p.second, "emotion": p.emotion} for p in req.curve]
    elif hasattr(req, 'segments') and req.segments:
        num_segs = len(req.segments)
        duration_per_seg = max(len(text.split()) * 0.4, 1.0) / max(num_segs, 1)
        curve = [
            {"second": i * duration_per_seg, "emotion": req.segments[i]}
            for i in range(num_segs)
        ]
    else:
        curve = [{"second": 0.0, "emotion": "neutral"}]

    proc = EmotionCurveProcessor()
    segments = proc.process_with_curve(text, curve)

    emotion_text_parts = []
    for seg in segments:
        em = seg.get("emotion", "neutral")
        txt = seg.get("text", "")
        if em == "excited":
            emotion_text_parts.append(txt + "!")
        elif em == "whispering":
            emotion_text_parts.append(txt.lower())
        else:
            emotion_text_parts.append(txt)

    full_text = " ".join(emotion_text_parts)

    voice = getattr(req, 'voice', 'default')
    target_lang = getattr(req, 'target_lang', 'en')
    task_id = TaskManager.create_task("", "auto", target_lang, voice, "neutral")
    extra = {"text": full_text, "stage": "emotion_curve", "status": "queued"}
    if voice and voice.startswith("clone_") and x_session_id:
        extra["vc_session_id"] = x_session_id
    TaskManager.update_status(task_id, **extra)
    TaskManager.update_status(task_id, emotion_segments=segments)

    if voice and not voice.startswith("clone_"):
        TaskManager.start_tts(task_id)
    else:
        TaskManager.start_cloned_tts(task_id)

    return TaskResponse(task_id=task_id, status="queued")


# ─── Podcast Studio Route ────────────────────────────────────────────────────


@router.post("/podcast", response_model=PodcastResponse, status_code=202)
async def generate_podcast(req: PodcastRequest):
    """Generate a podcast script with two voices and start TTS pipeline.

    Uses LLM-powered generation for realistic, human-like dialogue.
    Generates directly in the target language — no post-translation needed.
    """
    from backend.podcast import PodcastGenerator

    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="Topic cannot be empty.")
    if req.format not in ("interview", "debate", "chat"):
        raise HTTPException(status_code=400, detail="Invalid format. Choose: interview, debate, chat.")

    # Map from numeric turns if provided as 'turns' field
    num_turns = req.num_turns
    if hasattr(req, 'turns') and req.turns:
        num_turns = req.turns

    generator = PodcastGenerator()
    script = generator.generate_script(
        topic=req.topic,
        num_turns=num_turns,
        voice1_name=req.voice1_name,
        voice2_name=req.voice2_name,
        format=req.format,
        target_lang=req.target_lang,
    )

    # Convert to PodcastTurn model with voice info
    turns = []
    for turn in script:
        speaker_label = turn["speaker"]
        # Determine which voice to use
        if speaker_label == "host":
            voice = getattr(req, 'host_voice', None) or getattr(req, 'voice1', 'default')
        else:
            voice = getattr(req, 'guest_voice', None) or getattr(req, 'voice2', 'default')
        turns.append(PodcastTurn(
            speaker=speaker_label,
            text=turn["text"],
            voice=voice,
        ))

    # Create a task and store the full script for the pipeline
    task_id = TaskManager.create_task("", "auto", req.target_lang, "default", "neutral")
    TaskManager.update_status(task_id,
        stage="script_generated",
        podcast_script=[t.model_dump() for t in turns],
        podcast_target_lang=req.target_lang,
        status="queued",
    )

    # Launch podcast synthesis in background
    TaskManager.start_podcast(task_id)

    return PodcastResponse(task_id=task_id, script=turns, status="queued")


# ─── Voice Dialogue Route (unified: creates session + sends first message) ────


@router.post("/dialogue", status_code=202)
async def dialogue(
    req: dict,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Unified dialogue endpoint. Creates session on first message, sends reply.

    Accepts: {message: str, voice?: str, target_lang?: str, personality?: str, session_id?: str}
    If session_id is provided, continues existing session.
    If not, creates a new session and sends back session_id.
    """
    from backend.dialogue import create_session, add_message

    text = req.get("message", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    voice = req.get("voice", "default")
    target_lang = req.get("target_lang", "en")
    personality = req.get("personality", "chat")
    session_id = req.get("session_id", None)

    # Create session if needed
    if not session_id:
        # Use the same voice for both speakers in simple 1-voice dialogue
        session_id = create_session(voice, voice)
        speaker = "voice1"
    else:
        speaker = "voice1"

    # Add user message
    add_message(session_id, text, speaker)

    # Generate contextual reply using LLM-powered generator
    from backend.podcast import PodcastGenerator
    gen = PodcastGenerator()
    script = gen.generate_script(
        topic=text,
        num_turns=4,
        voice1_name="User",
        voice2_name="AI",
        format=personality,
        target_lang=target_lang,
    )

    # Get the AI reply (2nd turn)
    reply_text = script[1]["text"] if len(script) > 1 else "That's very interesting! Tell me more."

    # Add AI reply as voice2
    add_message(session_id, reply_text, "voice2")

    # Create TTS task for the reply with the target language
    task_id = TaskManager.create_task("", "auto", target_lang, voice, "neutral")
    extra = {"text": reply_text, "stage": "dialogue_reply", "status": "queued"}
    if voice.startswith("clone_") and x_session_id:
        extra["vc_session_id"] = x_session_id
    TaskManager.update_status(task_id, **extra)
    # Route to cloned TTS pipeline if voice is a clone
    if voice.startswith("clone_"):
        TaskManager.start_cloned_tts(task_id)
    else:
        TaskManager.start_tts(task_id)

    return {
        "session_id": session_id,
        "task_id": task_id,
        "message": reply_text,
        "text": reply_text,
        "status": "queued",
    }


@router.get("/dialogue/context/{session_id}")
async def get_dialogue_context(session_id: str):
    """Get the conversation history for a dialogue session."""
    from backend.dialogue import get_context

    try:
        context = get_context(session_id)
        return {"session_id": session_id, "context": context}
    except KeyError:
        raise HTTPException(status_code=404, detail="Dialogue session not found or expired.")


# ─── Video Dubbing Route ─────────────────────────────────────────────────────


@router.post("/dub", response_model=DubResponse, status_code=202)
async def dub_video(
    file: UploadFile = File(...),
    source_lang: str = Form(default="auto"),
    target_lang: str = Form(...),
    voice: str = Form(default="default"),
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
):
    """Upload a video and start dubbing pipeline."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    video_exts = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v", ".mpg", ".mpeg", ".3gp"}
    if ext not in video_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{ext}'. Supported: MP4, MKV, AVI, MOV, WEBM.",
        )
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {MAX_FILE_SIZE // (1024*1024)} MB.",
        )

    task_id = TaskManager.create_task("", source_lang, target_lang, voice, "neutral")
    dest_path = os.path.join(UPLOAD_DIR, f"{task_id}{ext}")
    with open(dest_path, "wb") as f:
        f.write(content)
    extra = {"file_path": dest_path}
    if voice and voice.startswith("clone_") and x_session_id:
        extra["vc_session_id"] = x_session_id
    TaskManager.update_status(task_id, **extra)
    TaskManager.start_dub(task_id)

    return DubResponse(task_id=task_id, status="queued")


# ─── Emotion STT Route (synchronous for immediate results) ────────────────────


@router.post("/emotion-stt", response_model=dict, status_code=200)
async def emotion_stt(
    file: UploadFile = File(...),
):
    """Transcribe audio with emotion-aware labeling — synchronous."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_INPUT and ext not in {".mp4", ".mkv", ".avi", ".mov"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{ext}'. Supported audio/video formats.",
        )
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {MAX_FILE_SIZE // (1024*1024)} MB.",
        )

    # Save file
    temp_path = os.path.join(UPLOAD_DIR, f"estt_{uuid.uuid4().hex[:12]}{ext}")
    with open(temp_path, "wb") as f:
        f.write(content)

    try:
        from backend.emotion_stt import EmotionSTT
        stt = EmotionSTT()
        result = stt.transcribe_with_emotion(temp_path)

        # Build emotion breakdown
        emotion_counts = {}
        for seg in result.get("segments", []):
            em = seg.get("emotion", "neutral")
            emotion_counts[em] = emotion_counts.get(em, 0) + 1

        # Convert segments to word-level for frontend display
        words = []
        for seg in result.get("segments", []):
            words.append({
                "word": seg.get("text", ""),
                "text": seg.get("text", ""),
                "emotion": seg.get("emotion", "neutral"),
                "start": seg.get("start", 0),
                "end": seg.get("end", 0),
            })

        return {
            "transcription": result.get("text", ""),
            "text": result.get("text", ""),
            "words": words,
            "segments": result.get("segments", []),
            "language": result.get("language", "en"),
            "emotions": emotion_counts,
            "emotion_breakdown": emotion_counts,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Emotion STT failed: {str(e)}")
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass


# ─── Audio Face Swap Route ───────────────────────────────────────────────────


@router.post("/face-swap", response_model=FaceSwapResponse, status_code=202)
async def face_swap(
    reference_file: UploadFile = File(...),
    content_file: UploadFile = File(...),
):
    """Transfer prosody from reference audio to content audio."""
    audio_exts = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
    ref_ext = os.path.splitext(reference_file.filename or "")[1].lower()
    con_ext = os.path.splitext(content_file.filename or "")[1].lower()

    if ref_ext not in audio_exts or con_ext not in audio_exts:
        raise HTTPException(
            status_code=400,
            detail="Both files must be audio formats (MP3, WAV, M4A, OGG, FLAC).",
        )

    ref_data = await reference_file.read()
    con_data = await content_file.read()

    if len(ref_data) > MAX_FILE_SIZE or len(con_data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"Files exceed maximum size of 50 MB.")

    task_id = uuid.uuid4().hex[:12]

    source_path = os.path.join(UPLOAD_DIR, f"fs_source_{task_id}{ref_ext}")
    content_path = os.path.join(UPLOAD_DIR, f"fs_content_{task_id}{con_ext}")

    with open(source_path, "wb") as f:
        f.write(ref_data)
    with open(content_path, "wb") as f:
        f.write(con_data)

    TaskManager.update_status(task_id,
        file_path=source_path,
        fs_content_path=content_path,
        stage="face_swap",
        status="processing",
    )
    TaskManager.start_face_swap(task_id)

    return FaceSwapResponse(task_id=task_id, status="queued")
