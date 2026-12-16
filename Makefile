.PHONY: install up up-local down db ingest mcp api cli test eval

install:            ## create a virtualenv and install dependencies
	python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt

up:                 ## start Postgres + MCP server + app (hosted LLM configured in .env)
	docker compose up --build -d

up-local:           ## same, plus Ollama with qwen2.5:7b + nomic-embed-text (no API keys)
	docker compose --profile local up --build -d

down:
	docker compose down

db:                 ## only Postgres, for running the app on your machine
	docker compose up -d db

ingest:             ## (re)index docs/policies into pgvector
	python -m app.rag.ingest

mcp:                ## run the MCP server over HTTP on :8001 (inspect with: npx @modelcontextprotocol/inspector)
	python -m mcp_server.server --transport streamable-http

api:                ## web UI + API on http://localhost:8000
	uvicorn app.api:app --reload --port 8000

cli:                ## chat in the terminal
	python -m app.cli

test:               ## unit + integration tests (no LLM needed)
	pytest -q

eval:               ## run the 10 test questions through the real agent -> eval/results.md
	python -m eval.run_eval
