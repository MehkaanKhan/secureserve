# SecureServe API image. Build from the repo root:
#   docker build -f docker/Dockerfile -t secureserve-api .

# ---------- Stage 1: install dependencies ----------
FROM python:3.12.16-slim-trixie AS builder

# A virtual environment keeps every dependency in one folder, so the final
# stage can copy it without pip's cache or other build leftovers.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Only requirements.txt is copied here, so this slow layer stays cached until
# the dependencies change, not on every code edit.
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Stage 2: runtime image ----------
FROM python:3.12.16-slim-trixie

# UNBUFFERED: logs show up immediately in `docker logs`.
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Non-root user, so a compromised app does not have root in the container.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /srv
COPY --from=builder /opt/venv /opt/venv
COPY app/ ./app/

# Numeric so Kubernetes can verify runAsNonRoot.
USER 10001

EXPOSE 8000

# The slim image has no curl, so use Python. A non-2xx reply raises an error,
# which marks the container unhealthy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
