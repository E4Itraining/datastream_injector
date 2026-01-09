# Elasticsearch Log Injector - Docker Image
# Multi-stage build for optimized image size

# ============================================
# Stage 1: Build stage
# ============================================
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files first for better caching
COPY requirements.txt pyproject.toml ./

# Create virtual environment and install dependencies
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ============================================
# Stage 2: Runtime stage
# ============================================
FROM python:3.12-slim AS runtime

LABEL maintainer="DataStream Injector Team" \
      description="Elasticsearch Log Injector with real-time monitoring" \
      version="1.0.0"

WORKDIR /app

# Create non-root user for security
RUN groupadd --gid 1000 injector && \
    useradd --uid 1000 --gid injector --shell /bin/bash --create-home injector

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application source code
COPY --chown=injector:injector src/ ./src/
COPY --chown=injector:injector config/ ./config/
COPY --chown=injector:injector pyproject.toml ./

# Install the package in editable mode
RUN pip install --no-cache-dir -e .

# Copy entrypoint script
COPY --chown=injector:injector docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Switch to non-root user
USER injector

# Environment variables with sensible defaults
ENV ELASTICSEARCH_HOSTS="https://elasticsearch:9200" \
    ELASTICSEARCH_USERNAME="" \
    ELASTICSEARCH_PASSWORD="" \
    ELASTICSEARCH_API_KEY="" \
    ELASTICSEARCH_CA_CERTS="" \
    ELASTICSEARCH_VERIFY_CERTS="true" \
    INJECTION_RATE="100" \
    INJECTION_DURATION="0" \
    INJECTION_COUNT="0" \
    INJECTION_BATCH_SIZE="50" \
    ENABLE_DASHBOARD="true" \
    CONFIG_FILE="/app/config/settings.yaml" \
    PYTHONUNBUFFERED="1"

# Volume for custom configuration
VOLUME ["/app/config"]

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["log-injector"]
