"""Orchestrates the full audio translation pipeline end-to-end."""

import os
import traceback

from backend.pipeline.task_manager import TaskManager
from backend.audio.converter import to_wav
from backend.asr.transcriber import transcribe
from backend.translation.translator import translate_segments
from backend.tts.synthesizer import synthesize_segments
from backend.audio.stitcher import stitch_audios
from backend.config import OUTPUT_DIR


def _update(task_id: str, progress: float, stage: str) -> None:
    TaskManager.update_status(task_id=task_id, progress=progress, stage=stage)


# ─── TTS Pipeline (non-cloned) ────────────────────────────────────────────────


def run_tts_pipeline(task_id: str) -> None:
    import re
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        text = status.get("text", "")
        target_lang = status["target_lang"]
        voice = status.get("voice", "default")
        emotion = status.get("emotion", "neutral")
        _update(task_id, 0.1, "Splitting text…")
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        sentences = [s for s in sentences if s.strip()]
        if not sentences:
            raise RuntimeError("No text to synthesize.")
        segments = [{"text": s} for s in sentences]
        _update(task_id, 0.25, "Translating text…")
        segments = translate_segments(segments, "auto", target_lang)
        _update(task_id, 0.5, "Generating speech…")
        chunk_dir = os.path.join(OUTPUT_DIR, task_id + "_tts_chunks")
        os.makedirs(chunk_dir, exist_ok=True)
        chunk_paths = synthesize_segments(segments, target_lang, chunk_dir, voice_key=voice, emotion=emotion)
        if not chunk_paths:
            raise RuntimeError("Synthesis produced no output chunks.")
        _update(task_id, 0.8, "Stitching audio…")
        final_path = os.path.join(OUTPUT_DIR, f"{task_id}.mp3")
        stitch_audios(chunk_paths, final_path)
        for p in chunk_paths:
            try: os.remove(p)
            except OSError: pass
        try: os.rmdir(chunk_dir)
        except OSError: pass
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed")
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")


# ─── Cloned TTS Pipeline ──────────────────────────────────────────────────────


def run_cloned_tts_pipeline(task_id: str) -> None:
    import re
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        text = status.get("text", "")
        target_lang = status["target_lang"]
        voice_key = status.get("voice", "default")
        emotion = status.get("emotion", "neutral")
        vc_session_id = status.get("vc_session_id", "")
        if not voice_key.startswith("clone_"):
            raise RuntimeError(f"Invalid cloned voice key: {voice_key}")
        voice_id = voice_key[len("clone_"):]
        _update(task_id, 0.1, "Splitting text…")
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        sentences = [s for s in sentences if s.strip()]
        if not sentences:
            raise RuntimeError("No text to synthesize.")
        segments = [{"text": s} for s in sentences]
        _update(task_id, 0.25, "Translating text…")
        segments = translate_segments(segments, "auto", target_lang)
        _update(task_id, 0.4, "Generating cloned speech…")
        chunk_dir = os.path.join(OUTPUT_DIR, task_id + "_clone_chunks")
        os.makedirs(chunk_dir, exist_ok=True)
        chunk_paths = []
        from backend.vc import synthesize_with_cloned_voice
        total = len(segments)
        for i, seg in enumerate(segments):
            t = seg.get("translated_text", seg.get("text", ""))
            if not t.strip():
                continue
            seg_path = os.path.join(chunk_dir, f"seg_{i:04d}.mp3")
            ok = synthesize_with_cloned_voice(text=t, voice_id=voice_id, output_path=seg_path, lang=target_lang, session_id=vc_session_id or None, task_id=task_id)
            if ok and os.path.getsize(seg_path) > 100:
                chunk_paths.append(seg_path)
            else:
                fb_seg = [{"text": t, "translated_text": t}]
                fb_paths = synthesize_segments(fb_seg, target_lang, chunk_dir, voice_key="default", emotion="neutral")
                chunk_paths.extend(fb_paths)
            _update(task_id, 0.4 + (i + 1) / total * 0.4, f"Segment {i+1}/{total}…")
        if not chunk_paths:
            raise RuntimeError("Voice cloning synthesis produced no output.")
        _update(task_id, 0.85, "Stitching audio…")
        final_path = os.path.join(OUTPUT_DIR, f"{task_id}.mp3")
        stitch_audios(chunk_paths, final_path)
        for p in chunk_paths:
            try: os.remove(p)
            except OSError: pass
        try: os.rmdir(chunk_dir)
        except OSError: pass
        # Apply emotion filter if needed
        if emotion and emotion != "neutral":
            from backend.tts.emotions import get_emotion_filter
            emot_filter = get_emotion_filter(emotion)
            if emot_filter:
                import subprocess
                filtered_path = os.path.join(OUTPUT_DIR, f"{task_id}_emotion.mp3")
                try:
                    subprocess.run(["ffmpeg", "-y", "-i", final_path, "-af", emot_filter, "-c:a", "libmp3lame", "-q:a", "2", filtered_path], capture_output=True, timeout=60, check=True)
                    if os.path.getsize(filtered_path) > 100:
                        os.replace(filtered_path, final_path)
                except Exception:
                    try: os.remove(filtered_path)
                    except OSError: pass
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed", output_path=final_path)
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")


