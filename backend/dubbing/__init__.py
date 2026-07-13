"""
AudioLingua — Video Dubbing Pipeline

Simplified wrapper that reuses the existing audio‑translation pipeline
to dub a video: extract audio → transcribe → translate → synthesize →
re-mux with the original video.

Output is a video file (``.mp4``) with the original video track and the
dubbed audio track.

Usage::

    pipeline = DubbingPipeline()
    output = pipeline.dub_video(
        video_path="input.mp4",
        source_lang="en",
        target_lang="fr",
        voice="default",
    )
    print(f"Dubbed video at: {output}")
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from typing import Any

from backend.audio.video_tools import is_video, extract_audio, re_mux
from backend.asr.transcriber import transcribe
from backend.translation.translator import translate_segments
from backend.tts.synthesizer import synthesize_segments
from backend.audio.stitcher import stitch_audios
from backend.audio.converter import to_wav
from backend.config import OUTPUT_DIR


class DubbingPipeline:
    """End‑to‑end video dubbing pipeline.

    Orchestrates the full dubbing workflow by delegating to existing
    backend modules.  No new models or external services are introduced.
    """

    def __init__(self) -> None:
        pass

    # ------------------------------------------------------------------
    # Helpers — audio duration & time‑stretch
    # ------------------------------------------------------------------

    @staticmethod
    def _get_audio_duration(audio_path: str) -> float:
        """Return the duration (seconds) of an audio file using ffprobe."""
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries",
                 "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                 audio_path],
                capture_output=True, text=True, timeout=30, check=True,
            )
            return float(result.stdout.strip())
        except Exception:
            return 0.0

    @staticmethod
    def _time_stretch_to_duration(audio_path: str, target_duration: float) -> str:
        """Time-stretch *audio_path* so its duration matches *target_duration*.

        The stretched copy is saved as ``<base>_stretched<ext>``.
        If the ratio is within 2 % of 1.0 the file is returned as-is.
        """
        current = DubbingPipeline._get_audio_duration(audio_path)
        if current <= 0:
            return audio_path
        ratio = current / target_duration  # >1 = speed up, <1 = slow down
        # Skip if within 2 % of target
        if 0.98 <= ratio <= 1.02:
            return audio_path
        # Clamp atempo to [0.5, 2.0]; chain filters for ratios beyond that
        atempo = max(0.5, min(2.0, ratio))
        base, ext = os.path.splitext(audio_path)
        out = base + "_stretched" + ext
        # Build filter graph — chain multiple atempo if needed
        filters = []
        remaining = ratio
        while remaining > 2.0:
            filters.append("atempo=2.0")
            remaining /= 2.0
        while remaining < 0.5:
            filters.append("atempo=0.5")
            remaining /= 0.5
        filters.append(f"atempo={remaining:.4f}")
        filter_str = ",".join(filters)
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", audio_path, "-af", filter_str,
                 "-c:a", "libmp3lame", "-q:a", "2", out],
                capture_output=True, check=True, timeout=120,
            )
            if os.path.isfile(out) and os.path.getsize(out) > 100:
                # Replace original with stretched
                os.replace(out, audio_path)
        except Exception:
            pass  # If stretching fails, use original as-is
        return audio_path

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def dub_video(
        self,
        video_path: str,
        source_lang: str,
        target_lang: str,
        voice: str,
        vc_session_id: str = "",
        task_id: str | None = None,
    ) -> str:
        """Dub *video_path* from *source_lang* to *target_lang*.

        Parameters
        ----------
        video_path : str
            Path to the input video file.
        source_lang : str
            Source language ISO 639-1 code (e.g. ``"en"``) or ``"auto"``.
        target_lang : str
            Target language ISO 639-1 code (e.g. ``"fr"``).
        voice : str
            Voice key for TTS synthesis (e.g. ``"default"`` or ``"clone_<id>"``).
        vc_session_id : str
            Session ID for cloned voice lookup (empty = backward compat).
        task_id : str | None
            External task id for file naming. If not provided a new one is generated.

        Returns
        -------
        str
            Path to the dubbed output video (``.mp4``).

        Raises
        ------
        FileNotFoundError
            If *video_path* does not exist.
        ValueError
            If the input is not a recognised video format.
        RuntimeError
            If any pipeline step fails.
        """
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        if not is_video(video_path):
            raise ValueError(f"Not a recognised video format: {video_path}")

        # Use provided task_id or generate a new one for file naming
        if task_id is None:
            import uuid
            task_id = uuid.uuid4().hex[:12]

        try:
            return self._run_pipeline(
                video_path, source_lang, target_lang, voice, task_id, vc_session_id
            )
        except Exception as exc:
            raise RuntimeError(f"Dubbing pipeline failed: {exc}") from exc

    # ------------------------------------------------------------------
    # Internal pipeline steps
    # ------------------------------------------------------------------

    def _run_pipeline(
        self,
        video_path: str,
        source_lang: str,
        target_lang: str,
        voice: str,
        task_id: str,
        vc_session_id: str = "",
    ) -> str:
        # Step 1 — extract audio from video
        audio_path = extract_audio(video_path)

        # Get original audio duration BEFORE any cleanup
        original_duration = self._get_audio_duration(audio_path)

        try:
            # Step 2 — convert to WAV for transcription
            wav_path = to_wav(audio_path)

            try:
                # Step 3 — transcribe
                transcription = transcribe(wav_path)
                segments = transcription.get("segments", [])
                detected_lang = transcription.get("language", "en")
                src = source_lang if source_lang != "auto" else detected_lang

                # Step 4 — translate
                segments = translate_segments(segments, src, target_lang)

                # Step 5 — synthesize speech
                chunk_dir = os.path.join(OUTPUT_DIR, f"{task_id}_dub_chunks")
                os.makedirs(chunk_dir, exist_ok=True)

                # Determine emotion (none for dubbing — always neutral)
                emotion = "neutral"

                # Handle cloned voices via XTTS vs regular edge-tts
                if voice.startswith("clone_"):
                    voice_id = voice[len("clone_"):]
                    chunk_paths = []
                    # Synthesize each segment individually (MeloTTS non-English
                    # models can truncate long concatenated text)
                    for i, seg in enumerate(segments):
                        t = seg.get("translated_text", seg.get("text", ""))
                        if not t.strip():
                            continue
                        seg_path = os.path.join(chunk_dir, f"seg_{i:04d}.mp3")
                        from backend.vc import synthesize_with_cloned_voice
                        ok = synthesize_with_cloned_voice(
                            text=t, voice_id=voice_id,
                            output_path=seg_path, lang=target_lang,
                            session_id=vc_session_id or None,
                        )
                        if ok and os.path.getsize(seg_path) > 100:
                            chunk_paths.append(seg_path)
                        else:
                            # Fallback: use edge-tts for this segment
                            fallback_seg = [{"text": t, "translated_text": t}]
                            fb_paths = synthesize_segments(
                                fallback_seg, target_lang, chunk_dir,
                                voice_key="default", emotion="neutral",
                            )
                            chunk_paths.extend(fb_paths)
                    if not chunk_paths:
                        raise RuntimeError("Voice cloning synthesis failed for all segments.")
                else:
                    chunk_paths = synthesize_segments(
                        segments, target_lang, chunk_dir,
                        voice_key=voice, emotion=emotion,
                    )
                if not chunk_paths:
                    raise RuntimeError("Synthesis produced no audio chunks")

                # Step 6 — stitch audio chunks into one file
                dubbed_audio = os.path.join(OUTPUT_DIR, f"{task_id}_dubbed.mp3")
                stitch_audios(chunk_paths, dubbed_audio)

                # Step 6b — time-stretch dubbed audio to match original duration
                if original_duration > 0:
                    dubbed_audio = self._time_stretch_to_duration(
                        dubbed_audio, original_duration
                    )

                # Step 7 — re-mux dubbed audio with original video
                output_path = os.path.join(OUTPUT_DIR, f"{task_id}_dubbed.mp4")
                re_mux(video_path, dubbed_audio, output_path)

                # Cleanup intermediate files
                for p in chunk_paths:
                    try:
                        os.remove(p)
                    except OSError:
                        pass
                try:
                    os.rmdir(chunk_dir)
                except OSError:
                    pass
                try:
                    os.remove(dubbed_audio)
                except OSError:
                    pass

                return output_path

            finally:
                # Cleanup WAV
                try:
                    os.remove(wav_path)
                except OSError:
                    pass

        finally:
            # Cleanup extracted audio
            try:
                os.remove(audio_path)
            except OSError:
                pass
