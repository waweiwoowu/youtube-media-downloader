"""Audio conversion (pydub / ffmpeg)."""

from pydub import AudioSegment

from ytmd.errors import PostProcessError


def mp3_to_wav(mp3_path):
    """Convert an MP3 file to a WAV alongside it; returns the new ``.wav`` path."""
    try:
        audio = AudioSegment.from_mp3(mp3_path)
        wav_path = mp3_path.replace(".mp3", ".wav")
        audio.export(wav_path, format="wav")
        return wav_path
    except Exception as e:
        raise PostProcessError(f"Failed to convert MP3 to WAV: {str(e)}") from e
