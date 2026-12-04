from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    ollama_connected: bool
    ollama_error: str | None
    embedding_model: str
    llm_model: str
    collection: str
    collection_count: int


class ModelsResponse(BaseModel):
    models: list[str]
    default_model: str
