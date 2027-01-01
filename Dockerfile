# ---------------------------------------------------------------------------
# Stage 1: Build the React + Vite PWA frontend
# ---------------------------------------------------------------------------
FROM node:22-slim AS web-builder
WORKDIR /web
COPY web/package*.json ./
RUN npm ci || npm install
COPY web/ ./
RUN npm run build

# ---------------------------------------------------------------------------
# Stage 2: Autoscalable Python FastAPI + Swiss Ephemeris container
# ---------------------------------------------------------------------------
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py ./
COPY engine/ ./engine/
COPY knowledge/ ./knowledge/
COPY services/ ./services/
COPY storage/ ./storage/
COPY --from=web-builder /web/dist ./web/dist

ENV PORT=8080
ENV PYTHONUNBUFFERED=1

EXPOSE 8080

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080} --workers 2"]
