FROM node:20-bookworm-slim AS frontend
WORKDIR /build/desktop
COPY desktop/package.json desktop/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY desktop/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OVI_AGENT_HOST=0.0.0.0 \
    OVI_AGENT_PORT=8765 \
    OVI_AGENT_DATA_DIR=/var/lib/ovi-agent/data \
    OVI_AGENT_WORKSPACE_DIR=/var/lib/ovi-agent/workspace \
    OVI_AGENT_USER_SKILLS_DIR=/var/lib/ovi-agent/skills \
    OVI_AGENT_WEB_DIR=/app/web

WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt \
    && useradd --system --uid 10001 --create-home ovi-agent \
    && mkdir -p /var/lib/ovi-agent/data /var/lib/ovi-agent/workspace /var/lib/ovi-agent/skills \
    && chown -R ovi-agent:ovi-agent /var/lib/ovi-agent
COPY backend/ovi_agent ./ovi_agent
COPY --from=frontend /build/desktop/dist /app/web
USER ovi-agent
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=2)" || exit 1
CMD ["python", "-m", "ovi_agent.server"]
