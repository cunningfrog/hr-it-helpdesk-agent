from app.config import get_settings
from app.guardrails.injection import detect_injection
from app.rag.ingest import chunk_document


def test_every_policy_doc_chunks_with_sections():
    docs = sorted(get_settings().docs_dir.glob("*.md"))
    assert len(docs) >= 9
    for path in docs:
        chunks = chunk_document(path)
        assert chunks, path
        assert all(c.doc_title and c.section and c.category in {"HR", "IT"} for c in chunks)
        assert all(len(c.content) <= 1600 for c in chunks)


def test_policy_docs_contain_no_injection_text():
    for path in get_settings().docs_dir.glob("*.md"):
        assert not detect_injection(path.read_text()).is_injection, path.name
