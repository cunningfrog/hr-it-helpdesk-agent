#!/bin/bash
# Creates a least-privilege role for the MCP server.
# It can read the PII-free views and leave/asset tables, and create tickets,
# but it cannot read hr.employees (where personal data lives).
set -euo pipefail

MCP_DB_USER="${MCP_DB_USER:-helpdesk_mcp}"
MCP_DB_PASSWORD="${MCP_DB_PASSWORD:-mcp_readonly_pw}"

# Inside the postgres container the entrypoint provides POSTGRES_USER/POSTGRES_DB;
# for a hosted database (Neon, Supabase, RDS) pass DATABASE_URL instead (see scripts/init_db.sh).
if [ -n "${DATABASE_URL:-}" ]; then
  PSQL=(psql "$DATABASE_URL")
else
  PSQL=(psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB")
fi

"${PSQL[@]}" -v ON_ERROR_STOP=1 -v mcp_user="$MCP_DB_USER" -v mcp_pw="$MCP_DB_PASSWORD" <<'EOSQL'
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'mcp_user', :'mcp_pw') \gexec

SELECT format('GRANT USAGE ON SCHEMA hr, helpdesk TO %I', :'mcp_user') \gexec
SELECT format('GRANT SELECT ON hr.v_employee_directory, hr.v_leave_balance, hr.leave_types, hr.leave_requests, hr.it_assets TO %I', :'mcp_user') \gexec
SELECT format('GRANT SELECT, INSERT ON helpdesk.tickets TO %I', :'mcp_user') \gexec
SELECT format('GRANT USAGE ON SEQUENCE helpdesk.tickets_ticket_id_seq TO %I', :'mcp_user') \gexec
SELECT format('ALTER ROLE %I SET statement_timeout = ''5s''', :'mcp_user') \gexec
EOSQL

echo "Created MCP role ${MCP_DB_USER}"
