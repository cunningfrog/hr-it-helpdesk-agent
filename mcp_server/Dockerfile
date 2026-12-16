FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN pip install "mcp==1.30.0" "psycopg[binary]==3.3.10"
COPY mcp_server ./mcp_server
RUN useradd --create-home mcp && chown -R mcp /app
USER mcp
ENV MCP_HOST=0.0.0.0 MCP_PORT=8001
EXPOSE 8001
CMD ["python", "-m", "mcp_server.server", "--transport", "streamable-http"]
