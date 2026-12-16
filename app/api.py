"""FastAPI server: text chat, voice chat and the web UI.

    uvicorn app.api:app --port 8000
"""

from __future__ import annotations

import base64
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.agent.graph import AgentResult, HelpdeskAgent, get_settings_summary
from app.config import ROOT_DIR
from app.voice.stt import STTError, transcribe
from app.voice.tts import synthesize

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("helpdesk.api")

MAX_AUDIO_BYTES = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with HelpdeskAgent.start() as agent:
        app.state.agent = agent
        yield


app = FastAPI(title="Northwind Labs HR & IT Helpdesk Agent", version="1.0.0", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str = Field(..., max_length=4000)
    session_id: str = Field("web", max_length=64)


class ChatResponse(BaseModel):
    answer: str
    blocked: bool
    guard: dict
    sources: list[dict]
    tools_used: list[str]
    latency_ms: int


class VoiceResponse(ChatResponse):
    transcript: str
    audio_b64: str | None = None
    audio_mime: str | None = None


def _to_response(result: AgentResult, started: float) -> dict:
    return {
        "answer": result.answer,
        "blocked": result.blocked,
        "guard": result.guard,
        "sources": result.sources,
        "tools_used": result.tools_used,
        "latency_ms": int((time.perf_counter() - started) * 1000),
    }


@app.get("/")
async def index():
    return FileResponse(ROOT_DIR / "web" / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "config": get_settings_summary()}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, request: Request):
    started = time.perf_counter()
    result = await request.app.state.agent.ask(req.message, session_id=req.session_id)
    return _to_response(result, started)


@app.post("/api/voice", response_model=VoiceResponse)
async def voice(request: Request, audio: UploadFile = File(...), session_id: str = Form("voice")):
    """Speech in, speech out. The transcript goes through exactly the same guarded graph as text chat."""
    started = time.perf_counter()
    data = await audio.read()
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Audio too large (max 10 MB)")
    try:
        transcript = transcribe(data, audio.filename or "audio.webm")
    except STTError as exc:
        log.warning("STT failed: %s", exc)
        raise HTTPException(502, f"Speech-to-text failed: {exc}") from exc
    if not transcript:
        raise HTTPException(422, "I couldn't hear anything. Please try again.")

    result = await request.app.state.agent.ask(transcript, session_id=session_id)
    body = _to_response(result, started) | {"transcript": transcript}
    try:
        speech = await synthesize(result.answer)
    except Exception as exc:  # TTS is best-effort: the browser can still speak the text
        log.warning("TTS failed, browser will speak instead: %s", exc)
        speech = None
    if speech:
        body |= {"audio_b64": base64.b64encode(speech.audio).decode(), "audio_mime": speech.mime}
    body["latency_ms"] = int((time.perf_counter() - started) * 1000)
    return body


@app.post("/api/tts")
async def tts(req: ChatRequest):
    """Speak arbitrary answer text (used by the browser-STT mode)."""
    speech = await synthesize(req.message)
    if not speech:
        return {"audio_b64": None, "audio_mime": None}
    return {"audio_b64": base64.b64encode(speech.audio).decode(), "audio_mime": speech.mime}
