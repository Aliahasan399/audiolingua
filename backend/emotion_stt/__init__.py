"""
AudioLingua — Emotion-Aware Speech-to-Text

Transcribes audio with word‑level or segment‑level emotion labels using
a dedicated speech emotion recognition model (wav2vec2) from HuggingFace.

Model: ``ehcalabres/wav2vec2-lg-xlsr-en-speech-emotion-recognition``
Labels: happy, sad, angry, neutral, fearful
"""

from __future__ import annotations

import os
import warnings
from typing import Any

import numpy as np

# ---------------------------------------------------------------------------
# Lazy-loaded pipeline so the model is only loaded on first use
# ---------------------------------------------------------------------------
_pipeline = None
_ser_model = None
_ser_processor = None


def _get_ser_pipeline():
    """Return a transformers ``AudioClassificationPipeline`` for SER."""
    global _pipeline
    if _pipeline is not None:
        return _pipeline
    from transformers import pipeline as hf_pipeline
    _pipeline = hf_pipeline(
        "audio-classification",
        model="ehcalabres/wav2vec2-lg-xlsr-en-speech-emotion-recognition",
    )
    return _pipeline


def _get_ser_model():
    """Return the raw model + processor for frame-level analysis."""
    global _ser_model, _ser_processor
    if _ser_model is not None:
        return _ser_model, _ser_processor
    from transformers import (
        Wav2Vec2ForSequenceClassification,
        Wav2Vec2Processor,
    )
    model_name = "ehcalabres/wav2vec2-lg-xlsr-en-speech-emotion-recognition"
    _ser_model = Wav2Vec2ForSequenceClassification.from_pretrained(model_name)
    _ser_processor = Wav2Vec2Processor.from_pretrained(model_name)
    return _ser_model, _ser_processor


# ---------------------------------------------------------------------------
# Emotion label map (model outputs numeric IDs → human labels)
# ---------------------------------------------------------------------------
ID2LABEL = {
    0: "angry",
    1: "sad",
    2: "neutral",
    3: "happy",
    4: "fearful",
}


class EmotionSTT:
    """Emotion‑aware speech recognition.

    Uses the existing ASR transcriber for word‑level timestamps, then
    runs each segment through a speech emotion recognition model to assign
    an emotion label.
    """

    def __init__(self, asr_backend: str = "faster_whisper") -> None:
        self.asr_backend = asr_backend

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def transcribe_with_emotion(self, audio_path: str) -> dict[str, Any]:
        """Transcribe *audio_path* and attach emotion labels to segments.

        Parameters
        ----------
        audio_path : str
            Path to a WAV/MP3/OGG audio file.

        Returns
        -------
        dict
            ``text`` (str): Full transcription.
            ``segments`` (list[dict]): Each with ``text``, ``start``, ``end``,
                ``emotion`` (one of happy, sad, angry, neutral, fearful).
            ``language`` (str): Detected language code.
        """
        if not os.path.isfile(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Stage 1 — transcribe with existing ASR module
        result = self._transcribe(audio_path)

        # Stage 2 — run emotion recognition on each segment
        segments = result.get("segments", [])
        if segments:
            # Load audio for emotion analysis
            audio_data, sr = self._load_audio(audio_path)
            ser_model, ser_processor = _get_ser_model()

            for seg in segments:
                seg_start = seg.get("start", 0.0)
                seg_end = seg.get("end", 0.0)
                emotion = self._classify_segment(
                    audio_data, sr, seg_start, seg_end,
                    ser_model, ser_processor,
                )
                seg["emotion"] = emotion
        else:
            # Fallback: classify whole audio
            emotion = self._classify_full_audio(audio_path)
            if not segments:
                segments = [{
                    "text": result.get("text", ""),
                    "start": 0.0,
                    "end": 0.0,
                    "emotion": emotion,
                }]

        result["segments"] = segments
        return result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _transcribe(audio_path: str) -> dict[str, Any]:
        """Run the existing ASR transcriber."""
        from backend.asr.transcriber import transcribe
        return transcribe(audio_path)

    @staticmethod
    def _load_audio(path: str):
        """Load audio file as numpy array + sample rate using soundfile."""
        import soundfile as sf
        data, sr = sf.read(path)
        if data.ndim > 1:
            data = data.mean(axis=1)  # mono
        return data, sr

    @staticmethod
    def _classify_segment(
        audio: np.ndarray,
        sr: int,
        start: float,
        end: float,
        model,
        processor,
    ) -> str:
        """Classify emotion for a single segment of the audio array."""
        import torch

        start_sample = int(start * sr)
        end_sample = int(end * sr)
        if end_sample <= start_sample:
            return "neutral"

        segment_audio = audio[start_sample:end_sample]
        if len(segment_audio) < sr * 0.1:  # less than 100 ms → neutral
            return "neutral"

        try:
            inputs = processor(
                segment_audio, sampling_rate=sr,
                return_tensors="pt", padding=True,
            )
            with torch.no_grad():
                logits = model(**inputs).logits
            pred_id = int(torch.argmax(logits, dim=-1).item())
            return ID2LABEL.get(pred_id, "neutral")
        except Exception:
            return "neutral"

    @staticmethod
    def _classify_full_audio(audio_path: str) -> str:
        """Fallback: classify the entire audio file at once."""
        pipeline = _get_ser_pipeline()
        try:
            result = pipeline(audio_path, top_k=1)
            label = result[0]["label"] if result else "neutral"
            return label.lower()
        except Exception:
            return "neutral"
