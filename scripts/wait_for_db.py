"""Block until Postgres (and the embedding endpoint) are reachable."""

import sys
import time

import psycopg

from app.config import get_settings
from app.llm import embed

s = get_settings()
for attempt in range(60):
    try:
        psycopg.connect(s.database_url, connect_timeout=3).close()
        break
    except Exception as exc:
        print(f"waiting for database ({exc.__class__.__name__})...", flush=True)
        time.sleep(2)
else:
    sys.exit("database not reachable")

for attempt in range(90):
    try:
        embed(["ping"])
        break
    except Exception as exc:
        print(f"waiting for embedding model at {s.embed_base_url or s.llm_base_url} ({exc.__class__.__name__})...", flush=True)
        time.sleep(5)
else:
    sys.exit("embedding endpoint not reachable")
print("database and embedding model are ready", flush=True)
