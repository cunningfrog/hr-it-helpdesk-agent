"""Central configuration, loaded from environment variables / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    # --- LLM (any OpenAI-compatible endpoint: Ollama, Groq, OpenAI, Gemini, OpenRouter, vLLM) ---
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "qwen2.5:7b"
    llm_temperature: float = 0.0
    llm_timeout_s: float = 300.0

    # Optional separate (usually smaller/faster) model for the guardrail classifier.
    guard_llm_model: str | None = None

    # --- Embeddings (OpenAI-compatible /embeddings endpoint) ---
    embed_base_url: str | None = None  # defaults to llm_base_url
    embed_api_key: str | None = None  # defaults to llm_api_key
    embed_model: str = "nomic-embed-text"
    # Only used to shorten OpenAI text-embedding-3-* vectors; the DB column adapts to the model automatically.
    embed_dim: int = 768
    # nomic-embed-text expects task prefixes; set both to "" for OpenAI/Gemini models.
    embed_query_prefix: str = "search_query: "
    embed_doc_prefix: str = "search_document: "

    # --- Postgres ---
    # Used by the agent for the RAG knowledge base (schema kb).
    database_url: str = "postgresql://helpdesk:helpdesk@localhost:5432/helpdesk"
    # Used ONLY by the MCP server (least-privilege role, no access to PII columns).
    mcp_database_url: str = "postgresql://helpdesk_mcp:mcp_readonly_pw@localhost:5432/helpdesk"

    # --- MCP connection ---
    # stdio: the agent spawns `python -m mcp_server.server` as a subprocess (single container deploys)
    # streamable_http: the agent connects to a running MCP server (docker-compose)
    mcp_transport: str = "stdio"
    mcp_url: str = "http://localhost:8001/mcp"

    # --- RAG ---
    docs_dir: Path = ROOT_DIR / "docs" / "policies"
    rag_top_k: int = 4
    rag_min_score: float = 0.66  # cosine similarity below this is treated as "not found"

    # --- Guardrails ---
    max_input_chars: int = 2000
    # Emails on these domains are company addresses and are not redacted.
    pii_allowed_email_domains: str = "northwindlabs.example"
    guard_use_llm: bool = True

    # --- Voice ---
    # stt_provider: openai (any OpenAI-compatible /audio/transcriptions, e.g. OpenAI or Groq) | faster_whisper (local)
    stt_provider: str = "openai"
    stt_base_url: str | None = None
    stt_api_key: str | None = None
    stt_model: str = "whisper-1"
    # tts_provider: edge (free, no key) | openai | espeak (offline) | none (browser speaks)
    tts_provider: str = "edge"
    tts_voice: str = "en-IN-NeerjaNeural"
    tts_base_url: str | None = None
    tts_api_key: str | None = None
    tts_model: str = "tts-1"

    # --- API server ---
    host: str = "0.0.0.0"
    port: int = 8000

    # Inside docker-compose, "localhost" model URLs copied from .env.example point at the app container itself.
    # Compose sets LOCAL_LLM_HOST=ollama so those URLs are rewritten to the Ollama service.
    local_llm_host: str = ""

    @model_validator(mode="after")
    def _rewrite_localhost(self) -> "Settings":
        if self.local_llm_host:
            for name in ("llm_base_url", "embed_base_url"):
                url = getattr(self, name)
                if url:
                    for local in ("://localhost:", "://127.0.0.1:"):
                        url = url.replace(local, f"://{self.local_llm_host}:")
                    setattr(self, name, url)
        return self

    @property
    def allowed_email_domains(self) -> set[str]:
        return {d.strip().lower() for d in self.pii_allowed_email_domains.split(",") if d.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
