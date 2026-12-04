from __future__ import annotations

import logging

import ollama
from fastapi import HTTPException

from app.core.config import LLM_MODEL

logger = logging.getLogger(__name__)


def local_model_names() -> list[str]:
    try:
        response = ollama.list()
    except Exception as exc:
        logger.warning("Unable to list local Ollama models: %s", exc)
        raise HTTPException(
            status_code=503,
            detail=f"Ollama is unavailable: {exc}",
        ) from exc
    return sorted({model.model for model in response.models if model.model})


def resolve_generation_model(requested_model: str | None) -> str:
    models = local_model_names()
    if not models:
        raise HTTPException(
            status_code=503,
            detail=(
                "No local Ollama models are installed. "
                "Install a model and refresh the list."
            ),
        )
    model = requested_model or LLM_MODEL
    if model not in models:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Model '{model}' is not installed locally. "
                "Refresh the model list and select an available model."
            ),
        )
    return model
