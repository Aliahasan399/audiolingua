"""Pydantic models for API request/response schemas."""

from pydantic import BaseModel


class TaskResponse(BaseModel):
    """Response returned when a new translation task is created."""
    task_id: str
    status: str


class StatusResponse(BaseModel):
    """Response returned when querying the status of a task."""
    task_id: str
    status: str
    progress: float = 0.0
    stage: str = ""
    error: str | None = None
    warning: str | None = None
    stt_result: dict | None = None
    stt_emotion_breakdown: dict | None = None
    emotion_breakdown: dict | None = None


class TTSRequest(BaseModel):
    """Request body for the text-to-speech endpoint."""
    text: str
    target_lang: str = "en"
    voice: str = "default"
    emotion: str = "neutral"


class TTSResponse(BaseModel):
    """Response returned when a TTS task is created."""
    task_id: str
    status: str


class ErrorResponse(BaseModel):
    """Response returned on API errors."""
    error: str


class CloneVoiceResponse(BaseModel):
    """Response returned when a voice is cloned."""
    voice_id: str
    name: str
    status: str


class VoiceProfileInfo(BaseModel):
    """Information about a registered voice clone."""
    id: str
    name: str
    language: str
    created_at: str


class VoiceListResponse(BaseModel):
    """Response listing all cloned voices."""
    voices: list[VoiceProfileInfo]


# ── Emotion Curve ────────────────────────────────────────────────────────────

class EmotionCurvePoint(BaseModel):
    """A single emotion waypoint in a curve."""
    second: float
    emotion: str


class EmotionCurveRequest(BaseModel):
    """Request body for emotion curve processing."""
    text: str
    curve: list[EmotionCurvePoint] = []
    segments: list[str] = []  # alternative: flat list of emotion strings per segment
    voice: str = "default"
    target_lang: str = "en"


class EmotionCurveResponse(BaseModel):
    """Response from emotion curve processing."""
    segments: list[dict]


# ── Podcast Studio ───────────────────────────────────────────────────────────

class PodcastRequest(BaseModel):
    """Request body for podcast script generation."""
    topic: str
    num_turns: int = 8
    turns: int | None = None  # frontend sends 'turns', backend uses num_turns
    voice1_name: str = "Host"
    voice2_name: str = "Guest"
    format: str = "interview"
    voice1: str = "default"
    voice2: str = "default"
    target_lang: str = "en"
    host_voice: str | None = None  # frontend sends host_voice
    guest_voice: str | None = None  # frontend sends guest_voice


class PodcastTurn(BaseModel):
    """A single turn in a podcast script."""
    speaker: str
    text: str
    voice: str = "default"


class PodcastResponse(BaseModel):
    """Response from podcast generation."""
    task_id: str
    script: list[PodcastTurn]
    status: str


# ── Voice Dialogue ───────────────────────────────────────────────────────────

class DialogueCreateRequest(BaseModel):
    """Request body for creating a dialogue session."""
    voice1: str = "default"
    voice2: str = "default"


class DialogueCreateResponse(BaseModel):
    """Response from creating a dialogue session."""
    session_id: str
    status: str


class DialogueSendRequest(BaseModel):
    """Request body for sending a message in a dialogue."""
    session_id: str
    text: str
    speaker: str = "voice1"


class DialogueSendResponse(BaseModel):
    """Response from sending a message."""
    task_id: str
    session_id: str
    response_text: str
    status: str


# ── Video Dubbing ────────────────────────────────────────────────────────────

class DubResponse(BaseModel):
    """Response from video dubbing."""
    task_id: str
    status: str


# ── Emotion STT ──────────────────────────────────────────────────────────────

class EmotionSttResponse(BaseModel):
    """Response from emotion-aware transcription."""
    text: str
    segments: list[dict]
    language: str
    emotion_breakdown: dict = {}


# ── Audio Face Swap ──────────────────────────────────────────────────────────

class FaceSwapResponse(BaseModel):
    """Response from audio face swap."""
    task_id: str
    status: str
