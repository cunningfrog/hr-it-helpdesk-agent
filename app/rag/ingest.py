"""Ingest markdown policy documents into the pgvector knowledge base.

Usage:  python -m app.rag.ingest            # (re)index everything in docs/policies
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

from app.config import get_settings
from app.guardrails.injection import detect_injection
from app.llm import embed

MAX_CHARS = 1200


@dataclass
class Chunk:
    doc_id: str
    doc_title: str
    section: str
    category: str
    chunk_index: int
    content: str


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
        return meta, body
    return meta, text


def split_long(text: str, limit: int = MAX_CHARS) -> list[str]:
    """Split on paragraph boundaries so no piece is much longer than `limit`."""
    if len(text) <= limit:
        return [text]
    parts, current = [], ""
    for para in re.split(r"\n\s*\n", text):
        if current and len(current) + len(para) > limit:
            parts.append(current.strip())
            current = ""
        current += para + "\n\n"
    if current.strip():
        parts.append(current.strip())
    return parts


def chunk_document(path: Path) -> list[Chunk]:
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
    doc_id = path.stem
    title = meta.get("title", doc_id)
    category = meta.get("category", "General")

    # Split on level-2 headings; the text before the first "##" is the introduction.
    sections: list[tuple[str, str]] = []
    current_title, buf = "Overview", []
    for line in body.splitlines():
        if line.startswith("## "):
            if "".join(buf).strip():
                sections.append((current_title, "\n".join(buf).strip()))
            current_title, buf = line[3:].strip(), []
        elif line.startswith("# "):
            continue  # document title, already known
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append((current_title, "\n".join(buf).strip()))

    chunks: list[Chunk] = []
    for section, text in sections:
        for piece in split_long(text):
            chunks.append(Chunk(doc_id, title, section, category, len(chunks), piece))
    return chunks


def ingest(docs_dir: Path | None = None) -> int:
    s = get_settings()
    docs_dir = docs_dir or s.docs_dir
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.glob("*.md")):
        doc_chunks = chunk_document(path)
        for c in doc_chunks:
            # Indirect prompt-injection defence: never index documents carrying instructions to the model.
            if detect_injection(c.content).is_injection:
                print(f"SKIPPED {path.name} / {c.section}: looks like a prompt injection", file=sys.stderr)
                break
        else:
            chunks.extend(doc_chunks)

    texts = [f"{c.doc_title} > {c.section}\n{c.content}" for c in chunks]
    vectors: list[list[float]] = []
    for i in range(0, len(texts), 16):
        vectors.extend(embed(texts[i : i + 16], kind="document"))

    dim = len(vectors[0])
    with psycopg.connect(s.database_url) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute("TRUNCATE kb.chunks")
            # Adapt the vector column to whatever embedding model is configured (768 for nomic, 1536 for OpenAI...).
            current = cur.execute(
                "SELECT atttypmod FROM pg_attribute WHERE attrelid = 'kb.chunks'::regclass AND attname = 'embedding'"
            ).fetchone()[0]
            if current != dim:
                print(f"Resizing kb.chunks.embedding from {current} to {dim} dimensions")
                cur.execute("DROP INDEX IF EXISTS kb.chunks_embedding_hnsw")
                cur.execute(f"ALTER TABLE kb.chunks ALTER COLUMN embedding TYPE vector({int(dim)})")
                cur.execute("CREATE INDEX chunks_embedding_hnsw ON kb.chunks USING hnsw (embedding vector_cosine_ops)")
            for c, v in zip(chunks, vectors):
                cur.execute(
                    "INSERT INTO kb.chunks (doc_id, doc_title, section, category, chunk_index, content, embedding)"
                    " VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (c.doc_id, c.doc_title, c.section, c.category, c.chunk_index, c.content, v),
                )
        conn.commit()
    return len(chunks)


if __name__ == "__main__":
    n = ingest()
    print(f"Indexed {n} chunks into kb.chunks")
