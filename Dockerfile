FROM python:3.11-slim-bookworm

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    libsndfile1-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements-hf.txt .
RUN pip install --no-cache-dir -r requirements-hf.txt

# Copy scripts for model downloads
COPY scripts/download_ov_checkpoints.py scripts/download_hf_models.py ./scripts/

# Pre-download OpenVoice V2 checkpoints
RUN mkdir -p models/openvoice_v2 && python3 scripts/download_ov_checkpoints.py

# Pre-download MeloTTS + BERT + Whisper
RUN python3 scripts/download_hf_models.py

# Copy the full project
COPY . .

# Create data directories
RUN mkdir -p data/uploads data/output data/cloned_voices models
RUN rm -rf data/uploads/* data/output/* data/cloned_voices/* 2>/dev/null; exit 0

# Expose port
EXPOSE 7860

# Start with setup then uvicorn
CMD python3 startup.py && python3 -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}
