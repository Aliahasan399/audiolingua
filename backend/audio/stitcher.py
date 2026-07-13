"""Audio chunk concatenation utilities."""

import os
import subprocess


def stitch_audios(chunk_paths: list[str], output_path: str) -> str:
    """Concatenate multiple audio chunks into a single file using FFmpeg.

    Uses the ``concat`` demuxer for two or more chunks, or a simple
    stream-copy for a single chunk.  Temporary concat list files are
    cleaned up automatically.

    Parameters
    ----------
    chunk_paths : list of str
        Ordered list of paths to audio chunks to concatenate.
    output_path : str
        Desired path for the final concatenated file.

    Returns
    -------
    str
        *output_path* on success.

    Raises
    ------
    ValueError
        If *chunk_paths* is empty.
    subprocess.CalledProcessError
        If FFmpeg returns a nonzero exit code.
    subprocess.TimeoutExpired
        If stitching takes longer than 120 seconds.
    """
    if not chunk_paths:
        raise ValueError("No chunks to stitch — chunk list is empty.")

    if len(chunk_paths) == 1:
        subprocess.run(
            ["ffmpeg", "-y", "-i", chunk_paths[0], output_path],
            capture_output=True,
            check=True,
            timeout=60,
        )
        return output_path

    # Write concat list file for the filter-based approach
    list_path = output_path + ".list"
    with open(list_path, "w") as f:
        for p in chunk_paths:
            abs_p = os.path.abspath(p)
            f.write(f"file '{abs_p}'\n")

    # Use concat demuxer with re-encoding so different codecs (WAV vs MP3) work together
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_path,
            "-c:a", "libmp3lame",
            "-q:a", "2",
            output_path,
        ],
        capture_output=True,
        check=True,
        timeout=120,
    )

    try:
        os.remove(list_path)
    except OSError:
        pass

    return output_path
