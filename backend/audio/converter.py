"""Audio format conversion utilities."""

import os
import subprocess


def to_wav(input_path: str) -> str:
    """Convert any supported audio file to 16 kHz mono WAV using FFmpeg.

    Parameters
    ----------
    input_path : str
        Path to the source audio file (any format supported by FFmpeg).

    Returns
    -------
    str
        Path to the converted WAV file (same directory as input,
        ``_norm.wav`` suffix).

    Raises
    ------
    FileNotFoundError
        If FFmpeg is not installed.
    subprocess.CalledProcessError
        If FFmpeg returns a nonzero exit code.
    subprocess.TimeoutExpired
        If conversion takes longer than 120 seconds.
    """
    base, _ = os.path.splitext(input_path)
    output_path = base + "_norm.wav"

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-ar", "16000",          # sample rate
        "-ac", "1",              # mono
        "-sample_fmt", "s16",    # signed 16-bit
        output_path,
    ]
    subprocess.run(cmd, capture_output=True, check=True, timeout=120)
    return output_path