# ─── Full Pipeline (Translate mode) ───────────────────────────────────────────


def run_pipeline(task_id: str) -> None:
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        input_path = status["file_path"]
        source_lang = status["source_lang"]
        target_lang = status["target_lang"]
        voice = status.get("voice", "default")
        emotion = status.get("emotion", "neutral")
        vc_session_id = status.get("vc_session_id", "")
        from backend.audio.video_tools import is_video, extract_audio, re_mux
        is_video_input = is_video(input_path)
        original_video = input_path if is_video_input else None
        if is_video_input:
            _update(task_id, 0.03, "Extracting audio from video…")
            input_path = extract_audio(input_path)
        _update(task_id, 0.05, "Converting audio…")
        wav_path = to_wav(input_path)
        _update(task_id, 0.1, "Transcribing speech…")
        result = transcribe(wav_path)
        if source_lang == "auto":
            source_lang = result["language"]
        _update(task_id, 0.4, "Translating text…")
        segments = translate_segments(result["segments"], source_lang, target_lang)
        is_cloned = voice.startswith("clone_")
        if is_cloned:
            voice_id = voice[len("clone_"):]
            _update(task_id, 0.6, "Generating cloned speech…")
            chunk_dir = os.path.join(OUTPUT_DIR, task_id + "_clone_chunks")
            os.makedirs(chunk_dir, exist_ok=True)
            chunk_paths = []
            from backend.vc import synthesize_with_cloned_voice
            total = len(segments)
            for i, seg in enumerate(segments):
                t = seg.get("translated_text", seg.get("text", ""))
                if not t.strip():
                    continue
                seg_path = os.path.join(chunk_dir, f"seg_{i:04d}.mp3")
                ok = synthesize_with_cloned_voice(text=t, voice_id=voice_id, output_path=seg_path, lang=target_lang, session_id=vc_session_id or None, task_id=task_id)
                if ok and os.path.getsize(seg_path) > 100:
                    chunk_paths.append(seg_path)
                else:
                    # Fallback to edge-tts for this segment
                    fb_seg = [{"text": t, "translated_text": t}]
                    fb_paths = synthesize_segments(fb_seg, target_lang, chunk_dir, voice_key="default", emotion="neutral")
                    chunk_paths.extend(fb_paths)
                _update(task_id, 0.6 + (i + 1) / total * 0.2, f"Segment {i+1}/{total}…")
            if not chunk_paths:
                raise RuntimeError("Voice cloning synthesis produced no output.")
            _update(task_id, 0.85, "Stitching audio…")
            final_path = os.path.join(OUTPUT_DIR, f"{task_id}.mp3")
            stitch_audios(chunk_paths, final_path)
            for p in chunk_paths:
                try: os.remove(p)
                except OSError: pass
            try: os.rmdir(chunk_dir)
            except OSError: pass
        else:
            _update(task_id, 0.6, "Generating speech…")
            chunk_dir = os.path.join(OUTPUT_DIR, task_id + "_chunks")
            os.makedirs(chunk_dir, exist_ok=True)
            chunk_paths = synthesize_segments(segments, target_lang, chunk_dir, voice_key=voice, emotion=emotion)
            if not chunk_paths:
                raise RuntimeError("Synthesis produced no output chunks.")
            _update(task_id, 0.9, "Stitching audio…")
            final_path = os.path.join(OUTPUT_DIR, f"{task_id}.mp3")
            stitch_audios(chunk_paths, final_path)
            for p in chunk_paths:
                try: os.remove(p)
                except OSError: pass
            try: os.rmdir(chunk_dir)
            except OSError: pass
        # Normalize volume so audio is never silent
        try:
            import subprocess as _sp
            norm_path = final_path + ".norm.mp3"
            _sp.run(
                ["ffmpeg", "-y", "-i", final_path,
                 "-af", "loudnorm=I=-16:LRA=7:TP=-1.5",
                 "-c:a", "libmp3lame", "-q:a", "2",
                 norm_path],
                capture_output=True, timeout=60, check=True,
            )
            if os.path.getsize(norm_path) > 1000:
                os.replace(norm_path, final_path)
            else:
                try: os.remove(norm_path)
                except OSError: pass
        except Exception:
            try: os.remove(norm_path)
            except OSError: pass
        try: os.remove(input_path)
        except OSError: pass
        try: os.remove(wav_path)
        except OSError: pass
        if is_video_input and original_video:
            _update(task_id, 0.95, "Re-muxing video…")
            video_output = os.path.join(OUTPUT_DIR, f"{task_id}.mp4")
            re_mux(original_video, final_path, video_output)
            try: os.remove(final_path)
            except OSError: pass
            final_path = video_output
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed", output_path=final_path)
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")


