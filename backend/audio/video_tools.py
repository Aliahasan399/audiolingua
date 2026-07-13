"""Video processing utilities: audio extraction and re-muxing."""

import os
import subprocess

from backend.config import VIDEO_EXTS


def is_video(file_path: str) -> bool:
    """Check if a file path has a video extension."""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in VIDEO_EXTS


def extract_audio(video_path: str) -> str:
    """Extract audio from a video file as 16 kHz mono WAV.

    Parameters
    ----------
    video_path : str
        Path to the video file.

    Returns
    -------
    str
        Path to the extracted WAV file (``_audio.wav`` suffix).

    Raises
    ------
    subprocess.CalledProcessError
        If ffmpeg extraction fails.
    """
    base, _ = os.path.splitext(video_path)
    output_path = base + "_audio.wav"

    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vn",                      # no video stream
        "-ar", "16000",             # sample rate
        "-ac", "1",                 # mono
        "-sample_fmt", "s16",       # signed 16-bit
        output_path,
    ]
    subprocess.run(cmd, capture_output=True, check=True, timeout=300)
    return output_path


def re_mux(video_path: str, audio_path: str, output_path: str) -> str:
    """Replace the audio track in a video with a new audio file.

    Pads the audio with silence if it is shorter than the video so the
    output always matches the original video duration (no -shortest).

    Parameters
    ----------
    video_path : str
        Original video file (source for video stream).
    audio_path : str
        New audio file to embed (MP3, WAV, etc.).
    output_path : str
        Path for the output video file (``.mp4``).

    Returns
    -------
    str
        Path to the re-muxed video (same as *output_path*).

    Raises
    ------
    subprocess.CalledProcessError
        If ffmpeg re-muxing fails.
    """
    import subprocess as _sp
    out = output_path if output_path.endswith(".mp4") else output_path + ".mp4"

    # Get video duration so we can pad audio to match
    try:
        dur_result = _sp.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", video_path],
            capture_output=True, text=True, timeout=15, check=True,
        )
        video_dur = float(dur_result.stdout.strip())
    except Exception:
        video_dur = 0.0

    # Build audio filter: aresample to handle sample-rate mismatch,
    # then apad to pad with silence if audio is shorter than video
    apad_expr = (
        f"apad=whole_dur={video_dur}"
        if video_dur > 0
        else "apad"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,           # video source
        "-i", audio_path,           # new audio source
        "-c:v", "copy",             # copy video stream (no re-encode)
        "-c:a", "aac",              # encode audio as AAC
        "-map", "0:v:0",            # take video from first input
        "-map", "1:a:0",            # take audio from second input
        "-af", f"aresample=async=1,{apad_expr}",
        "-shortest",                # still needed so apad doesn't loop
        out,
    ]
    _sp.run(cmd, capture_output=True, check=True, timeout=300)
    return out
