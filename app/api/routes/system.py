from typing import Any

import ollama
from fastapi import APIRouter

from app.core.config import COLLECTION_NAME, EMBED_MODEL, LLM_MODEL
from app.schemas.system import HealthResponse, ModelsResponse
from app.services.models import local_model_names
from app.services.vector_store import collection

router = APIRouter()


@router.get("/api/health", response_model=HealthResponse)
def health() -> dict[str, Any]:
    ollama_ok = True
    ollama_error = None
    try:
        ollama.list()
    except Exception as exc:
        ollama_ok = False
        ollama_error = str(exc)
    return {
        "status": "ok",
        "ollama_connected": ollama_ok,
        "ollama_error": ollama_error,
        "embedding_model": EMBED_MODEL,
        "llm_model": LLM_MODEL,
        "collection": COLLECTION_NAME,
        "collection_count": collection.count(),
    }


@router.get("/api/models", response_model=ModelsResponse)
def list_local_models() -> dict[str, list[str] | str]:
    return {"models": local_model_names(), "default_model": LLM_MODEL}
