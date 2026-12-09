FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Runtime libraries support document inspection and optional image metadata extraction.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        libmagic1 \
        libimage-exiftool-perl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY . .

# Keep writable application data in explicit directories for Docker volumes.
RUN useradd --system --uid 10001 --create-home docmind \
    && mkdir -p /app/chroma_db /app/uploads \
    && chown -R docmind:docmind /app

ENV CHROMA_PATH=/app/chroma_db \
    EXIFTOOL_PATH=/usr/bin/exiftool

USER docmind

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health', timeout=4)" || exit 1

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
