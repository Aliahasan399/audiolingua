#!/bin/bash
# Quick loader that sources the NVIDIA API key and starts uvicorn
cd /home/ali-ahasan/mybot_coder/audio-lingua || exit 1
source .venv/bin/activate

# Read NVIDIA key from .env file
while IFS='=' read -r key value; do
    if [[ "$key" == "NVIDIA_API_KEY" ]]; then
        export NVIDIA_API_KEY="$value"
        echo "Loaded NVIDIA_API_KEY (len=${#value})"
        break
    fi
done < <(grep "^NVIDIA_API_KEY=" /home/ali-ahasan/.hermes/profiles/mybot/home/.hermes/profiles/mybot/.env)

exec .venv/bin/python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8090
