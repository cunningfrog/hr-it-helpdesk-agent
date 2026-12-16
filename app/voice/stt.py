"""Speech-to-text. Providers:
  openai          any OpenAI-compatible /audio/transcriptions endpoint
                  (OpenAI whisper-1 / gpt-4o-mini-transcribe, Groq whisper-large-v3-turbo, ...)
  faster_whisper  local CPU transcription (pip install faster-whisper; STT_MODEL=base.en)
"""

from __future__ import annotations

import tempfile
from functools import lru_cache

from openai import OpenAI

from app.config import get_settings


class STTError(RuntimeError):
    pass


@lru_cache
def _openai_client() -> OpenAI:
    s = get_settings()
    return OpenAI(base_url=s.stt_base_url or "https://api.openai.com/v1", api_key=s.stt_api_key or s.llm_api_key)


@lru_cache
def _whisper_model():
    from faster_whisper import WhisperModel  # optional dependency

    return WhisperModel(get_settings().stt_model, device="cpu", compute_type="int8")


def transcribe(audio: bytes, filename: str = "audio.webm") -> str:
    s = get_settings()
    if not audio:
        raise STTError("empty audio")
    try:
        if s.stt_provider == "openai":
            resp = _openai_client().audio.transcriptions.create(
                model=s.stt_model, file=(filename, audio), language="en", temperature=0
            )
            return resp.text.strip()
        if s.stt_provider == "faster_whisper":
            with tempfile.NamedTemporaryFile(suffix="." + filename.rsplit(".", 1)[-1]) as f:
                f.write(audio)
                f.flush()
                segments, _ = _whisper_model().transcribe(f.name, language="en", beam_size=1)
                return " ".join(seg.text.strip() for seg in segments).strip()
    except Exception as exc:
        raise STTError(f"{s.stt_provider} transcription failed: {exc}") from exc
    raise STTError(f"unknown STT_PROVIDER {s.stt_provider!r}")
