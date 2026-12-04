from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import ollama
from fastapi import HTTPException

from app.core.config import GENERATION_OPTIONS, THINKING_TOKEN_LIMIT

logger = logging.getLogger(__name__)


def generate_answer(model: str, messages: list[dict[str, str]]) -> str:
    try:
        response = ollama.chat(
            model=model,
            messages=messages,
            think=True,
            stream=False,
            options={**GENERATION_OPTIONS, "num_predict": THINKING_TOKEN_LIMIT},
        )
        answer = response.message.content or ""
        if not answer.strip():
            logger.warning(
                "Ollama returned no answer with thinking enabled; retrying without thinking."
            )
            response = ollama.chat(
                model=model,
                messages=messages,
                think=False,
                stream=False,
                options=GENERATION_OPTIONS.copy(),
            )
            answer = response.message.content or ""
        if not answer.strip():
            raise RuntimeError(
                "The model returned an empty answer after retrying without thinking."
            )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Generation failed: {exc}",
        ) from exc
    return answer


def stream_answer(
    model: str,
    messages: list[dict[str, str]],
) -> Iterator[dict[str, Any]]:
    answer_parts = []
    try:
        for chunk in ollama.chat(
            model=model,
            messages=messages,
            think=True,
            stream=True,
            options={**GENERATION_OPTIONS, "num_predict": THINKING_TOKEN_LIMIT},
        ):
            content = getattr(chunk.message, "content", None) or ""
            if content:
                answer_parts.append(content)
                yield {"type": "token", "text": content}

        if not "".join(answer_parts).strip():
            logger.warning(
                "Ollama returned no streamed answer with thinking enabled; "
                "retrying without thinking."
            )
            yield {
                "type": "status",
                "message": (
                    "Thinking did not produce an answer; "
                    "generating the final response."
                ),
            }
            for chunk in ollama.chat(
                model=model,
                messages=messages,
                think=False,
                stream=True,
                options=GENERATION_OPTIONS.copy(),
            ):
                content = getattr(chunk.message, "content", None) or ""
                if content:
                    answer_parts.append(content)
                    yield {"type": "token", "text": content}

        if not "".join(answer_parts).strip():
            yield {
                "type": "error",
                "message": (
                    "The model returned an empty answer after retrying "
                    "without thinking."
                ),
            }
            return
        yield {"type": "done"}
    except Exception as exc:
        yield {"type": "error", "message": f"Generation failed: {exc}"}
