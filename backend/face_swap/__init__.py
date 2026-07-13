"""
AudioLingua — Audio Face Swap (Prosody Transfer)

Transfers the prosody (pitch contour, timing, energy) of a source audio
recording onto a content audio recording, effectively making the content
audio "sound like" the source's speaking style.

This is a **lightweight, simplified** version that uses **librosa** for
pitch/energy analysis and **pydub** for applying transformations.
No machine learning models are involved.

Pipeline
--------
1. ``analyze_prosody(source_audio)`` — extract pitch contour, timing
   boundaries, and energy envelope from the source.
2. ``apply_prosody(prosody, content_audio, output)`` — time‑stretch the
   content audio to match source timing, then pitch‑shift each frame to
   match the source pitch contour, and finally match the energy envelope.
"""

from __future__ import annotations

import os
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from pydub import AudioSegment


class AudioFaceSwap:
    """Transfer prosodic features from a source to a content audio.

    Typical usage::

        swapper = AudioFaceSwap()
        prosody = swapper.analyze_prosody("source.wav")
        swapper.apply_prosody(prosody, "content.wav", "output.wav")
    """

    def __init__(self, sr: int = 22050) -> None:
        self.sr = sr

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze_prosody(self, source_audio: str) -> dict[str, Any]:
        """Extract prosodic features from *source_audio*.

        Parameters
        ----------
        source_audio : str
            Path to a WAV/MP3/OGG audio file.

        Returns
        -------
        dict
            ``pitch_contour`` (np.ndarray): Per‑frame fundamental
                frequency (Hz), 0 where unvoiced.
            ``timing`` (dict): ``duration`` (float, seconds) of source,
                ``frame_times`` (np.ndarray) of each analysis frame.
            ``energy`` (np.ndarray): RMS energy per frame.
            ``sr`` (int): Sample rate used for analysis.
            ``hop_length`` (int): Hop length used for framing.
        """
        if not os.path.isfile(source_audio):
            raise FileNotFoundError(f"Source audio not found: {source_audio}")

        y, sr = librosa.load(source_audio, sr=self.sr)
        hop_length = 512

        # Pitch contour (fundamental frequency)
        f0, voiced_flag, _ = librosa.pyin(
            y,
            fmin=librosa.note_to_hz("C2"),   # ~65 Hz
            fmax=librosa.note_to_hz("C7"),    # ~2093 Hz
            sr=sr,
            hop_length=hop_length,
        )
        f0 = np.nan_to_num(f0, nan=0.0)  # unvoiced → 0

        # Energy envelope (RMS)
        energy = librosa.feature.rms(y=y, hop_length=hop_length)[0]

        # Timing
        frames = np.arange(len(f0))
        frame_times = librosa.frames_to_time(frames, sr=sr, hop_length=hop_length)

        return {
            "pitch_contour": f0,              # shape (N,)
            "timing": {
                "duration": float(len(y)) / sr,
                "frame_times": frame_times,    # shape (N,)
                "num_frames": len(f0),
            },
            "energy": energy,                  # shape (N,)
            "sr": sr,
            "hop_length": hop_length,
        }

    def apply_prosody(
        self,
        source_prosody: dict[str, Any],
        content_audio: str,
        output_path: str,
    ) -> None:
        """Apply the prosody from *source_prosody* onto *content_audio*.

        Parameters
        ----------
        source_prosody : dict
            A prosody dict returned by :meth:`analyze_prosody`.
        content_audio : str
            Path to the content audio file that will be modified.
        output_path : str
            Path to write the result (WAV recommended).

        Raises
        ------
        FileNotFoundError
            If *content_audio* does not exist.
        """
        if not os.path.isfile(content_audio):
            raise FileNotFoundError(f"Content audio not found: {content_audio}")

        # Load content audio
        content_y, content_sr = librosa.load(content_audio, sr=self.sr)

        # ── Step 1: Time‑stretch to match source duration ─────────────
        source_dur = source_prosody["timing"]["duration"]
        content_dur = len(content_y) / self.sr
        if content_dur > 0 and source_dur > 0 and abs(content_dur - source_dur) > 0.05:
            rate = content_dur / source_dur
            # librosa.effects.time_stretch changes duration by factor rate
            # rate > 1 → shorter, rate < 1 → longer
            content_y = librosa.effects.time_stretch(
                y=content_y, rate=rate
            )
            content_dur = len(content_y) / self.sr

        # ── Step 2: Pitch‑shift to match source contour ──────────────
        source_pitch = source_prosody["pitch_contour"]
        hop_length = source_prosody["hop_length"]

        # Analyse content pitch
        content_f0, _, _ = librosa.pyin(
            content_y,
            fmin=librosa.note_to_hz("C2"),
            fmax=librosa.note_to_hz("C7"),
            sr=self.sr,
            hop_length=hop_length,
        )
        content_f0 = np.nan_to_num(content_f0, nan=0.0)

        # Compute frame‑wise pitch shift (in semitones)
        min_len = min(len(source_pitch), len(content_f0))
        shifted = content_y.copy()

        for i in range(min_len):
            sp = source_pitch[i]
            cp = content_f0[i]
            if sp > 0 and cp > 0:
                semitones = 12.0 * np.log2(sp / cp)
                if abs(semitones) > 1.0:
                    # Only shift if the difference is significant
                    start_frame = i * hop_length
                    end_frame = min(start_frame + hop_length, len(shifted))
                    if start_frame < end_frame:
                        segment = shifted[start_frame:end_frame]
                        shifted_seg = librosa.effects.pitch_shift(
                            y=segment, sr=self.sr, n_steps=semitones,
                        )
                        # Ensure length match
                        if len(shifted_seg) < len(segment):
                            shifted_seg = np.pad(
                                shifted_seg,
                                (0, len(segment) - len(shifted_seg)),
                            )
                        else:
                            shifted_seg = shifted_seg[:len(segment)]
                        shifted[start_frame:end_frame] = shifted_seg

        content_y = shifted

        # ── Step 3: Match energy envelope ─────────────────────────────
        source_energy = source_prosody["energy"]
        content_energy = librosa.feature.rms(y=content_y, hop_length=hop_length)[0]

        min_energy_len = min(len(source_energy), len(content_energy))
        if min_energy_len > 0:
            for i in range(min_energy_len):
                se = source_energy[i]
                ce = content_energy[i]
                if ce > 0 and se > 0:
                    gain = se / ce
                    # Clamp gain to avoid extreme values
                    gain = min(max(gain, 0.1), 5.0)
                    start_frame = i * hop_length
                    end_frame = min(start_frame + hop_length, len(content_y))
                    if start_frame < end_frame:
                        content_y[start_frame:end_frame] *= gain

        # ── Normalise to avoid clipping ──────────────────────────────
        max_val = np.max(np.abs(content_y))
        if max_val > 0.95:
            content_y = content_y * (0.95 / max_val)

        # ── Write output ─────────────────────────────────────────────
        sf.write(output_path, content_y, self.sr)
