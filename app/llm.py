"""Model factories. Everything speaks the OpenAI-compatible API, so the same code
works with Ollama (local, default), Groq, OpenAI, Gemini, OpenRouter or vLLM."""

from __future__ import annotations

from functools import lru_cache

from langchain_openai import ChatOpenAI
from openai import OpenAI

from app.config import get_settings


@lru_cache
def get_chat_model(model: str | None = None) -> ChatOpenAI:
    s = get_settings()
    return ChatOpenAI(
        model=model or s.llm_model,
        base_url=s.llm_base_url,
        api_key=s.llm_api_key,
        temperature=s.llm_temperature,
        timeout=s.llm_timeout_s,
        max_retries=6,  # also waits out 429 rate limits (honours retry-after) on free tiers
    )


def get_guard_model() -> ChatOpenAI:
    s = get_settings()
    return get_chat_model(s.guard_llm_model or s.llm_model)


@lru_cache
def _embed_client() -> OpenAI:
    s = get_settings()
    return OpenAI(base_url=s.embed_base_url or s.llm_base_url, api_key=s.embed_api_key or s.llm_api_key)


def embed(texts: list[str], *, kind: str = "query") -> list[list[float]]:
    """Embed texts. kind is 'query' or 'document' (adds model-specific prefixes)."""
    s = get_settings()
    prefix = s.embed_query_prefix if kind == "query" else s.embed_doc_prefix
    kwargs = {}
    if "text-embedding-3" in s.embed_model:  # OpenAI v3 models can be shortened to the DB dimension
        kwargs["dimensions"] = s.embed_dim
    resp = _embed_client().embeddings.create(model=s.embed_model, input=[prefix + t for t in texts], **kwargs)
    return [d.embedding for d in resp.data]
