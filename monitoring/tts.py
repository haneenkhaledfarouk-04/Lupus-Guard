from pathlib import Path
from tempfile import NamedTemporaryFile


def synthesize_speech(text: str) -> bytes | None:
    message = " ".join(str(text or "").split())[:600]
    if not message:
        return None
    try:
        import pyttsx3
    except ImportError:
        return None
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 170)
        with NamedTemporaryFile(delete=False, suffix=".wav") as temporary:
            path = Path(temporary.name)
        engine.save_to_file(message, str(path))
        engine.runAndWait()
        data = path.read_bytes()
        path.unlink(missing_ok=True)
        return data
    except Exception:
        return None
