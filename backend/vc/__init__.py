"""
AudioLingua — Voice Cloning Module (OpenVoice V2)

Replaces the old XTTS-v2 backend with OpenVoice V2 + MeloTTS.
~1 GB RAM, ~125 MB model, runs on CPU.
Supports: English, Spanish, French, Chinese, Japanese, Korean.

Session-isolated: one visitor never sees another's clones.
Stale sessions older than TTL_HOURS are auto-cleaned.
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid

import torch

from backend.config import VOICE_CLONE_DIR, VOICE_CLONE_TTL_HOURS

logger = logging.getLogger("uvicorn")

# ---------------------------------------------------------------------------
# Fix unidic.DICDIR for MeCab (runs inside server process)
# ---------------------------------------------------------------------------
def _fix_unidic():
    """Ensure unidic.DICDIR is available for MeCab.

    unidic-lite sometimes fails to expose the DICDIR attribute
    on newer pip versions, causing:
      module 'unidic' has no attribute 'DICDIR'
    """
    import site as _site
    _pkg_dir = _site.getsitepackages()[0]
    _dicdir = os.path.join(_pkg_dir, "unidic", "dicdir")

    # Symlink unidic/dicdir → unidic_lite/dicdir if needed
    if not os.path.isdir(_dicdir):
        _lite_dir = os.path.join(_pkg_dir, "unidic_lite")
        _src = os.path.join(_lite_dir, "dicdir")
        if os.path.isdir(_src):
            os.makedirs(os.path.dirname(_dicdir), exist_ok=True)
            try:
                os.symlink(_src, _dicdir)
            except (OSError, FileExistsError):
                shutil.copytree(_src, _dicdir, dirs_exist_ok=True)

    # Fix the module attribute
    try:
        import unidic as _unidic_mod
        if not hasattr(_unidic_mod, 'DICDIR'):
            if os.path.isdir(_dicdir):
                _unidic_mod.DICDIR = _dicdir
            else:
                _unidic_mod.DICDIR = os.path.join(_pkg_dir, "unidic", "dicdir")
    except ImportError:
        try:
            import unidic_lite as _unidic_lite_mod
            sys.modules['unidic'] = _unidic_lite_mod
        except ImportError:
            pass

_fix_unidic()

# ---------------------------------------------------------------------------
# Add lib/ directory to path for bundled OpenVoice + MeloTTS source
# ---------------------------------------------------------------------------
_LIB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lib")
if os.path.isdir(_LIB_DIR) and _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

# ---------------------------------------------------------------------------
# OpenVoice V2 model paths (relative to project root)
# ---------------------------------------------------------------------------
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_OV_DIR = os.path.join(_PROJECT_ROOT, "models", "openvoice_v2")
_CONVERTER_DIR = os.path.join(_OV_DIR, "converter")
_BASE_SES_DIR = os.path.join(_OV_DIR, "base_speakers", "ses")

# ---------------------------------------------------------------------------
# Lazy-loaded singletons
# ---------------------------------------------------------------------------
_tcc = None          # ToneColorConverter instance
_tcc_lock = threading.Lock()
_tcc_loaded = False
_tcc_error = ""

_melo_en = None      # MeloTTS EN instance
_melo_en_lock = threading.Lock()
_melo_en_loaded = False
_melo_last_error = ""  # Stores last MeloTTS load error for user display
_melo_cache = {}       # Cache for all MeloTTS models (EN + others)

# ---------------------------------------------------------------------------
# Supported languages and their corresponding source speaker embeddings
# ---------------------------------------------------------------------------
SUPPORTED_LANGUAGES = {
    "en": {
        "name": "English",
        "flag": "🇬🇧",
        "accents": ["US", "UK", "Australian", "Indian", "Default"],
        "melo_code": "EN",
        "ses": {
            "en-us": "en-us.pth",
            "en-au": "en-au.pth",
            "en-br": "en-br.pth",
            "en-india": "en-india.pth",
            "en-default": "en-default.pth",
            "en-newest": "en-newest.pth",
        },
    },
    "es": {
        "name": "Spanish",
        "flag": "🇪🇸",
        "accents": ["Default"],
        "melo_code": "ES",
        "ses": {"es": "es.pth"},
    },
    "fr": {
        "name": "French",
        "flag": "🇫🇷",
        "accents": ["Default"],
        "melo_code": "FR",
        "ses": {"fr": "fr.pth"},
    },
    "zh": {
        "name": "Chinese",
        "flag": "🇨🇳",
        "accents": ["Default"],
        "melo_code": "ZH",
        "ses": {"zh": "zh.pth"},
    },
    "ja": {
        "name": "Japanese",
        "flag": "🇯🇵",
        "accents": ["Default"],
        "melo_code": "JP",
        "ses": {"jp": "jp.pth"},
    },
    "ko": {
        "name": "Korean",
        "flag": "🇰🇷",
        "accents": ["Default"],
        "melo_code": "KR",
        "ses": {"kr": "kr.pth"},
    },
}

MELO_TO_CANON = {
    "EN": "en", "EN_NEWEST": "en",
    "ES": "es", "FR": "fr",
    "ZH": "zh", "JP": "ja", "KR": "ko",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_source_se_path(lang: str, accent: str = "default") -> str | None:
    """Return path to the source speaker embedding for a given language/accent."""
    info = SUPPORTED_LANGUAGES.get(lang)
    if not info:
        return None
    ses_map = info["ses"]
    accent_key = f"{lang}-{accent}" if accent != "default" else f"{lang}-default"
    if accent_key in ses_map:
        return os.path.join(_BASE_SES_DIR, ses_map[accent_key])
    first = next(iter(ses_map.values()))
    return os.path.join(_BASE_SES_DIR, first)


# ---------------------------------------------------------------------------
# Model loading (lazy, thread-safe)
# ---------------------------------------------------------------------------

def load_tone_color_converter() -> bool:
    """Load the ToneColorConverter model. Returns True on success."""
    global _tcc, _tcc_loaded, _tcc_error

    if _tcc_loaded and _tcc is not None:
        return True

    with _tcc_lock:
        if _tcc is not None:
            return True

        config_path = os.path.join(_CONVERTER_DIR, "config.json")
        ckpt_path = os.path.join(_CONVERTER_DIR, "checkpoint.pth")

        if not os.path.isfile(config_path) or not os.path.isfile(ckpt_path):
            _tcc_error = "OpenVoice V2 checkpoints not found. Run download script."
            logger.error(_tcc_error)
            return False

        try:
            logger.info("Loading OpenVoice V2 ToneColorConverter...")
            from openvoice.api import ToneColorConverter
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            _tcc = ToneColorConverter(config_path, device=device)
            _tcc.load_ckpt(ckpt_path)
            _tcc_loaded = True
            _tcc_error = ""
            logger.info(f"OpenVoice V2 ToneColorConverter loaded (device={device})")
            return True
        except Exception as exc:
            _tcc = None
            _tcc_loaded = False
            _tcc_error = str(exc)
            logger.error(f"OpenVoice V2 load failed: {_tcc_error}")
            return False


def load_melo_tts(lang: str = "EN"):
    """Load the MeloTTS model for a given language. Returns the model on success, None on failure."""
    global _melo_en, _melo_en_loaded, _melo_last_error, _melo_cache

    key = lang.upper()

    # Check cache first
    if key in _melo_cache:
        return _melo_cache[key]

    if key.startswith("EN"):
        if _melo_en is not None and _melo_en_loaded:
            return _melo_en
        with _melo_en_lock:
            if _melo_en is not None and _melo_en_loaded:
                return _melo_en
            try:
                logger.info(f"Loading MeloTTS {key}...")
                from melo.api import TTS
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
                _melo_en = TTS(language=key, device=device)
                _melo_en_loaded = True
                _melo_cache[key] = _melo_en
                logger.info(f"MeloTTS {key} loaded (device={device})")
                return _melo_en
            except Exception as exc:
                _melo_last_error = str(exc)
                _melo_en = None
                logger.error(f"MeloTTS {key} load failed: {_melo_last_error}")
                return None
    else:
        try:
            from melo.api import TTS
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            logger.info(f"Loading MeloTTS {key} (non-English)...")
            model = TTS(language=key, device=device)
            _melo_cache[key] = model
            logger.info(f"MeloTTS {key} loaded (device={device})")
            return model
        except Exception as exc:
            _melo_last_error = str(exc)
            logger.error(f"MeloTTS {key} load failed: {_melo_last_error}")
            return None


def _extract_voice_embedding(audio_path: str, output_path: str) -> bool:
    """Extract a speaker embedding from reference audio using OpenVoice.

    Parameters
    ----------
    audio_path : str
        Path to reference WAV audio.
    output_path : str
        Path to save the .pth embedding file.

    Returns
    -------
    bool
        True if extraction succeeded.
    """
    if not load_tone_color_converter():
        return False
    try:
        se = _tcc.extract_se([audio_path])
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        torch.save(se.cpu(), output_path)
        return True
    except Exception as exc:
        logger.error(f"OpenVoice extract_se failed: {exc}")
        return False


# ---------------------------------------------------------------------------
# Session lifecycle
# ---------------------------------------------------------------------------

def _session_dir(session_id: str) -> str:
    """Get the directory for a given session."""
    return os.path.join(VOICE_CLONE_DIR, session_id)


def _voice_dir(session_id: str, voice_id: str) -> str:
    """Get the directory for a specific voice within a session."""
    return os.path.join(_session_dir(session_id), voice_id)


def _init_session(session_id: str):
    """Ensure session directory exists with a timestamp marker."""
    sdir = _session_dir(session_id)
    os.makedirs(sdir, exist_ok=True)
    marker = os.path.join(sdir, ".session")
    with open(marker, "w") as f:
        f.write(str(time.time()))


def _session_last_active(session_id: str) -> float | None:
    """Return last-activity timestamp for a session, or None."""
    marker = os.path.join(_session_dir(session_id), ".session")
    if os.path.isfile(marker):
        try:
            with open(marker) as f:
                return float(f.read().strip())
        except (ValueError, OSError):
            pass
    return None


def _touch_session(session_id: str):
    """Update the session activity timestamp."""
    marker = os.path.join(_session_dir(session_id), ".session")
    try:
        with open(marker, "w") as f:
            f.write(str(time.time()))
    except OSError:
        pass


def list_sessions() -> list[str]:
    """Return all known session IDs (active + expired)."""
    os.makedirs(VOICE_CLONE_DIR, exist_ok=True)
    return [
        entry.name
        for entry in os.scandir(VOICE_CLONE_DIR)
        if entry.is_dir()
    ]


def cleanup_expired_sessions() -> int:
    """Delete sessions older than TTL_HOURS. Returns count of removed sessions."""
    now = time.time()
    ttl_sec = VOICE_CLONE_TTL_HOURS * 3600
    removed = 0
    for sid in list_sessions():
        last = _session_last_active(sid)
        if last is not None and (now - last) > ttl_sec:
            sdir = _session_dir(sid)
            try:
                shutil.rmtree(sdir)
                removed += 1
            except OSError:
                pass
    for entry in os.scandir(VOICE_CLONE_DIR):
        if entry.is_dir():
            marker = os.path.join(entry.path, ".session")
            if not os.path.isfile(marker):
                try:
                    shutil.rmtree(entry.path)
                    removed += 1
                except OSError:
                    pass
    return removed


# ---------------------------------------------------------------------------
# Voice profile management (scoped to session)
# ---------------------------------------------------------------------------

def list_voices(session_id: str) -> list[dict]:
    """Return all registered voice clone profiles for one session."""
    sdir = _session_dir(session_id)
    if not os.path.isdir(sdir):
        return []
    _touch_session(session_id)
    voices = []
    for entry in os.scandir(sdir):
        if entry.is_dir() and not entry.name.startswith("."):
            meta_path = os.path.join(entry.path, "meta.json")
            if os.path.isfile(meta_path):
                with open(meta_path) as f:
                    meta = json.load(f)
                meta["id"] = entry.name
                voices.append(meta)
    return sorted(voices, key=lambda v: v.get("created_at", ""))


def _get_voice_profile(voice_id_or_session: str, voice_id: str | None = None) -> dict | None:
    """Get a voice profile by ID (session-scoped)."""
    if voice_id is not None:
        session_id = voice_id_or_session
        vdir = _voice_dir(session_id, voice_id)
        meta_path = os.path.join(vdir, "meta.json")
        if os.path.isfile(meta_path):
            _touch_session(session_id)
            with open(meta_path) as f:
                meta = json.load(f)
            meta["id"] = voice_id
            meta["dir"] = vdir
            return meta
        return None
    else:
        voice_id = voice_id_or_session
        vdir = os.path.join(VOICE_CLONE_DIR, voice_id)
        meta_path = os.path.join(vdir, "meta.json")
        if os.path.isfile(meta_path):
            with open(meta_path) as f:
                meta = json.load(f)
            meta["id"] = voice_id
            meta["dir"] = vdir
            return meta
        return None


def register_voice(name: str, audio_path: str, session_id: str, lang: str = "en") -> str:
    """Register a new voice clone under the given session.

    Saves the reference audio AND extracts a speaker embedding via OpenVoice.

    Parameters
    ----------
    name : str
        Human-readable name for this voice profile.
    audio_path : str
        Path to the reference WAV audio file (speaker's voice sample).
    session_id : str
        Session ID to scope the voice under.
    lang : str
        ISO language code of the reference audio content.

    Returns
    -------
    str
        Unique voice profile ID, or empty string on failure.
    """
    # Validate language
    if lang not in SUPPORTED_LANGUAGES:
        logger.warning(f"Unsupported voice clone language: {lang}")
        return ""
    _init_session(session_id)
    voice_id = uuid.uuid4().hex[:12]
    vdir = _voice_dir(session_id, voice_id)
    os.makedirs(vdir, exist_ok=True)

    ref_path = os.path.join(vdir, "reference.wav")
    if audio_path != ref_path:
        try:
            shutil.copy2(audio_path, ref_path)
        except OSError as exc:
            logger.error(f"Failed to copy reference audio: {exc}")
            return ""

    # Preprocess reference audio: trim silence + normalize volume
    try:
        trimmed_path = ref_path + ".trimmed.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", ref_path,
             "-af", "silenceremove=start_periods=1:start_duration=0.2:start_threshold=-50dB,"
                    "silenceremove=stop_periods=1:stop_duration=0.2:stop_threshold=-50dB,"
                    "loudnorm=I=-16:LRA=7:TP=-1.5",
             "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
             trimmed_path],
            capture_output=True, check=True, timeout=60,
        )
        if os.path.getsize(trimmed_path) > 1000:
            os.replace(trimmed_path, ref_path)
    except Exception:
        try:
            os.remove(trimmed_path)
        except OSError:
            pass

    # Check reference audio has sufficient content
    try:
        dur_result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", ref_path],
            capture_output=True, text=True, timeout=15, check=True,
        )
        ref_duration = float(dur_result.stdout.strip())
    except Exception:
        ref_duration = 0.0

    # Extract speaker embedding via OpenVoice
    embed_path = os.path.join(vdir, "speaker.pth")
    embedding_ok = _extract_voice_embedding(ref_path, embed_path)
    if not embedding_ok:
        logger.warning(f"OpenVoice embedding extraction failed for voice '{name}'; "
                       "synthesis will fall back to base MeloTTS voice.")

    from datetime import datetime
    meta = {
        "name": name,
        "language": lang,
        "created_at": datetime.now().isoformat(),
        "has_embedding": embedding_ok,
    }
    with open(os.path.join(vdir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)

    _touch_session(session_id)
    return voice_id


def delete_voice(session_id: str, voice_id: str) -> bool:
    """Delete a voice profile by ID + session. Returns True if deleted."""
    vdir = _voice_dir(session_id, voice_id)
    if os.path.isdir(vdir):
        shutil.rmtree(vdir)
        _touch_session(session_id)
        return True
    return False


def delete_session(session_id: str) -> bool:
    """Delete ALL voices for a session. Returns True if deleted."""
    sdir = _session_dir(session_id)
    if os.path.isdir(sdir):
        shutil.rmtree(sdir)
        return True
    return False


# ---------------------------------------------------------------------------
# Voice cloning synthesis (OpenVoice V2)
# ---------------------------------------------------------------------------

def synthesize_with_cloned_voice(
    text: str,
    voice_id: str,
    output_path: str,
    lang: str = "en",
    session_id: str | None = None,
    task_id: str | None = None,
    accent: str = "default",
    speed: float = 1.0,
) -> bool:
    """Synthesize text using a cloned voice profile via OpenVoice V2.

    Two-step process:
      1. Generate base audio in the target language using MeloTTS
      2. Convert the voice to match the cloned speaker embedding

    Parameters
    ----------
    text : str
        Text to speak.
    voice_id : str
        Registered voice profile ID.
    output_path : str
        Path to write the output WAV/MP3 file.
    lang : str
        Target language code (en, es, fr, zh, ja, ko).
    session_id : str | None
        Session that owns this voice. If None, uses backward-compat root lookup.
    task_id : str | None
        Optional task ID for storing error state.
    accent : str
        Accent for English (default, us, uk, au, india).
    speed : float
        Speaking speed (1.0 = normal).

    Returns
    -------
    bool
        True if synthesis succeeded.
    """
    # 1. Load ToneColorConverter
    if not load_tone_color_converter():
        err_msg = "OpenVoice V2 model failed to load"
        if _tcc_error:
            err_msg += f": {_tcc_error}"
        logger.error(err_msg)
        if task_id:
            _store_task_error(task_id, err_msg)
        return False

    # 2. Look up voice profile
    if session_id:
        profile = _get_voice_profile(session_id, voice_id)
    else:
        profile = _get_voice_profile(voice_id)
    if not profile:
        logger.error(f"Voice profile not found: {voice_id}")
        return False

    # Check language mismatch — warn if voice was registered for a different language
    registered_lang = profile.get("language", "")
    if registered_lang and registered_lang != lang:
        supported_names = {c: info["name"] for c, info in SUPPORTED_LANGUAGES.items()}
        reg_name = supported_names.get(registered_lang, registered_lang.upper())
        target_name = supported_names.get(lang, lang.upper())
        warning_msg = (
            f"⚠️ Voice '{profile.get('name', voice_id)}' was registered for "
            f"{reg_name} but you're using it for {target_name}. "
            f"Quality may be reduced — best results when using the same language."
        )
        logger.warning(warning_msg)
        if task_id:
            _store_task_warning(task_id, warning_msg)

    vdir = profile.get("dir", "")
    embed_path = os.path.join(vdir, "speaker.pth") if vdir else ""
    ref_path = os.path.join(vdir, "reference.wav") if vdir else ""

    # 3. Determine MeloTTS language code
    melo_code = SUPPORTED_LANGUAGES.get(lang, {}).get("melo_code", "EN")

    # 4. Get source speaker embedding for the target language
    se_path = _get_source_se_path(lang, accent)
    if not se_path or not os.path.isfile(se_path):
        logger.error(f"Source speaker embedding not found for {lang}/{accent}")
        return False

    # 5. Load target speaker embedding
    if os.path.isfile(embed_path):
        target_se_tensor = torch.load(embed_path, map_location="cpu")
    else:
        logger.warning(f"No speaker embedding found for {voice_id}, using source voice")
        target_se_tensor = torch.load(se_path, map_location="cpu")

    source_se = torch.load(se_path, map_location="cpu")
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    source_se = source_se.to(device)
    target_se_tensor = target_se_tensor.to(device)

    # 6. Step 1: Generate base audio with MeloTTS
    try:
        model = load_melo_tts(melo_code)
        if model is None:
            msg = f"Failed to load MeloTTS for {melo_code}"
            if _melo_last_error:
                msg += f": {_melo_last_error}"
            logger.error(msg)
            if task_id:
                _store_task_error(task_id, msg)
            return False

        tmp_base = output_path + ".base_tmp.wav"
        speaker_ids = model.hps.data.spk2id
        speaker_key = list(speaker_ids.keys())[0]
        # Try with speed param first; fallback without it for some MeloTTS versions
        try:
            model.tts_to_file(text, speaker_ids[speaker_key], tmp_base, speed=speed)
        except Exception:
            # Some non-English MeloTTS versions don't support speed as kwarg
            model.tts_to_file(text, speaker_ids[speaker_key], tmp_base)

        if not os.path.isfile(tmp_base) or os.path.getsize(tmp_base) < 100:
            logger.error("MeloTTS base audio too small or missing")
            return False

        # Ensure base audio has correct format (16kHz mono WAV) for OpenVoice
        converted_base = tmp_base + ".converted.wav"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", tmp_base,
                 "-ar", "16000", "-ac", "1", "-sample_fmt", "s16",
                 converted_base],
                capture_output=True, check=True, timeout=30,
            )
            if os.path.getsize(converted_base) > 100:
                os.replace(converted_base, tmp_base)
        except Exception:
            try:
                os.remove(converted_base)
            except OSError:
                pass
    except Exception as exc:
        err_msg = f"MeloTTS synthesis failed: {exc}"
        logger.error(err_msg)
        if task_id:
            _store_task_error(task_id, err_msg)
        return False

    # 7. Step 2: Convert voice using ToneColorConverter
    try:
        _tcc.convert(
            audio_src_path=tmp_base,
            src_se=source_se,
            tgt_se=target_se_tensor,
            output_path=output_path,
            message="AudioLingua",
        )
        try:
            os.remove(tmp_base)
        except OSError:
            pass
        success = os.path.getsize(output_path) > 100
        if not success:
            logger.error("OpenVoice converted audio too small")
        if session_id:
            _touch_session(session_id)
        return success
    except Exception as exc:
        err_msg = f"OpenVoice voice conversion failed: {exc}"
        logger.error(err_msg)
        if task_id:
            _store_task_error(task_id, err_msg)
        return False


def _store_task_error(task_id: str, msg: str):
    """Store an error message in the task state for user-facing display."""
    try:
        from backend.pipeline.task_manager import TaskManager
        TaskManager.update_status(task_id, _vc_error=msg)
    except Exception:
        pass


def _store_task_warning(task_id: str, msg: str):
    """Store a warning message in the task state for user-facing display."""
    try:
        from backend.pipeline.task_manager import TaskManager
        TaskManager.update_status(task_id, warning=msg)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Backward-compat status / inspection
# ---------------------------------------------------------------------------

def is_xtts_loaded() -> bool:
    """Return True if the OpenVoice V2 ToneColorConverter is loaded.

    Named is_xtts_loaded for backward compatibility with API routes.
    """
    return _tcc_loaded and _tcc is not None


def get_vc_status() -> dict:
    """Return status of the voice cloning module."""
    return {
        "available": _checkpoints_exist(),
        "loaded": _tcc_loaded,
        "error": _tcc_error,
        "languages": list(SUPPORTED_LANGUAGES.keys()),
        "engine": "openvoice_v2",
    }


def _checkpoints_exist() -> bool:
    config_path = os.path.join(_CONVERTER_DIR, "config.json")
    ckpt_path = os.path.join(_CONVERTER_DIR, "checkpoint.pth")
    return os.path.isfile(config_path) and os.path.isfile(ckpt_path)
