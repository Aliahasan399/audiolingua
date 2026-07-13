"""AudioLingua — Language Definitions

Maps ISO 639-1 language codes to display metadata, NLLB codes for
Meta's No Language Left Behind models, and edge-tts voice identifiers
for both male and female voices.
"""

LANGUAGES = {
    "en": {
        "name": "English", "flag": "🇬🇧", "nllb_code": "eng_Latn",
        "edge_voice": "en-US-JennyNeural", "edge_voice_male": "en-US-GuyNeural",
    },
    "es": {
        "name": "Spanish", "flag": "🇪🇸", "nllb_code": "spa_Latn",
        "edge_voice": "es-ES-ElviraNeural", "edge_voice_male": "es-ES-AlvaroNeural",
    },
    "fr": {
        "name": "French", "flag": "🇫🇷", "nllb_code": "fra_Latn",
        "edge_voice": "fr-FR-DeniseNeural", "edge_voice_male": "fr-FR-HenriNeural",
    },
    "de": {
        "name": "German", "flag": "🇩🇪", "nllb_code": "deu_Latn",
        "edge_voice": "de-DE-KatjaNeural", "edge_voice_male": "de-DE-ConradNeural",
    },
    "it": {
        "name": "Italian", "flag": "🇮🇹", "nllb_code": "ita_Latn",
        "edge_voice": "it-IT-ElsaNeural", "edge_voice_male": "it-IT-DiegoNeural",
    },
    "pt": {
        "name": "Portuguese", "flag": "🇵🇹", "nllb_code": "por_Latn",
        "edge_voice": "pt-BR-FranciscaNeural", "edge_voice_male": "pt-BR-AntonioNeural",
    },
    "ru": {
        "name": "Russian", "flag": "🇷🇺", "nllb_code": "rus_Cyrl",
        "edge_voice": "ru-RU-SvetlanaNeural", "edge_voice_male": "ru-RU-DmitryNeural",
    },
    "ja": {
        "name": "Japanese", "flag": "🇯🇵", "nllb_code": "jpn_Jpan",
        "edge_voice": "ja-JP-NanamiNeural", "edge_voice_male": "ja-JP-KeitaNeural",
    },
    "ko": {
        "name": "Korean", "flag": "🇰🇷", "nllb_code": "kor_Hang",
        "edge_voice": "ko-KR-SunHiNeural", "edge_voice_male": "ko-KR-InJoonNeural",
    },
    "zh": {
        "name": "Chinese (Simplified)", "flag": "🇨🇳", "nllb_code": "zho_Hans",
        "edge_voice": "zh-CN-XiaoxiaoNeural", "edge_voice_male": "zh-CN-YunxiNeural",
    },
    "ar": {
        "name": "Arabic", "flag": "🇸🇦", "nllb_code": "ara_Arab",
        "edge_voice": "ar-SA-ZariyahNeural", "edge_voice_male": "ar-SA-HamedNeural",
    },
    "hi": {
        "name": "Hindi", "flag": "🇮🇳", "nllb_code": "hin_Deva",
        "edge_voice": "hi-IN-SwaraNeural", "edge_voice_male": "hi-IN-MadhurNeural",
    },
    "bn": {
        "name": "Bengali", "flag": "🇧🇩", "nllb_code": "ben_Beng",
        "edge_voice": "bn-IN-TanishaaNeural", "edge_voice_male": "bn-IN-BashkarNeural",
    },
    "tr": {
        "name": "Turkish", "flag": "🇹🇷", "nllb_code": "tur_Latn",
        "edge_voice": "tr-TR-EmelNeural", "edge_voice_male": "tr-TR-AhmetNeural",
    },
    "nl": {
        "name": "Dutch", "flag": "🇳🇱", "nllb_code": "nld_Latn",
        "edge_voice": "nl-NL-ColetteNeural", "edge_voice_male": "nl-NL-MaartenNeural",
    },
    "pl": {
        "name": "Polish", "flag": "🇵🇱", "nllb_code": "pol_Latn",
        "edge_voice": "pl-PL-ZofiaNeural", "edge_voice_male": "pl-PL-MarekNeural",
    },
    "sv": {
        "name": "Swedish", "flag": "🇸🇪", "nllb_code": "swe_Latn",
        "edge_voice": "sv-SE-SofieNeural", "edge_voice_male": "sv-SE-MattiasNeural",
    },
    "da": {
        "name": "Danish", "flag": "🇩🇰", "nllb_code": "dan_Latn",
        "edge_voice": "da-DK-ChristelNeural", "edge_voice_male": "da-DK-JeppeNeural",
    },
    "fi": {
        "name": "Finnish", "flag": "🇫🇮", "nllb_code": "fin_Latn",
        "edge_voice": "fi-FI-NooraNeural", "edge_voice_male": "fi-FI-HarriNeural",
    },
    "el": {
        "name": "Greek", "flag": "🇬🇷", "nllb_code": "ell_Grek",
        "edge_voice": "el-GR-AthinaNeural", "edge_voice_male": "el-GR-NestorasNeural",
    },
    "he": {
        "name": "Hebrew", "flag": "🇮🇱", "nllb_code": "heb_Hebr",
        "edge_voice": "he-IL-HilaNeural", "edge_voice_male": "he-IL-AvriNeural",
    },
    "th": {
        "name": "Thai", "flag": "🇹🇭", "nllb_code": "tha_Thai",
        "edge_voice": "th-TH-PremwadeeNeural", "edge_voice_male": "th-TH-NiwatNeural",
    },
    "vi": {
        "name": "Vietnamese", "flag": "🇻🇳", "nllb_code": "vie_Latn",
        "edge_voice": "vi-VN-HoaiMyNeural", "edge_voice_male": "vi-VN-NamMinhNeural",
    },
    "id": {
        "name": "Indonesian", "flag": "🇮🇩", "nllb_code": "ind_Latn",
        "edge_voice": "id-ID-GadisNeural", "edge_voice_male": "id-ID-ArdiNeural",
    },
    "ms": {
        "name": "Malay", "flag": "🇲🇾", "nllb_code": "msa_Latn",
        "edge_voice": "ms-MY-YasminNeural", "edge_voice_male": "ms-MY-OsmanNeural",
    },
    "ro": {
        "name": "Romanian", "flag": "🇷🇴", "nllb_code": "ron_Latn",
        "edge_voice": "ro-RO-AlinaNeural", "edge_voice_male": "ro-RO-EmilNeural",
    },
    "cs": {
        "name": "Czech", "flag": "🇨🇿", "nllb_code": "ces_Latn",
        "edge_voice": "cs-CZ-VlastaNeural", "edge_voice_male": "cs-CZ-AntoninNeural",
    },
    "hu": {
        "name": "Hungarian", "flag": "🇭🇺", "nllb_code": "hun_Latn",
        "edge_voice": "hu-HU-NoemiNeural", "edge_voice_male": "hu-HU-TamasNeural",
    },
    "uk": {
        "name": "Ukrainian", "flag": "🇺🇦", "nllb_code": "ukr_Cyrl",
        "edge_voice": "uk-UA-PolinaNeural", "edge_voice_male": "uk-UA-OstapNeural",
    },
}

SUPPORTED_LANGUAGES = list(LANGUAGES.keys())
LANG_NAMES = {k: v["name"] for k, v in LANGUAGES.items()}
