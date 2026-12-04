from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas.chat import AskRequest, AskResponse
from app.services.llm import generate_answer, stream_answer
from app.services.models import resolve_generation_model
from app.services.rag import prepare_answer

router = APIRouter()


@router.post("/api/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    model = resolve_generation_model(request.model)
    messages, sources = prepare_answer(request)
    return AskResponse(answer=generate_answer(model, messages), sources=sources)


@router.post("/api/ask/stream")
def ask_stream(request: AskRequest) -> StreamingResponse:
    model = resolve_generation_model(request.model)
    messages, sources = prepare_answer(request)

    def event(data: dict[str, Any]) -> str:
        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    def generate() -> Iterator[str]:
        yield event({"type": "sources", "sources": sources})
        yield from (event(item) for item in stream_answer(model, messages))

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
