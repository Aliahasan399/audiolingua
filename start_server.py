#!/usr/bin/env python3
"""Load env vars and start uvicorn."""
import os, re, sys, subprocess

# Find and load NVIDIA_API_KEY
# 1. Check ./secrets.env (project-local, useful for HF Spaces)
local_secrets = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".secrets.env")
if os.path.isfile(local_secrets):
    with open(local_secrets) as f:
        for line in f:
            line = line.strip()
            if line.startswith("NVIDIA_API_KEY="):
                key = line.split("=", 1)[1].strip()
                if key:
                    os.environ["NVIDIA_API_KEY"] = key
                    print(f"Loaded NVIDIA_API_KEY from .secrets.env (len={len(key)})", flush=True)
                    break

# 2. Fallback: check .hermes profiles (local dev only)
if "NVIDIA_API_KEY" not in os.environ:
    env_paths = [
        os.path.expanduser("~/.hermes/profiles/mybot/home/.hermes/profiles/mybot/.env"),
        os.path.expanduser("~/.hermes/profiles/mybot/home/.hermes/.env"),
        os.path.expanduser("~/.hermes/profiles/mybot/.env"),
    ]
    for env_path in env_paths:
        if os.path.isfile(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("NVIDIA_API_KEY="):
                        key = line.split("=", 1)[1].strip("'\"\"").strip()
                        os.environ["NVIDIA_API_KEY"] = key
                        print(f"Loaded NVIDIA_API_KEY from {env_path} (len={len(key)})", flush=True)
                        break
            break

# Start uvicorn
os.chdir("/home/ali-ahasan/mybot_coder/audio-lingua")
venv_python = os.path.join(os.getcwd(), ".venv", "bin", "python3")
subprocess.run([
    venv_python, "-m", "uvicorn", "backend.main:app",
    "--host", "0.0.0.0", "--port", "8090",
], check=True)
