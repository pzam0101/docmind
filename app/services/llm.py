from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator
from typing import Any

import ollama
from fastapi import HTTPException

from app.core.config import GENERATION_OPTIONS, THINKING_TOKEN_LIMIT

logger = logging.getLogger(__name__)


def response_metrics(response: Any, elapsed: float) -> dict[str, Any]:
    input_tokens = getattr(response, "prompt_eval_count", None)
    output_tokens = getattr(response, "eval_count", None)
    return token_metrics(input_tokens, output_tokens, elapsed)


def token_metrics(
    input_tokens: int | None,
    output_tokens: int | None,
    elapsed: float,
) -> dict[str, Any]:
    if type(input_tokens) is not int:
        input_tokens = None
    if type(output_tokens) is not int:
        output_tokens = None
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": (
            input_tokens + output_tokens
            if input_tokens is not None and output_tokens is not None
            else None
        ),
        "generation_time_seconds": round(elapsed, 3),
    }


def add_token_counts(first: int | None, second: int | None) -> int | None:
    if first is None or second is None:
        return None
    return first + second


def generate_answer(
    model: str,
    messages: list[dict[str, str]],
) -> tuple[str, dict[str, Any]]:
    started_at = time.perf_counter()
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
            previous_metrics = response_metrics(response, 0)
            response = ollama.chat(
                model=model,
                messages=messages,
                think=False,
                stream=False,
                options=GENERATION_OPTIONS.copy(),
            )
            answer = response.message.content or ""
            metrics = response_metrics(response, time.perf_counter() - started_at)
            metrics["input_tokens"] = add_token_counts(
                previous_metrics["input_tokens"],
                metrics["input_tokens"],
            )
            metrics["output_tokens"] = add_token_counts(
                previous_metrics["output_tokens"],
                metrics["output_tokens"],
            )
            metrics["total_tokens"] = (
                metrics["input_tokens"] + metrics["output_tokens"]
                if metrics["input_tokens"] is not None
                and metrics["output_tokens"] is not None
                else None
            )
        else:
            metrics = response_metrics(response, time.perf_counter() - started_at)
        if not answer.strip():
            raise RuntimeError(
                "The model returned an empty answer after retrying without thinking."
            )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Generation failed: {exc}",
        ) from exc
    return answer, metrics


async def stream_answer(
    model: str,
    messages: list[dict[str, str]],
) -> AsyncIterator[dict[str, Any]]:
    client = ollama.AsyncClient()
    started_at = time.perf_counter()
    input_tokens: int | None = None
    output_tokens: int | None = None
    answer_parts: list[str] = []
    stream = None
    try:
        stream = await client.chat(
            model=model,
            messages=messages,
            think=True,
            stream=True,
            options={**GENERATION_OPTIONS, "num_predict": THINKING_TOKEN_LIMIT},
        )
        async for chunk in stream:
            if type(getattr(chunk, "prompt_eval_count", None)) is int:
                input_tokens = chunk.prompt_eval_count
            if type(getattr(chunk, "eval_count", None)) is int:
                output_tokens = chunk.eval_count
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
            previous_input_tokens = input_tokens
            previous_output_tokens = output_tokens
            stream = await client.chat(
                model=model,
                messages=messages,
                think=False,
                stream=True,
                options=GENERATION_OPTIONS.copy(),
            )
            fallback_input_tokens: int | None = None
            fallback_output_tokens: int | None = None
            async for chunk in stream:
                if type(getattr(chunk, "prompt_eval_count", None)) is int:
                    fallback_input_tokens = chunk.prompt_eval_count
                if type(getattr(chunk, "eval_count", None)) is int:
                    fallback_output_tokens = chunk.eval_count
                content = getattr(chunk.message, "content", None) or ""
                if content:
                    answer_parts.append(content)
                    yield {"type": "token", "text": content}
            input_tokens = add_token_counts(
                previous_input_tokens,
                fallback_input_tokens,
            )
            output_tokens = add_token_counts(
                previous_output_tokens,
                fallback_output_tokens,
            )

        if not "".join(answer_parts).strip():
            yield {
                "type": "error",
                "message": (
                    "The model returned an empty answer after retrying "
                    "without thinking."
                ),
            }
            return
        yield {
            "type": "metadata",
            **token_metrics(input_tokens, output_tokens, time.perf_counter() - started_at),
        }
        yield {"type": "done"}
    except Exception as exc:
        yield {"type": "error", "message": f"Generation failed: {exc}"}
    finally:
        close = getattr(stream, "aclose", None)
        try:
            if close:
                await close()
        finally:
            await client.close()
