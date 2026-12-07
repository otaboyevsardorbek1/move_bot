FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m botuser

# Copy requirements first for caching
COPY requirements.txt pyproject.toml ./

# Install deps
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Change ownership
RUN chown -R botuser:botuser /app

USER botuser

# Expose port for webhook (if needed)
EXPOSE 8080

# Default command: run in polling mode
CMD ["python", "-m", "app.main"]