FROM python:3.11-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Playwright browser (for browser tool)
RUN python3 -m playwright install chromium 2>/dev/null || true
RUN python3 -m playwright install-deps chromium 2>/dev/null || true

# Pre-cache embedding model
RUN python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')" 2>/dev/null || true

# Copy project
COPY . .

# Expose web UI
EXPOSE 8890

# Data volume
VOLUME ["/app/data"]

# Default: run web server with local provider
CMD ["python3", "-m", "uvicorn", "denia.web.server:app", "--host", "0.0.0.0", "--port", "8890", "--workers", "1"]
