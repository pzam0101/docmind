from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

import ollama
from fastapi import HTTPException

from app.core.config import (
    GENERATION_MAX_TOKENS,
    GENERATION_OPTIONS,
    OLLAMA_STREAM_TIMEOUT_SECONDS,
)

logger = logging.getLogger(__name__)
_TOKEN_LIMIT_REASONS = {"length", "max_token", "max_tokens"}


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


def _hit_output_limit(done_reason: str | None, output_tokens: int | None) -> bool:
    reason = (done_reason or "").lower()
    if reason in _TOKEN_LIMIT_REASONS:
        return True
    return (
        output_tokens is not None
        and output_tokens >= GENERATION_MAX_TOKENS
        and reason not in {"stop", "end_turn"}
    )


def _prompt_char_count(messages: list[dict[str, str]]) -> int:
    return sum(len(message.get("content", "")) for message in messages)


def generate_answer(
    model: str,
    messages: list[dict[str, str]],
    thinking: bool,
) -> tuple[str, dict[str, Any]]:
    started_at = time.perf_counter()
    options = {**GENERATION_OPTIONS, "num_predict": GENERATION_MAX_TOKENS}
    logger.info(
        "Starting Ollama generation model=%s think=%s options=%s prompt_chars=%s",
        model,
        thinking,
        options,
        _prompt_char_count(messages),
    )
    try:
        response = ollama.chat(
            model=model,
            messages=messages,
            think=thinking,
            stream=False,
            options=options,
        )
        answer = getattr(response.message, "content", None) or ""
        done_reason = getattr(response, "done_reason", None)
        metrics = response_metrics(response, time.perf_counter() - started_at)
        if getattr(response, "done", None) is False:
            raise RuntimeError("Ollama returned a response without a completion marker.")
        if _hit_output_limit(done_reason, metrics["output_tokens"]):
            raise RuntimeError(
                f"Response may be incomplete: the {GENERATION_MAX_TOKENS}-token "
                "output limit was reached."
            )
        if not answer.strip():
            raise RuntimeError("The model returned an empty answer.")
        logger.info(
            "Ollama generation completed model=%s output_tokens=%s "
            "done_reason=%s duration_seconds=%.3f",
            model,
            metrics["output_tokens"],
            done_reason or "unspecified",
            time.perf_counter() - started_at,
        )
    except Exception as exc:
        logger.error(
            "Ollama generation failed model=%s error_type=%s "
            "duration_seconds=%.3f",
            model,
            type(exc).__name__,
            time.perf_counter() - started_at,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Generation failed: {exc}",
        ) from exc
    return answer, metrics


async def stream_answer(
    model: str,
    messages: list[dict[str, str]],
    thinking: bool,
) -> AsyncIterator[dict[str, Any]]:
    started_at = time.perf_counter()
    input_tokens: int | None = None
    output_tokens: int | None = None
    answer_parts: list[str] = []
    done_received = False
    done_reason: str | None = None
    client = None
    stream = None
    options = {**GENERATION_OPTIONS, "num_predict": GENERATION_MAX_TOKENS}
    timeout = OLLAMA_STREAM_TIMEOUT_SECONDS or None
    logger.info(
        "Starting Ollama stream model=%s think=%s options=%s "
        "timeout_seconds=%s prompt_chars=%s",
        model,
        thinking,
        options,
        timeout if timeout is not None else "disabled",
        _prompt_char_count(messages),
    )
    try:
        client = ollama.AsyncClient(timeout=timeout)
        stream = await client.chat(
            model=model,
            messages=messages,
            think=thinking,
            stream=True,
            options=options,
        )
        async for chunk in stream:
            if type(getattr(chunk, "prompt_eval_count", None)) is int:
                input_tokens = chunk.prompt_eval_count
            if type(getattr(chunk, "eval_count", None)) is int:
                output_tokens = chunk.eval_count
            if getattr(chunk, "done", None) is True:
                done_received = True
                done_reason = getattr(chunk, "done_reason", None)
            thinking_content = getattr(chunk.message, "thinking", None) or ""
            if thinking_content:
                yield {"type": "thinking", "text": thinking_content}
            content = getattr(chunk.message, "content", None) or ""
            if content:
                answer_parts.append(content)
                yield {"type": "token", "text": content}

        duration = time.perf_counter() - started_at
        if not done_received:
            logger.error(
                "Ollama stream ended without a completion marker model=%s "
                "output_tokens=%s duration_seconds=%.3f",
                model,
                output_tokens,
                duration,
            )
            yield {
                "type": "error",
                "code": "incomplete_stream",
                "message": "Ollama ended the stream before confirming completion.",
            }
            return
        if _hit_output_limit(done_reason, output_tokens):
            logger.warning(
                "Ollama stream reached output limit model=%s output_tokens=%s "
                "done_reason=%s duration_seconds=%.3f",
                model,
                output_tokens,
                done_reason or "unspecified",
                duration,
            )
            yield {
                "type": "error",
                "code": "token_limit",
                "limit": GENERATION_MAX_TOKENS,
                "message": (
                    "The response may be incomplete because the configured "
                    "output token limit was reached."
                ),
            }
            return
        if not "".join(answer_parts).strip():
            logger.warning(
                "Ollama completed with an empty answer model=%s "
                "done_reason=%s duration_seconds=%.3f",
                model,
                done_reason or "unspecified",
                duration,
            )
            yield {
                "type": "error",
                "code": "empty_response",
                "message": "The model returned an empty answer.",
            }
            return
        logger.info(
            "Ollama stream completed model=%s output_tokens=%s done_reason=%s "
            "duration_seconds=%.3f",
            model,
            output_tokens,
            done_reason or "unspecified",
            duration,
        )
        yield {
            "type": "metadata",
            **token_metrics(input_tokens, output_tokens, duration),
        }
        yield {"type": "done"}
    except asyncio.CancelledError:
        logger.info(
            "Ollama stream cancelled or client disconnected model=%s output_tokens=%s "
            "duration_seconds=%.3f",
            model,
            output_tokens,
            time.perf_counter() - started_at,
        )
        raise
    except Exception as exc:
        logger.error(
            "Ollama stream failed model=%s error_type=%s output_tokens=%s "
            "duration_seconds=%.3f",
            model,
            type(exc).__name__,
            output_tokens,
            time.perf_counter() - started_at,
        )
        yield {
            "type": "error",
            "code": "generation_failed",
            "message": f"Generation failed: {exc}",
        }
    finally:
        close = getattr(stream, "aclose", None)
        try:
            if close:
                await close()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning(
                "Ollama stream cleanup failed model=%s error_type=%s",
                model,
                type(exc).__name__,
            )
        finally:
            if client is not None:
                try:
                    await client.close()
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.warning(
                        "Ollama client cleanup failed model=%s error_type=%s",
                        model,
                        type(exc).__name__,
                    )
