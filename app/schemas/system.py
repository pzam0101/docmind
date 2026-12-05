from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    ollama_connected: bool
    ollama_error: str | None
    embedding_model_available: bool | None
    llm_model_available: bool | None
    embedding_model: str
    llm_model: str
    collection: str
    collection_count: int


class ModelsResponse(BaseModel):
    models: list[str]
    default_model: str
