#!/bin/sh
# Container entrypoint: wait for the DB, index the policy documents, then serve the API.
set -e
python -m scripts.wait_for_db
python -m app.rag.ingest
exec uvicorn app.api:app --host 0.0.0.0 --port "${PORT:-8000}"
