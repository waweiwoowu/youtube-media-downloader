"""Audio conversion (a direct ffmpeg call)."""

import os
import subprocess

from ytmd.errors import PostProcessError
from ytmd.postprocess.ffmpeg import find_ffmpeg

# Keep ffmpeg from flashing a console window when called from the windowed GUI (Windows only).
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def mp3_to_wav(mp3_path):
    """Convert an MP3 file to a 16-bit PCM WAV alongside it; returns the new ``.wav`` path.

    Runs ffmpeg itself rather than going through pydub, which first probes the file with
    ``ffprobe`` — a binary that ``scripts/fetch_ffmpeg.py`` and the frozen build don't ship,
    so MP3 + WAV downloads failed at this step. Decoding needs only ffmpeg.
    """
    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        raise PostProcessError("Failed to convert MP3 to WAV: ffmpeg was not found.")
    wav_path = os.path.splitext(mp3_path)[0] + ".wav"
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", mp3_path, "-acodec", "pcm_s16le", wav_path,
    ]
    try:
        result = subprocess.run(
            cmd, stdin=subprocess.DEVNULL, capture_output=True, creationflags=_NO_WINDOW
        )
    except OSError as e:
        raise PostProcessError(f"Failed to convert MP3 to WAV: {e}") from e
    if result.returncode != 0:
        lines = result.stderr.decode("utf-8", "replace").strip().splitlines()
        detail = lines[-1] if lines else f"ffmpeg exited with code {result.returncode}"
        raise PostProcessError(f"Failed to convert MP3 to WAV: {detail}")
    return wav_path
