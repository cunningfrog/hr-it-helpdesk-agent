"""Agent tools: local RAG search plus the HR database tools served over MCP."""

from __future__ import annotations

import json
import sys
from typing import Any

from langchain_core.tools import tool

from app.config import ROOT_DIR, get_settings
from app.rag.store import search


@tool
def search_policies(query: str) -> list[dict]:
    """Search the official Northwind Labs HR and IT policy documents (leave, remote work, expenses, code of
    conduct, passwords, VPN, laptops, software, IT support SLA). Use a short, specific search query."""
    s = get_settings()
    return [p.to_dict() for p in search(query) if p.score >= s.rag_min_score]


def mcp_connections() -> dict[str, dict[str, Any]]:
    s = get_settings()
    if s.mcp_transport == "stdio":
        import os

        env = {k: v for k, v in os.environ.items() if k in {"PATH", "HOME", "LANG", "PYTHONPATH"}}
        env["MCP_DATABASE_URL"] = s.mcp_database_url
        return {
            "hr_db": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-m", "mcp_server.server"],
                "env": env,
                "cwd": str(ROOT_DIR),
            }
        }
    return {"hr_db": {"transport": "streamable_http", "url": s.mcp_url}}


def tool_output_to_text(result: Any) -> str:
    """Normalise a tool result (MCP content blocks, dicts, lists) into a string for the LLM."""
    if isinstance(result, str):
        return result
    if isinstance(result, list) and result and all(isinstance(b, dict) and "type" in b for b in result):
        return "\n".join(b.get("text", "") for b in result if b.get("type") == "text")
    return json.dumps(result, default=str, ensure_ascii=False)
