# Schlankes Produktions-Container-Image für Google Cloud Run (europe-west3)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# Systemabhängigkeiten für lxml / TLS minimal installieren
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Nicht-privilegierten Laufzeitnutzer anlegen (Container Security Best Practice)
RUN useradd --create-home --uid 10001 appuser
COPY app ./app
COPY server.py ./server.py
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8080

# Cloud Run injiziert $PORT zur Laufzeit; Bindung auf 0.0.0.0 ist zwingend
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
