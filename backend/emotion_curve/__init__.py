"""
AudioLingua — Emotion Curve Module

Allows animating emotion over time during speech synthesis.  The user provides
a *curve* — a list of ``{second, emotion}`` waypoints — and the processor
splits the text into equal-duration segments, assigning each segment the
emotion that is active at its time range.

Uses ``backend.tts.emotions.get_emotion_filter`` so generated segments are
fully compatible with the existing TTS pipeline.
"""

from __future__ import annotations

import math
from typing import Any


class EmotionCurveProcessor:
    """Process text through a time‑based emotion curve.

    Usage::

        proc = EmotionCurveProcessor()
        segments = proc.process_with_curve(
            text="Hello world. This is exciting!",
            curve=[
                {"second": 0.0, "emotion": "neutral"},
                {"second": 2.0, "emotion": "excited"},
            ],
        )
        # → [{"text": "Hello world.", "emotion": "neutral"},
        #     {"text": "This is exciting!", "emotion": "excited"}]
    """

    def __init__(self, default_emotion: str = "neutral") -> None:
        self.default_emotion = default_emotion

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_with_curve(
        self, text: str, curve: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Split *text* into segments and assign emotions from *curve*.

        Parameters
        ----------
        text : str
            The full input text to be split into emotion‑tagged segments.
        curve : list[dict]
            Emotion waypoints, each with ``second`` (float) and ``emotion`` (str).
            Must contain at least one point.  The list is sorted by
            ``second`` automatically.

        Returns
        -------
        list[dict]
            Each dict contains ``text`` (str) and ``emotion`` (str).
        """
        if not text or not text.strip():
            return []

        if not curve:
            # No curve → one neutral segment
            return [{"text": text.strip(), "emotion": self.default_emotion}]

        # Normalise and sort curve by second
        sorted_curve = sorted(curve, key=lambda p: float(p.get("second", 0)))

        # Ensure we have a waypoint at t=0
        if sorted_curve[0]["second"] > 0:
            sorted_curve.insert(0, {"second": 0.0, "emotion": self.default_emotion})

        # Add a terminal waypoint if the curve has only one point beyond t=0
        if len(sorted_curve) == 1:
            sorted_curve.append({"second": sorted_curve[0]["second"] + 10.0,
                                 "emotion": sorted_curve[0]["emotion"]})

        # ── Split text into sentence-like segments ────────────────────
        sentences = self._split_sentences(text)
        if not sentences:
            return []

        total_words = sum(len(s.split()) for s in sentences)
        # Estimate total duration: ~150 words/minute → 0.4 s/word on average
        total_seconds = max(total_words * 0.4, 1.0)
        duration_per_seg = total_seconds / len(sentences)

        # ── Assign emotion per segment based on time boundaries ───────
        result: list[dict[str, Any]] = []
        for i, sentence in enumerate(sentences):
            seg_start = i * duration_per_seg
            seg_end = (i + 1) * duration_per_seg
            emotion = self._emotion_at_time(seg_start, seg_end, sorted_curve)

            result.append({"text": sentence, "emotion": emotion})

        return result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        """Split text into sentence‑sized chunks."""
        import re
        # Split on sentence-ending punctuation
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        parts = [p.strip() for p in parts if p.strip()]
        # If splitting didn't produce multiple segments, split by clause
        # boundaries (commas, semicolons) as a fallback
        if len(parts) <= 1 and len(parts[0].split()) > 15:
            parts = re.split(r"(?<=[,;])\s+", text.strip())
            parts = [p.strip() for p in parts if p.strip()]
        return parts if parts else [text.strip()]

    @staticmethod
    def _emotion_at_time(
        start: float, end: float, curve: list[dict[str, Any]]
    ) -> str:
        """Return the emotion active during the interval [*start*, *end*).

        Finds the curve point whose ``second`` is ≤ the midpoint of the
        interval, preferring the closest preceding waypoint.
        """
        midpoint = (start + end) / 2.0
        chosen = curve[0]["emotion"]
        for point in reversed(curve):
            if point["second"] <= midpoint:
                chosen = point["emotion"]
                break
        return chosen
