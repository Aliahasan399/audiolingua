"""AudioLingua — ASR Transcriber Module

Speech-to-text transcription using faster-whisper (CTranslate2 backend).
~4× faster than openai/whisper, no PyTorch dependency, runs efficiently on CPU.
"""

import os
from faster_whisper import WhisperModel

from backend.config import MODEL_DIR

_model = None


def _get_model():
    """Load and cache the Whisper 'base' model via CTranslate2.

    The model is downloaded to MODEL_DIR on first call and reused thereafter.
    Uses int8 quantisation for ~4× speed with minimal accuracy loss.
    """
    global _model
    if _model is None:
        _model = WhisperModel(
            "base",
            device="cpu",
            compute_type="int8",
            download_root=MODEL_DIR,
        )
    return _model


def transcribe(audio_path: str) -> dict:
    """Transcribe an audio file to text using faster-whisper.

    Args:
        audio_path: Path to an audio file (wav, mp3, m4a, ogg, etc.).

    Returns:
        dict with keys:
            - text (str): Full transcribed text.
            - segments (list[dict]): Each dict has start, end, text.
            - language (str): Detected language code (e.g. "en").

    Raises:
        FileNotFoundError: If audio_path doesn't exist.
        RuntimeError: If transcription fails.
    """
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    try:
        model = _get_model()
        seg_iter, info = model.transcribe(audio_path, beam_size=5)
    except Exception as exc:
        raise RuntimeError(f"Transcription failed: {exc}") from exc

    segments = []
    for seg in seg_iter:
        segments.append({
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text.strip(),
        })

    return {
        "text": " ".join(s["text"] for s in segments),
        "segments": segments,
        "language": info.language if info else "en",
    }
