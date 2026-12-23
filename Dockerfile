FROM node:24-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --compile-bytecode
COPY app/ app/
COPY scripts/ scripts/
COPY --from=frontend /frontend/dist frontend/dist
# The base image has no compiled standard library, and the app user cannot save one. Without this,
# Python compiles it again on every start.
RUN python -m compileall -q /usr/local/lib app scripts

ENV PATH=/app/.venv/bin:$PATH \
    PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////data/salary.db
RUN useradd --system app && install -d -o app /data
USER app
EXPOSE 8000

# The seed does nothing when employees already exist, so it is safe on every start.
CMD ["sh", "-c", "python scripts/seed.py && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
