# Run DocMind with Docker Compose

Docker Compose runs the complete DocMind stack. You do not need to install Python, create a virtual environment, install Python packages, install Ollama, or install ChromaDB on the host.

## Requirements

- Docker Engine
- Docker Compose v2 (the `docker compose` command)
- Internet access for the first image build and model download
- Enough RAM and disk space for the selected Ollama models and documents

The default configuration uses CPU inference. GPU support is optional and requires NVIDIA drivers plus NVIDIA Container Toolkit on the host.

## Start

Clone the repository and start the stack:

```bash
git clone https://github.com/pzam0101/docmind.git
cd docmind
docker compose up -d --build
```

Open [http://localhost:8000](http://localhost:8000).

On first startup, Compose builds the DocMind image, starts Ollama, downloads `bge-m3` and `qwen3.5:0.8b`, then starts the application. The first run can take several minutes depending on your internet connection. Later starts reuse the downloaded models.

## Useful commands

```bash
# Follow application and model initialization logs
docker compose logs -f docmind ollama-init

# Check service status
docker compose ps

# Stop the stack without deleting data
docker compose down

# Start it again
docker compose up -d

# Update the application image after pulling repository changes
git pull
docker compose up -d --build
```

## Configuration

Defaults work without an environment file. To customize the deployment:

```bash
cp .env.docker.example .env
```

Edit `.env` before running Compose. Available settings include:

- `DOCMIND_PORT`: host port for the web interface (default `8000`).
- `EMBED_MODEL`: Ollama embedding model (default `bge-m3`).
- `LLM_MODEL`: default chat model (default `qwen3.5:0.8b`).
- `MAX_UPLOAD_MB`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K`: ingestion and retrieval settings.

If you change either model name, the initialization service pulls the new model on the next `docker compose up`. Existing Ollama model files are retained.

## Optional NVIDIA GPU

Install and configure NVIDIA Container Toolkit for Docker on the host, then start with the GPU override:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

The standard CPU configuration does not require NVIDIA Container Toolkit.

## Persistent data

Compose creates three named volumes:

| Volume | Contents |
|---|---|
| `docmind_ollama_data` | Downloaded Ollama models |
| `docmind_chroma_data` | ChromaDB index, vectors, and metadata |
| `docmind_uploads_data` | Uploaded source documents |

Stopping or recreating containers does not remove these volumes. **Do not run `docker compose down -v` unless you intend to delete all stored models, indexed documents, and uploaded files.**

## Troubleshooting

If the application does not start, inspect initialization and service logs:

```bash
docker compose ps
docker compose logs ollama
docker compose logs ollama-init
docker compose logs docmind
```

If a model download is interrupted, run:

```bash
docker compose run --rm ollama-init
docker compose up -d docmind
```

The web application has no built-in authentication. Keep it bound to a trusted network and do not expose it directly to the public internet without adding an authentication and TLS layer.
