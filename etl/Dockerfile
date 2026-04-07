FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src

ENV PATH="/app/.venv/bin:${PATH}"

CMD ["bash", "-lc", "python src/fetch_latest_snapshot.py && python src/normalize_to_parquet.py && python src/aggregate_with_duckdb.py && python src/load_to_postgres.py"]
