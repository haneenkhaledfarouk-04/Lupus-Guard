
"""Speech-to-text helper using faster-whisper (small)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


MODEL_SIZE = "small"


@lru_cache(maxsize=1)
def _load_model() -> Any:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Install dependencies from requirements.txt."
        ) from exc

    return WhisperModel(
        MODEL_SIZE,
        device="cpu",
        compute_type="int8"
    )


def transcribe_audio(audio_bytes: bytes, suffix: str = ".wav") -> str:
    """Transcribe audio bytes with the small Whisper model."""

    if not audio_bytes:
        return ""

    tmp_path = None

    try:
        with NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(audio_bytes)
            tmp_path = Path(tmp.name)

        model = _load_model()

        segments, _info = model.transcribe(
            str(tmp_path),
            beam_size=1,
            vad_filter=True
        )

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
        )

        return transcript.strip()

    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()
