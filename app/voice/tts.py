"""Text-to-speech. Providers:
  edge    Microsoft Edge neural voices via edge-tts (free, no API key, needs internet)
  openai  any OpenAI-compatible /audio/speech endpoint (TTS_VOICE e.g. alloy)
  espeak  fully offline espeak-ng (robotic, but no network needed)
  none    server returns no audio; the browser speaks the answer with speechSynthesis
"""

from __future__ import annotations

import asyncio
import re
import shutil
from dataclasses import dataclass

from openai import OpenAI

from app.config import get_settings


@dataclass
class Speech:
    audio: bytes
    mime: str


def speakable(text: str) -> str:
    """Drop the sources list and citation tags; nobody wants to hear file paths read aloud."""
    text = text.split("\n\nSources:")[0]
    text = re.sub(r"\[S\d+\]", "", text)
    text = re.sub(r"\[REDACTED_(\w+)\]", lambda m: f"redacted {m.group(1).lower().replace('_', ' ')}", text)
    text = re.sub(r"[*#`>]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\s+([.,;:!?])", r"\1", text).strip()


async def synthesize(text: str) -> Speech | None:
    s = get_settings()
    text = speakable(text)
    if not text or s.tts_provider == "none":
        return None
    if s.tts_provider == "edge":
        import edge_tts

        chunks = []
        async for chunk in edge_tts.Communicate(text, s.tts_voice).stream():
            if chunk["type"] == "audio":
                chunks.append(chunk["data"])
        return Speech(b"".join(chunks), "audio/mpeg")
    if s.tts_provider == "openai":
        client = OpenAI(base_url=s.tts_base_url or "https://api.openai.com/v1", api_key=s.tts_api_key or s.llm_api_key)
        resp = await asyncio.to_thread(
            client.audio.speech.create, model=s.tts_model, voice=s.tts_voice, input=text, response_format="mp3"
        )
        return Speech(resp.content, "audio/mpeg")
    if s.tts_provider == "espeak":
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if not exe:
            raise RuntimeError("espeak-ng is not installed")
        proc = await asyncio.create_subprocess_exec(
            exe, "-v", "en-us", "-s", "165", "--stdout", text,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate()
        if proc.returncode:
            raise RuntimeError(err.decode())
        return Speech(out, "audio/wav")
    raise RuntimeError(f"unknown TTS_PROVIDER {s.tts_provider!r}")