# ─── Podcast Pipeline ────────────────────────────────────────────────────────


def run_podcast_pipeline(task_id: str) -> None:
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        script = status.get("podcast_script", [])
        target_lang = status.get("podcast_target_lang", "en")
        vc_session_id = status.get("vc_session_id", "")
        if not script:
            raise RuntimeError("No podcast script found in task.")
        _update(task_id, 0.1, "Generating podcast turns…")
        chunk_dir = os.path.join(OUTPUT_DIR, task_id + "_podcast")
        os.makedirs(chunk_dir, exist_ok=True)
        all_chunks = []
        total = len(script)
        for i, turn in enumerate(script):
            progress = 0.1 + (i / total) * 0.8
            _update(task_id, progress, f"Turn {i+1}/{total} — {turn.get('speaker', 'speaker')}")
            segments = [{"text": turn.get("text", ""), "translated_text": turn.get("text", "")}]
            voice = turn.get("voice", "default")
            # Use unique subdirectory per turn so files don't overwrite
            turn_dir = os.path.join(chunk_dir, f"turn_{i:04d}")
            os.makedirs(turn_dir, exist_ok=True)

            # Handle cloned voices (XTTS) vs regular edge-tts voices
            if voice.startswith("clone_"):
                voice_id = voice[len("clone_"):]
                text = turn.get("text", "")
                xtts_output = os.path.join(turn_dir, "cloned.mp3")
                from backend.vc import synthesize_with_cloned_voice
                ok = synthesize_with_cloned_voice(text=text, voice_id=voice_id, output_path=xtts_output, lang=target_lang, session_id=vc_session_id or None, task_id=task_id)
                if ok and os.path.getsize(xtts_output) > 100:
                    chunk_paths = [xtts_output]
                else:
                    # Fallback: synthesize as edge-tts with default voice
                    fallback_segments = [{"text": text, "translated_text": text}]
                    chunk_paths = synthesize_segments(
                        fallback_segments, target_lang, turn_dir, voice_key="default", emotion="neutral"
                    )
            else:
                segments = [{"text": turn.get("text", ""), "translated_text": turn.get("text", "")}]
                chunk_paths = synthesize_segments(
                    segments, target_lang, turn_dir, voice_key=voice, emotion="neutral"
                )
            all_chunks.extend(chunk_paths)
        if not all_chunks:
            raise RuntimeError("Podcast synthesis produced no output.")
        _update(task_id, 0.9, "Stitching podcast audio…")
        final_path = os.path.join(OUTPUT_DIR, f"{task_id}.mp3")
        stitch_audios(all_chunks, final_path)
        for p in all_chunks:
            try: os.remove(p)
            except OSError: pass
        # Clean up turn subdirectories
        turn_idx = 0
        while True:
            td = os.path.join(chunk_dir, f"turn_{turn_idx:04d}")
            if os.path.isdir(td):
                try: os.rmdir(td)
                except OSError: pass
                turn_idx += 1
            else:
                break
        try: os.rmdir(chunk_dir)
        except OSError: pass
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed", output_path=final_path)
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")


