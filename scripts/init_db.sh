#!/bin/bash
# Initialise a hosted Postgres (Neon, Supabase, RDS...) that does not run docker-entrypoint-initdb.d.
#   DATABASE_URL=postgresql://user:pw@host/db MCP_DB_PASSWORD=change-me ./scripts/init_db.sh
set -euo pipefail
: "${DATABASE_URL:?set DATABASE_URL}"
cd "$(dirname "$0")/.."
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f db/init/01_schema.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f db/init/02_seed.sql
bash db/init/03_roles.sh
echo "Database initialised. Now run: python -m app.rag.ingest"
