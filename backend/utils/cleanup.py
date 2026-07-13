"""Periodic cleanup of stale uploaded and output files."""

import os
import time

from backend.config import UPLOAD_DIR, OUTPUT_DIR


def sweep(max_age: int = 86400) -> None:
    """Remove files older than *max_age* seconds from upload and output dirs.

    Parameters
    ----------
    max_age : int
        Maximum file age in seconds (default: 86400 = 24 hours).
        Files whose modification time is older than ``now - max_age``
        are deleted.
    """
    now = time.time()

    for directory in (UPLOAD_DIR, OUTPUT_DIR):
        if not os.path.isdir(directory):
            continue

        for fname in os.listdir(directory):
            fpath = os.path.join(directory, fname)

            if not os.path.isfile(fpath):
                continue

            # Skip the concat list files that may still be in the output dir
            if fname.endswith(".list"):
                continue

            try:
                mtime = os.path.getmtime(fpath)
            except OSError:
                continue

            if now - mtime > max_age:
                try:
                    os.remove(fpath)
                except OSError:
                    pass
