FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt
RUN git clone https://github.com/es-ine/mcp.git ine-mcp \
    && git -C ine-mcp checkout 36cba9cd601a14de1853b8f3fa6a58d87f646609

WORKDIR /opt/ine-mcp
RUN uv sync --frozen --no-dev

ENV MCP_TRANSPORT=http \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8000 \
    PYTHONUNBUFFERED=1

EXPOSE 8000
CMD ["/opt/ine-mcp/.venv/bin/ine-mcp"]
