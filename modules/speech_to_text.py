"""Optional speech-to-text transcription helper with manual-correction support."""

from __future__ import annotations

import io
from pathlib import Path

ALLOWED_AUDIO_EXTENSIONS = {".wav", ".aiff", ".flac"}


def is_speech_recognition_available() -> bool:
    """Return True if the optional SpeechRecognition package is installed."""
    try:
        import speech_recognition  # noqa: F401
        return True
    except ImportError:
        return False


def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str = "recording.wav",
) -> tuple[str | None, str]:
    """Attempt offline/online speech transcription for a WAV/AIFF/FLAC audio clip.

    Returns (transcript_or_none, status_message). Always fails gracefully so the
    user can type or edit their answer manually.
    """
    if not audio_bytes:
        return None, "No audio data received."

    ext = Path(filename).suffix.lower() or ".wav"
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        return (
            None,
            f"Unsupported audio format '{ext}'. Please upload a WAV/FLAC clip or type your answer.",
        )

    try:
        import speech_recognition as sr
    except ImportError:
        return (
            None,
            "SpeechRecognition library is not installed. Please type your answer below "
            "(or install `SpeechRecognition` for voice transcription).",
        )

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
        # Try offline Sphinx if available, otherwise Google Web Speech API
        if hasattr(recognizer, "recognize_sphinx"):
            try:
                text = recognizer.recognize_sphinx(audio_data)
                if text and text.strip():
                    return text.strip(), "Transcribed offline. Please review and edit before submitting."
            except Exception:
                pass
        text = recognizer.recognize_google(audio_data)
        return text.strip(), "Transcribed audio. Please review and edit any transcription errors before submitting."
    except Exception as exc:
        return (
            None,
            f"Could not transcribe audio automatically ({exc}). Please type your answer manually.",
        )
