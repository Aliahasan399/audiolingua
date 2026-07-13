"""Download OpenVoice V2 model checkpoints from HuggingFace."""
import os, requests, sys

BASE = "https://huggingface.co/myshell-ai/OpenVoiceV2/resolve/main"
DEST = "models/openvoice_v2"

FILES = [
    "converter/checkpoint.pth",
    "converter/config.json",
    "base_speakers/ses/en-default.pth",
    "base_speakers/ses/en-us.pth",
    "base_speakers/ses/en-au.pth",
    "base_speakers/ses/en-br.pth",
    "base_speakers/ses/en-india.pth",
    "base_speakers/ses/en-newest.pth",
    "base_speakers/ses/es.pth",
    "base_speakers/ses/fr.pth",
    "base_speakers/ses/jp.pth",
    "base_speakers/ses/kr.pth",
    "base_speakers/ses/zh.pth",
]

os.makedirs(DEST, exist_ok=True)

for f in FILES:
    url = f"{BASE}/{f}"
    dest = os.path.join(DEST, f)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"Downloading {f}...", end=" ", flush=True)
    try:
        r = requests.get(url, stream=True, timeout=120)
        r.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in r.iter_content(chunk_size=8192):
                fh.write(chunk)
        sz = os.path.getsize(dest)
        unit = "MB" if sz > 1024 * 1024 else "KB"
        val = sz // (1024 * 1024) if sz > 1024 * 1024 else sz // 1024
        print(f"OK ({val} {unit})")
    except Exception as e:
        print(f"FAIL: {e}")
        sys.exit(1)

print("All checkpoints downloaded!")
