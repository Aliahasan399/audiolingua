"""
AudioLingua — Translation Module

Translates transcribed segment text from a source language to a target language
using deep-translator (Google Translate free backend, no API key required).
Falls back to returning the original text if translation fails.
"""

from deep_translator import GoogleTranslator

# Cache the translator instance per language pair for efficiency
_translator_cache: dict[str, GoogleTranslator] = {}


def _get_translator(source: str, target: str) -> GoogleTranslator:
    """Get or create a cached GoogleTranslator instance."""
    key = f"{source}:{target}"
    if key not in _translator_cache:
        src = source if source != "auto" else "auto"
        _translator_cache[key] = GoogleTranslator(source=src, target=target)
    return _translator_cache[key]


def translate_segments(
    segments: list[dict], source: str, target: str
) -> list[dict]:
    """Translate a list of transcribed segments from *source* to *target*.

    Each segment dict is mutated in place and receives a new key
    ``translated_text`` containing the translation. If translation fails
    for a segment the original text is kept.

    Args:
        segments: List of segment dicts as produced by
            :func:`backend.asr.transcriber.transcribe`. Each dict must
            contain at least a ``"text"`` key.
        source:  Source language ISO 639-1 code (e.g. ``"en"``).
                 Pass ``"auto"`` for automatic language detection.
        target:  Target language ISO 639-1 code (e.g. ``"fr"``).

    Returns:
        The same list of segment dicts, each now with a ``"translated_text"``
        key holding the translated (or original) text.
    """
    try:
        translator = _get_translator(source, target)
    except Exception:
        # Fallback: pass through with original text
        for seg in segments:
            seg["translated_text"] = seg.get("text", "")
        return segments

    for seg in segments:
        text = seg.get("text", "")
        if not text.strip():
            seg["translated_text"] = text
            continue
        try:
            result = translator.translate(text)
            seg["translated_text"] = result if result else text
        except Exception:
            seg["translated_text"] = text

    return segments