# ─── Video Dubbing Pipeline ──────────────────────────────────────────────────


def run_dub_pipeline(task_id: str) -> None:
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        video_path = status.get("file_path", "")
        source_lang = status.get("source_lang", "auto")
        target_lang = status.get("target_lang", "en")
        voice = status.get("voice", "default")
        vc_session_id = status.get("vc_session_id", "")
        from backend.dubbing import DubbingPipeline
        pipeline = DubbingPipeline()
        output_path = pipeline.dub_video(video_path, source_lang, target_lang, voice, vc_session_id, task_id)
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed", output_path=output_path)
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")


# ─── Emotion STT Pipeline ────────────────────────────────────────────────────


def run_emotion_stt_pipeline(task_id: str) -> None:
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        audio_path = status.get("file_path", "")
        if not audio_path or not os.path.isfile(audio_path):
            raise RuntimeError(f"Audio file not found: {audio_path}")
        _update(task_id, 0.3, "Transcribing with emotion analysis…")
        from backend.emotion_stt import EmotionSTT
        stt = EmotionSTT()
        result = stt.transcribe_with_emotion(audio_path)
        emotion_counts = {}
        for seg in result.get("segments", []):
            em = seg.get("emotion", "neutral")
            emotion_counts[em] = emotion_counts.get(em, 0) + 1
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed", stt_result=result, stt_emotion_breakdown=emotion_counts)
        try: os.remove(audio_path)
        except OSError: pass
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")


# ─── Audio Face Swap Pipeline ────────────────────────────────────────────────


def run_face_swap_pipeline(task_id: str) -> None:
    try:
        status = TaskManager.get_status(task_id)
        if status is None:
            raise RuntimeError(f"Unknown task: {task_id}")
        source_path = status.get("file_path", "")
        content_path = status.get("fs_content_path", "")
        if not source_path or not os.path.isfile(source_path):
            raise RuntimeError(f"Source audio not found: {source_path}")
        if not content_path or not os.path.isfile(content_path):
            raise RuntimeError(f"Content audio not found: {content_path}")
        _update(task_id, 0.3, "Analyzing source prosody…")
        from backend.face_swap import AudioFaceSwap
        swapper = AudioFaceSwap()
        prosody = swapper.analyze_prosody(source_path)
        _update(task_id, 0.6, "Applying prosody to content…")
        output_path = os.path.join(OUTPUT_DIR, f"{task_id}_faceswap.wav")
        swapper.apply_prosody(prosody, content_path, output_path)
        import subprocess
        mp3_path = os.path.join(OUTPUT_DIR, f"{task_id}.mp3")
        try:
            subprocess.run(["ffmpeg", "-y", "-i", output_path, "-c:a", "libmp3lame", "-q:a", "2", mp3_path], capture_output=True, timeout=30, check=True)
        except Exception:
            mp3_path = output_path
        _update(task_id, 1.0, "Complete")
        TaskManager.update_status(task_id, status="completed", output_path=mp3_path)
        try: os.remove(source_path)
        except OSError: pass
        try: os.remove(content_path)
        except OSError: pass
        try: os.remove(output_path)
        except OSError: pass
    except Exception as exc:
        tb = traceback.format_exc()
        TaskManager.update_status(task_id, status="failed", error=f"{exc}\n{tb}")
