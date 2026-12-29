FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home --uid 10001 mcp \
    && chown -R mcp:mcp /app

USER mcp

# MCP stdio server: JSON-RPC on stdout, logs on stderr.
CMD ["python", "mcp_server.py"]
