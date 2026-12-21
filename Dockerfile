FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.8.15 /uv /uvx /bin/

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY api.py chat.py common.py ./

ENV PATH="/app/.venv/bin:$PATH" \
    ADA_CHUNKS="/app/data/ada_chunks.jsonl" \
    ADA_DB="/app/ada_db" \
    HF_HOME="/models"

EXPOSE 8000

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
