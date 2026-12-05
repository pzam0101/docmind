from typing import Any

import ollama
from fastapi import APIRouter

from app.core.config import COLLECTION_NAME, EMBED_MODEL, LLM_MODEL
from app.schemas.system import HealthResponse, ModelsResponse
from app.services.models import local_model_names
from app.services.vector_store import collection

router = APIRouter()


def _model_is_available(model_name: str, available_models: set[str]) -> bool:
    return model_name in available_models or (
        ":" not in model_name and f"{model_name}:latest" in available_models
    )


@router.get("/api/health", response_model=HealthResponse)
def health() -> dict[str, Any]:
    ollama_connected = True
    ollama_error = None
    embedding_model_available = None
    llm_model_available = None
    try:
        response = ollama.list()
    except Exception as exc:
        ollama_connected = False
        ollama_error = str(exc)
    else:
        available_models = {
            model.model for model in response.models if model.model
        }
        embedding_model_available = _model_is_available(
            EMBED_MODEL,
            available_models,
        )
        llm_model_available = _model_is_available(LLM_MODEL, available_models)
        missing_models = [
            model_name
            for model_name, available in (
                (EMBED_MODEL, embedding_model_available),
                (LLM_MODEL, llm_model_available),
            )
            if not available
        ]
        if missing_models:
            ollama_error = (
                "Configured Ollama model(s) are not installed: "
                f"{', '.join(missing_models)}."
            )
    return {
        "status": (
            "ok"
            if ollama_connected
            and embedding_model_available
            and llm_model_available
            else "degraded"
        ),
        "ollama_connected": ollama_connected,
        "ollama_error": ollama_error,
        "embedding_model_available": embedding_model_available,
        "llm_model_available": llm_model_available,
        "embedding_model": EMBED_MODEL,
        "llm_model": LLM_MODEL,
        "collection": COLLECTION_NAME,
        "collection_count": collection.count(),
    }


@router.get("/api/models", response_model=ModelsResponse)
def list_local_models() -> dict[str, list[str] | str]:
    return {"models": local_model_names(), "default_model": LLM_MODEL}
