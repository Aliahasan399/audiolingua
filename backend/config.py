"""Application configuration and constants."""

import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE, "data")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
OUTPUT_DIR = os.path.join(DATA_DIR, "output")
MODEL_DIR = os.path.join(BASE, "models")
VOICE_CLONE_DIR = os.path.join(DATA_DIR, "cloned_voices")

# Session-isolated voice clones expire after this many hours of inactivity
VOICE_CLONE_TTL_HOURS = 24

VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v", ".mpg", ".mpeg", ".3gp"}
SUPPORTED_INPUT = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm"} | VIDEO_EXTS
SUPPORTED_OUTPUT = ".mp3"
MAX_FILE_SIZE = 200 * 1024 * 1024
MAX_DURATION = 600

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(VOICE_CLONE_DIR, exist_ok=True)
