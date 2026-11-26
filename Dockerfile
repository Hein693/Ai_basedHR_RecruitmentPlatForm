# Use official lightweight Python image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000 \
    DB_TYPE=auto

# Install curl for container healthcheck and dos2unix to ensure LF endings
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    dos2unix \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install python dependencies first (enables Docker layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Normalize line endings on entrypoint.sh and make it executable
RUN dos2unix /app/entrypoint.sh \
    && chmod +x /app/entrypoint.sh \
    && mkdir -p /app/uploads /app/data \
    && chmod -R 777 /app/uploads /app/data

# Expose web application port
EXPOSE 5000

# Container healthcheck hitting Flask endpoint
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:5000/login || exit 1

# Launch container via entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]
