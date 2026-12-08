# SOC Investigation Agent - Dockerfile
# Non-root user, slim image for production deployment

FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 appuser

# Set working directory
WORKDIR /app

# Copy requirements first for caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY agent/ /app/agent/
COPY config/ /app/config/
COPY fixtures/ /app/fixtures/
COPY eval/ /app/eval/
COPY tests/ /app/tests/
COPY deploy/ /app/deploy/

# Set as non-root user
USER appuser

# Expose API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s \
    CMD curl -f http://127.0.0.1:8000/healthz || exit 1

# Start the API server
CMD ["uvicorn", "agent.intake.api:app", "--host", "0.0.0.0", "--port", "8000"]