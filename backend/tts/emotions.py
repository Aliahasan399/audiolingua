"""AudioLingua — Emotion & Tone Control Module

Provides emotion profiles that apply text styling and/or FFmpeg audio
filters on top of any existing voice profile. This is a pure software
layer — no AI models, no API calls, zero RAM cost.

Emotion filter is inserted as a third stage in the synthesis pipeline:

    raw_audio → voice_style_filter → **emotion_filter** → voice_effect_filter → output

Architecture
------------
Each emotion profile defines:
  - An optional FFmpeg audio filter string (pitch/EQ/volume/echo)
  - Optional text prefix/suffix cues (subtle text hints)

If a profile's ``filter`` is ``None`` and both text cues are empty,
the emotion is effectively a no-op (neutral).

Integration
-----------
Used by ``backend/tts/synthesizer.py``. The frontend sends an ``emotion``
key in the TTS / translate payload; the pipeline stores it in the task
state and passes it to ``synthesize_segments()``.
"""

from __future__ import annotations

from typing import NamedTuple


class EmotionProfile(NamedTuple):
    """Single emotion profile definition.

    Attributes
    ----------
    name : str
        Human-readable label.
    icon : str
        Emoji icon for the frontend.
    filter : str | None
        FFmpeg ``-af`` filter string, or ``None`` for no filter.
    text_prefix : str
        Text prepended to each segment before synthesis.
    text_suffix : str
        Text appended to each segment before synthesis.
    """

    name: str
    icon: str
    filter: str | None
    text_prefix: str = ""
    text_suffix: str = ""


# ── Emotion Profile Registry ────────────────────────────────────────────────

EMOTIONS: dict[str, EmotionProfile] = {
    "neutral": EmotionProfile(
        name="Neutral",
        icon="😐",
        filter=None,
    ),
    "excited": EmotionProfile(
        name="Excited",
        icon="🎉",
        # Slightly higher pitch, marginally faster, a touch louder
        filter="asetrate=48000*1.08,atempo=0.926,volume=1.15",
        text_suffix="!",
    ),
    "professional": EmotionProfile(
        name="Professional",
        icon="💼",
        # Gentle bass presence, slightly tamed highs — clear & steady
        filter="equalizer=f=200:t=q:w=0.5:g=2,equalizer=f=3000:t=q:w=1:g=-1",
    ),
    "empathetic": EmotionProfile(
        name="Empathetic",
        icon="💛",
        # Softer overall, warmer midrange, reduced presence
        filter="volume=0.8,equalizer=f=4000:t=q:w=1:g=-3,equalizer=f=200:t=q:w=0.5:g=1",
    ),
    "whispering": EmotionProfile(
        name="Whispering",
        icon="🤫",
        # Heavy lowpass + highpass → only thin, breathy frequencies remain
        filter="volume=0.28,highpass=3500,lowpass=7500,aecho=0.5:0.3:15:0.15",
    ),
}

# Ordered list for UI rendering (preserves the order above)
EMOTION_KEYS = list(EMOTIONS.keys())

# ── Public Helpers ──────────────────────────────────────────────────────────


def get_emotion_filter(emotion: str) -> str | None:
    """Return the FFmpeg audio filter string for *emotion*, or ``None``."""
    profile = EMOTIONS.get(emotion)
    return profile.filter if profile else None


def get_emotion_text_cues(emotion: str) -> tuple[str, str]:
    """Return ``(prefix, suffix)`` text modifiers for *emotion*."""
    profile = EMOTIONS.get(emotion)
    if profile:
        return (profile.text_prefix, profile.text_suffix)
    return ("", "")


def get_emotion_name(emotion: str) -> str:
    """Return the human-readable label, or the raw key if unknown."""
    profile = EMOTIONS.get(emotion)
    return profile.name if profile else emotion


def get_emotion_icon(emotion: str) -> str:
    """Return the emoji icon, or ``None``."""
    profile = EMOTIONS.get(emotion)
    return profile.icon if profile else ""
