FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# espeak-ng gives an offline TTS fallback (TTS_PROVIDER=espeak)
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY mcp_server ./mcp_server
COPY docs ./docs
COPY web ./web
COPY eval ./eval
COPY scripts ./scripts

RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
# Index the policy docs (idempotent) and start the API.
CMD ["sh", "scripts/start.sh"]
