from __future__ import annotations

import json
from collections.abc import AsyncIterator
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
    answer, metadata = generate_answer(model, messages, request.thinking)
    return AskResponse(answer=answer, sources=sources, **metadata)


@router.post("/api/ask/stream")
async def ask_stream(request: AskRequest) -> StreamingResponse:
    model = resolve_generation_model(request.model)
    messages, sources = prepare_answer(request)

    def event(data: dict[str, Any]) -> str:
        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    async def generate() -> AsyncIterator[str]:
        yield event({"type": "sources", "sources": sources})
        yield event({"type": "generation_started"})
        async for item in stream_answer(model, messages, request.thinking):
            yield event(item)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
