from . import cleaned_text_to_sequence
import copy
import importlib


def _get_lang_module(language):
    """Lazy-load language module only when needed."""
    _module_map = {
        "ZH": "melo.text.chinese",
        "JP": "melo.text.japanese",
        "EN": "melo.text.english",
        "ZH_MIX_EN": "melo.text.chinese_mix",
        "KR": "melo.text.korean",
        "FR": "melo.text.french",
        "SP": "melo.text.spanish",
        "ES": "melo.text.spanish",
    }
    module_name = _module_map.get(language)
    if module_name is None:
        raise ValueError(f"Unsupported language: {language}")
    return importlib.import_module(module_name)


def clean_text(text, language):
    language_module = _get_lang_module(language)
    norm_text = language_module.text_normalize(text)
    phones, tones, word2ph = language_module.g2p(norm_text)
    return norm_text, phones, tones, word2ph


def clean_text_bert(text, language, device=None):
    language_module = _get_lang_module(language)
    norm_text = language_module.text_normalize(text)
    phones, tones, word2ph = language_module.g2p(norm_text)

    word2ph_bak = copy.deepcopy(word2ph)
    for i in range(len(word2ph)):
        word2ph[i] = word2ph[i] * 2
    word2ph[0] += 1
    bert = language_module.get_bert_feature(norm_text, word2ph, device=device)

    return norm_text, phones, tones, word2ph_bak, bert


def text_to_sequence(text, language):
    norm_text, phones, tones, word2ph = clean_text(text, language)
    return cleaned_text_to_sequence(phones, tones, language)


if __name__ == "__main__":
    pass
