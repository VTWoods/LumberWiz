# Stage 1: Build TypeScript React PWA
FROM node:20-alpine AS frontend-builder
WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI runtime serving API, embedded MCP (/mcp), and PWA bundle
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LUMBERWIZ_DATA_DIR=/data \
    FRONTEND_DIST_DIR=/app/frontend/dist \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN mkdir -p /app /data/uploads \
    && python -m venv /app/.venv

COPY backend/requirements.txt ./backend/requirements.txt
RUN /app/.venv/bin/pip install --no-cache-dir -r backend/requirements.txt

COPY backend/app ./backend/app
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN chmod -R a+rX /app && chmod -R a+rwX /data

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

WORKDIR /app/backend
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
