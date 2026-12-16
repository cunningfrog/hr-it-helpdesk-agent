"""Vector search over the policy knowledge base."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from app.config import get_settings
from app.llm import embed


@dataclass
class Passage:
    doc_id: str
    doc_title: str
    section: str
    category: str
    content: str
    score: float

    @property
    def source(self) -> str:
        return f"{self.doc_title} > {self.section} (docs/policies/{self.doc_id}.md)"

    def to_dict(self) -> dict:
        return asdict(self) | {"source": self.source}


def search(query: str, k: int | None = None) -> list[Passage]:
    s = get_settings()
    k = k or s.rag_top_k
    vec = np.array(embed([query], kind="query")[0])
    with psycopg.connect(s.database_url) as conn:
        register_vector(conn)
        rows = conn.execute(
            "SELECT doc_id, doc_title, section, category, content, 1 - (embedding <=> %s) AS score"
            " FROM kb.chunks ORDER BY embedding <=> %s LIMIT %s",
            (vec, vec, k),
        ).fetchall()
    return [Passage(*r[:5], score=round(float(r[5]), 3)) for r in rows]
