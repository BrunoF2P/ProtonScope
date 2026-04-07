FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app

ENV PATH="/app/.venv/bin:${PATH}"

CMD ["sh", "-c", "fastapi run app/main.py --host 0.0.0.0 --port ${API_PORT:-8000}"]
