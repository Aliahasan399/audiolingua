"""Download MeloTTS + BERT + Whisper models (cached via huggingface_hub)."""
import os, sys

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

# MeloTTS English
print("Downloading MeloTTS English...")
from huggingface_hub import hf_hub_download

hf_hub_download(repo_id="myshell-ai/MeloTTS-English", filename="config.json")
hf_hub_download(repo_id="myshell-ai/MeloTTS-English", filename="checkpoint.pth")
print("  OK")

# BERT
print("Downloading BERT model...")
from transformers import AutoTokenizer, AutoModelForMaskedLM

AutoTokenizer.from_pretrained("bert-base-uncased")
AutoModelForMaskedLM.from_pretrained("bert-base-uncased")
print("  OK")

# Whisper
print("Downloading Whisper model...")
from faster_whisper import WhisperModel

WhisperModel("base", device="cpu", download_root="/root/.cache/whisper")
print("  OK")

print("All models cached!")
