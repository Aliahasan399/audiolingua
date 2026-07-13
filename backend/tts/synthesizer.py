"""
AudioLingua — TTS Synthesizer Module

Converts translated text segments into spoken audio files.
Uses **edge-tts** as the primary engine with **gTTS** as fallback.

Supports 22 voice profiles with a two-stage filter pipeline:
  1. **Style filter** — subtle pitch/EQ/volume tweaks (young, elderly, deep, soft)
  2. **Effect filter** — dramatic effects (robot, chipmunk, echo, alien)
"""

import asyncio
import os
import subprocess

from backend.tts.voices import resolve_edge_voice, get_audio_filters

# ---------------------------------------------------------------------------
# Optional dependencies
# ---------------------------------------------------------------------------
edge_available = False
try:
    import edge_tts
    edge_available = True
except ImportError:
    pass

gtts_available = False
try:
    from gtts import gTTS
    gtts_available = True
except ImportError:
    pass


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _synthesize_edge(text: str, voice: str, output_path: str) -> bool:
    if not edge_available:
        return False
    try:
        async def _run():
            c = edge_tts.Communicate(text, voice)
            await c.save(output_path)
        asyncio.run(_run())
        return os.path.getsize(output_path) > 100
    except Exception:
        return False


def _synthesize_gtts(text: str, lang: str, output_path: str) -> bool:
    if not gtts_available:
        return False
    try:
        tts = gTTS(text=text, lang=lang)
        tts.save(output_path)
        return os.path.getsize(output_path) > 100
    except Exception:
        return False


def _apply_filter(input_path: str, output_path: str, filter_str: str) -> bool:
    """Apply an FFmpeg audio filter. Returns success."""
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", input_path,
             "-af", filter_str,
             "-c:a", "libmp3lame", "-q:a", "2",
             output_path],
            capture_output=True, timeout=30, check=True,
        )
        return os.path.getsize(output_path) > 100
    except Exception:
        return False


def _create_silent(path: str):
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
             "-t", "0.5", path],
            capture_output=True, timeout=10,
        )
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def synthesize_segments(
    segments: list[dict],
    target_lang: str,
    output_dir: str,
    voice_key: str | None = None,
    emotion: str | None = None,
) -> list[str]:
    """Synthesise each segment into MP3 with voice profile applied.

    Filter pipeline:  raw → style_filter → emotion_filter → effect_filter → output
    """
    os.makedirs(output_dir, exist_ok=True)
    voice_name = resolve_edge_voice(voice_key or "default", target_lang)
    style_filter, effect_filter = get_audio_filters(voice_key or "default")

    # Resolve emotion filter
    from backend.tts.emotions import get_emotion_filter, get_emotion_text_cues
    emotion_filter = get_emotion_filter(emotion or "neutral")
    emot_prefix, emot_suffix = get_emotion_text_cues(emotion or "neutral")
    chunk_paths = []

    for i, seg in enumerate(segments):
        text = seg.get("translated_text", seg.get("text", ""))
        if not text.strip():
            continue

        # Apply emotion text cues
        emotion_text = emot_prefix + text + emot_suffix
        if not emotion_text.strip():
            emotion_text = text

        raw_path = os.path.join(output_dir, f"ch_{i:04d}_raw.mp3")
        style_path = os.path.join(output_dir, f"ch_{i:04d}_sty.mp3")
        emotion_path = os.path.join(output_dir, f"ch_{i:04d}_emo.mp3")
        final_path = os.path.join(output_dir, f"ch_{i:04d}.mp3")

        # Step 1 — Synthesize raw audio
        ok = _synthesize_edge(emotion_text, voice_name, raw_path)
        if not ok:
            ok = _synthesize_gtts(text, target_lang, raw_path)

        if not ok:
            _create_silent(raw_path)

        # Step 2 — Apply style filter (pitch, EQ, volume)
        current = raw_path
        if style_filter:
            if _apply_filter(current, style_path, style_filter):
                current = style_path
                try:
                    os.remove(raw_path)
                except OSError:
                    pass

        # Step 3 — Apply emotion filter (NEW)
        if emotion_filter:
            if _apply_filter(current, emotion_path, emotion_filter):
                if current != raw_path:
                    try:
                        os.remove(current)
                    except OSError:
                        pass
                current = emotion_path

        # Step 4 — Apply effect filter (robot, chipmunk, etc.)
        if effect_filter:
            if _apply_filter(current, final_path, effect_filter):
                try:
                    os.remove(current)
                except OSError:
                    pass
                chunk_paths.append(final_path)
            else:
                # Effect failed — use current as-is
                try:
                    os.rename(current, final_path)
                except OSError:
                    final_path = current
                chunk_paths.append(final_path)
        else:
            # No effect — use current (styled+emotion or raw) as final
            try:
                os.rename(current, final_path)
            except OSError:
                final_path = current
            chunk_paths.append(final_path)

        # Cleanup any leftover intermediate files
        for p in [raw_path, style_path, emotion_path]:
            if p != final_path and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass

    return chunk_paths
