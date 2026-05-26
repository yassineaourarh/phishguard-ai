# ── PhishGuard AI — container image ────────────────────────────────
FROM python:3.11-slim

# System deps kept minimal; build tools needed by some ML wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . .

# Streamlit (8501) + tracking server (8502)
EXPOSE 8501 8502

# The Gemini API key is injected at runtime, never baked into the image:
#   docker run -e GEMINI_API_KEY=*** -p 8501:8501 phishguard
ENV GEMINI_API_KEY=""

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://localhost:8501/_stcore/health'); sys.exit(0)" || exit 1

CMD ["streamlit", "run", "streamlit_app.py", \
     "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
