"""
AudioLingua — OpenVoice V2 Voice Cloning Module

Lighter alternative to XTTS-v2 (~1 GB RAM, ~125 MB model).
Supports 6 languages natively via MeloTTS:
  English, Spanish, French, Chinese, Japanese, Korean

Works on CPU — no GPU required.
Uses ToneColorConverter to apply cloned voice characteristics.
"""

import os
import threading
import sys
import torch
import logging

logger = logging.getLogger("uvicorn")

# ---------------------------------------------------------------------------
# Add lib/ directory to path for bundled OpenVoice + MeloTTS source
# ---------------------------------------------------------------------------
_LIB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib")
if os.path.isdir(_LIB_DIR) and _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

# ---------------------------------------------------------------------------
# OpenVoice V2 model paths (relative to project root)
# ---------------------------------------------------------------------------
_OV_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "models",
    "openvoice_v2",
)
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

# Map MeloTTS language codes to our canonical codes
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
    # Try exact match
    if accent_key in ses_map:
        return os.path.join(_BASE_SES_DIR, ses_map[accent_key])
    # Fallback to first available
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


def load_melo_tts(lang: str = "EN") -> bool:
    """Load the MeloTTS model for a given language. Returns True on success."""
    global _melo_en, _melo_en_loaded

    # Currently we only cache English; other languages can be loaded on demand
    key = lang.upper()
    if key.startswith("EN"):
        if _melo_en is not None:
            return True
        with _melo_en_lock:
            if _melo_en is not None:
                return True
            try:
                logger.info(f"Loading MeloTTS {key}...")
                from melo.api import TTS
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
                _melo_en = TTS(language=key, device=device)
                _melo_en_loaded = True
                logger.info(f"MeloTTS {key} loaded (device={device})")
                return True
            except Exception as exc:
                logger.error(f"MeloTTS {key} load failed: {exc}")
                return False
    else:
        # For non-English languages, load on-the-fly (not cached)
        try:
            from melo.api import TTS
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            model = TTS(language=key, device=device)
            return model
        except Exception as exc:
            logger.error(f"MeloTTS {key} load failed: {exc}")
            return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def is_available() -> bool:
    """Check if OpenVoice V2 checkpoints exist."""
    config_path = os.path.join(_CONVERTER_DIR, "config.json")
    ckpt_path = os.path.join(_CONVERTER_DIR, "checkpoint.pth")
    return os.path.isfile(config_path) and os.path.isfile(ckpt_path)


def get_language_info() -> dict:
    """Return dict of languages supported for voice cloning."""
    info = {}
    for code, lang_info in SUPPORTED_LANGUAGES.items():
        info[code] = {
            "name": lang_info["name"],
            "flag": lang_info["flag"],
            "accents": lang_info["accents"],
        }
    return info


def get_status() -> dict:
    """Return status of the OpenVoice V2 module."""
    return {
        "available": is_available(),
        "loaded": _tcc_loaded,
        "error": _tcc_error,
        "languages": list(SUPPORTED_LANGUAGES.keys()),
        "language_details": get_language_info(),
    }


def extract_voice_embedding(
    audio_path: str,
    output_path: str | None = None,
) -> torch.Tensor | None:
    """Extract a voice embedding (speaker embedding) from a reference audio file.

    Parameters
    ----------
    audio_path : str
        Path to reference audio (WAV recommended).
    output_path : str or None
        If set, save the embedding .pth file here.

    Returns
    -------
    torch.Tensor or None
        The speaker embedding, or None on failure.
    """
    if not load_tone_color_converter():
        return None
    try:
        se = _tcc.extract_se([audio_path])
        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            torch.save(se.cpu(), output_path)
        return se
    except Exception as exc:
        logger.error(f"OpenVoice extract_se failed: {exc}")
        return None


def synthesize_with_cloned_voice(
    text: str,
    target_se: torch.Tensor | str,
    output_path: str,
    lang: str = "en",
    accent: str = "default",
    speed: float = 1.0,
) -> bool:
    """Synthesize text using a cloned voice via OpenVoice V2.

    This works in two steps:
      1. Generate base audio in the target language using MeloTTS
      2. Convert the voice to match the cloned (target) speaker embedding

    Parameters
    ----------
    text : str
        Text to speak.
    target_se : torch.Tensor or str
        Target speaker embedding (tensor) or path to a .pth file.
    output_path : str
        Path to write output WAV file.
    lang : str
        Target language code (en, es, fr, zh, ja, ko).
    accent : str
        Accent for English (default, us, uk, au, india).
    speed : float
        Speaking speed (1.0 = normal).

    Returns
    -------
    bool
        True if synthesis succeeded.
    """
    # Load ToneColorConverter
    if not load_tone_color_converter():
        return False

    # Determine MeloTTS language code
    melo_code = SUPPORTED_LANGUAGES.get(lang, {}).get("melo_code", "EN")

    # Get source speaker embedding
    se_path = _get_source_se_path(lang, accent)
    if not se_path or not os.path.isfile(se_path):
        logger.error(f"Source speaker embedding not found for {lang}/{accent}")
        return False

    # Load target embedding
    if isinstance(target_se, str):
        if not os.path.isfile(target_se):
            logger.error(f"Target embedding file not found: {target_se}")
            return False
        target_se_tensor = torch.load(target_se, map_location="cpu")
    else:
        target_se_tensor = target_se

    source_se = torch.load(se_path, map_location="cpu")

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    source_se = source_se.to(device)
    target_se_tensor = target_se_tensor.to(device)

    # Step 1: Generate base audio with MeloTTS
    try:
        model = load_melo_tts(melo_code)
        if model is None or model is False:
            logger.error(f"Failed to load MeloTTS for {melo_code}")
            return False

        tmp_base = output_path + ".base_tmp.wav"
        speaker_ids = model.hps.data.spk2id
        # Pick the first speaker ID (usually Default)
        speaker_key = list(speaker_ids.keys())[0]
        model.tts_to_file(text, speaker_ids[speaker_key], tmp_base, speed=speed)

        if not os.path.isfile(tmp_base) or os.path.getsize(tmp_base) < 100:
            logger.error("MeloTTS base audio too small or missing")
            return False
    except Exception as exc:
        logger.error(f"MeloTTS synthesis failed: {exc}")
        return False

    # Step 2: Convert voice using ToneColorConverter
    try:
        _tcc.convert(
            audio_src_path=tmp_base,
            src_se=source_se,
            tgt_se=target_se_tensor,
            output_path=output_path,
            message="AudioLingua",
        )
        # Cleanup temp
        try:
            os.remove(tmp_base)
        except OSError:
            pass
        success = os.path.getsize(output_path) > 100
        if not success:
            logger.error("OpenVoice converted audio too small")
        return success
    except Exception as exc:
        logger.error(f"OpenVoice voice conversion failed: {exc}")
        return False
