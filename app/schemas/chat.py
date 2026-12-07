from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.core.config import TOP_K


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    top_k: int = Field(default=TOP_K, ge=1, le=20)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)
    model: str | None = Field(default=None, min_length=1, max_length=200)
    thinking: bool = True


class SourceReference(BaseModel):
    filename: str
    page: int | str | None = None
    sheet_name: str | None = None
    slide_number: int | None = None
    distance: float | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceReference]
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    generation_time_seconds: float | None = None
