# Lightweight production Dockerfile compatible with Render, Koyeb, Railway, Fly.io, and Hugging Face Spaces
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    ENVIRONMENT=production \
    DEBUG=False \
    PORT=8000

WORKDIR /app

# Install minimal runtime tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install lean production dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application codebase
COPY . .

# Create writable runtime directories (useful for non-root platforms like HF Spaces)
RUN mkdir -p /app/data /app/logs /app/uploads /app/chroma_db && \
    chmod -R 777 /app/data /app/logs /app/uploads /app/chroma_db /app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

CMD ["python", "startup.py"]
