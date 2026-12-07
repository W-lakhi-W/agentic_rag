FROM python:3.14-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY auth ./auth
COPY rag ./rag
COPY main.py ./

RUN uv sync --locked --no-dev

RUN mkdir -p /var/data/chroma_db /var/data/uploads

EXPOSE 10000

CMD ["/bin/sh", "-c", "uv run uvicorn main:app --host 0.0.0.0 --port ${PORT:-10000}"]
