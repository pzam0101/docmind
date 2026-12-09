from __future__ import annotations

import os
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = PROJECT_ROOT / "app" / "static"
UPLOAD_DIR = PROJECT_ROOT / "uploads"


def _project_path(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


CHROMA_PATH = _project_path(os.getenv("CHROMA_PATH") or "./chroma_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "pdf_knowledge")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:0.8b")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "16"))
TOP_K = int(os.getenv("TOP_K", "5"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
EXIFTOOL_PATH = os.getenv("EXIFTOOL_PATH") or shutil.which("exiftool")
GENERATION_MAX_TOKENS = int(os.getenv("GENERATION_MAX_TOKENS", "10000"))
OLLAMA_STREAM_TIMEOUT_SECONDS = float(
    os.getenv("OLLAMA_STREAM_TIMEOUT_SECONDS", "0")
)
if GENERATION_MAX_TOKENS < 1:
    raise ValueError("GENERATION_MAX_TOKENS must be greater than zero.")
if OLLAMA_STREAM_TIMEOUT_SECONDS < 0:
    raise ValueError("OLLAMA_STREAM_TIMEOUT_SECONDS cannot be negative.")
GENERATION_OPTIONS = {"temperature": 0.2, "top_p": 0.8}
