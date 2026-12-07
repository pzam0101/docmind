from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace

import ollama
import pytest
from fastapi import HTTPException

from app.core.config import GENERATION_MAX_TOKENS, GENERATION_OPTIONS
from app.services import llm
from app.services.llm import generate_answer, stream_answer


def _chunk(
    content: str = "",
    *,
    done: bool = False,
    done_reason: str | None = None,
    prompt_eval_count: int | None = None,
    eval_count: int | None = None,
    thinking: str = "",
):
    return SimpleNamespace(
        message=SimpleNamespace(content=content, thinking=thinking),
        done=done,
        done_reason=done_reason,
        prompt_eval_count=prompt_eval_count,
        eval_count=eval_count,
    )


def _mock_stream_client(monkeypatch, chunks):
    state = {"calls": [], "client_closed": False, "stream_closed": False}

    class MockClient:
        def __init__(self, **kwargs):
            state["timeout"] = kwargs.get("timeout")

        async def chat(self, **kwargs):
            state["calls"].append(kwargs)

            async def responses():
                try:
                    for chunk in chunks:
                        if isinstance(chunk, Exception):
                            raise chunk
                        yield chunk
                finally:
                    state["stream_closed"] = True

            return responses()

        async def close(self):
            state["client_closed"] = True

    monkeypatch.setattr(ollama, "AsyncClient", MockClient)
    return state


def _collect_stream(model: str = "mock-qwen", thinking: bool = True):
    async def collect():
        return [
            event
            async for event in stream_answer(
                model,
                [{"role": "user", "content": "question"}],
                thinking,
            )
        ]

    return asyncio.run(collect())


def test_stream_consumes_long_output_and_ignores_empty_chunks(monkeypatch):
    parts = [f"part-{index} " for index in range(120)]
    state = _mock_stream_client(
        monkeypatch,
        [
            *(_chunk(part) for part in parts),
            _chunk(""),
            _chunk(
                done=True,
                done_reason="stop",
                prompt_eval_count=30,
                eval_count=1200,
            ),
        ],
    )

    events = _collect_stream()

    streamed_text = "".join(
        event["text"] for event in events if event["type"] == "token"
    )
    assert streamed_text == "".join(parts)
    assert events[-1]["type"] == "done"
    metadata = next(event for event in events if event["type"] == "metadata")
    assert metadata["output_tokens"] == 1200
    assert state["calls"][0]["think"] is True
    assert state["calls"][0]["options"] == {
        **GENERATION_OPTIONS,
        "num_predict": GENERATION_MAX_TOKENS,
    }
    assert state["calls"][0]["stream"] is True
    assert state["timeout"] is None
    assert state["stream_closed"] is True
    assert state["client_closed"] is True


def test_stream_keeps_thinking_separate_from_answer(monkeypatch):
    state = _mock_stream_client(
        monkeypatch,
        [
            _chunk(thinking="Separate reasoning."),
            _chunk("Final answer.", done=True, done_reason="stop"),
        ],
    )

    events = _collect_stream(thinking=True)

    assert events[0] == {"type": "thinking", "text": "Separate reasoning."}
    assert events[1] == {"type": "token", "text": "Final answer."}
    assert state["calls"][0]["think"] is True
    answer_text = "".join(
        event["text"] for event in events if event["type"] == "token"
    )
    assert answer_text == "Final answer."


def test_stream_reports_ollama_output_limit_without_success(monkeypatch):
    _mock_stream_client(
        monkeypatch,
        [
            _chunk("Partial answer"),
            _chunk(
                done=True,
                done_reason="length",
                eval_count=GENERATION_MAX_TOKENS,
            ),
        ],
    )

    events = _collect_stream()

    assert events[0] == {"type": "token", "text": "Partial answer"}
    assert events[-1]["type"] == "error"
    assert events[-1]["code"] == "token_limit"
    assert events[-1]["limit"] == GENERATION_MAX_TOKENS
    assert not any(event["type"] == "done" for event in events)


def test_stream_detects_token_limit_when_done_reason_is_unavailable(monkeypatch):
    _mock_stream_client(
        monkeypatch,
        [
            _chunk("Partial answer"),
            _chunk(
                done=True,
                eval_count=GENERATION_MAX_TOKENS,
            ),
        ],
    )

    events = _collect_stream()

    assert events[-1]["type"] == "error"
    assert events[-1]["code"] == "token_limit"
    assert not any(event["type"] == "done" for event in events)


def test_stream_requires_ollama_completion_marker(monkeypatch):
    _mock_stream_client(monkeypatch, [_chunk("Partial answer")])

    events = _collect_stream()

    assert events[-1]["type"] == "error"
    assert events[-1]["code"] == "incomplete_stream"
    assert not any(event["type"] == "done" for event in events)


def test_stream_timeout_can_be_configured(monkeypatch):
    monkeypatch.setattr(llm, "OLLAMA_STREAM_TIMEOUT_SECONDS", 180)
    state = _mock_stream_client(
        monkeypatch,
        [_chunk("Complete answer"), _chunk(done=True, done_reason="stop")],
    )

    events = _collect_stream()

    assert events[-1]["type"] == "done"
    assert state["timeout"] == 180


def test_stream_reports_backend_exception_without_logging_prompt(
    monkeypatch,
    caplog,
):
    _mock_stream_client(
        monkeypatch,
        [_chunk("Partial answer"), RuntimeError("connection interrupted")],
    )
    caplog.set_level(logging.INFO, logger="app.services.llm")

    events = _collect_stream()

    assert events[-1]["type"] == "error"
    assert events[-1]["code"] == "generation_failed"
    assert "model=mock-qwen" in caplog.text
    assert "error_type=RuntimeError" in caplog.text
    assert "private document text" not in caplog.text


@pytest.mark.parametrize("thinking", [True, False])
def test_non_stream_generation_passes_thinking_and_uses_configured_limit(
    monkeypatch,
    thinking,
):
    calls = []

    def fake_chat(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            message=SimpleNamespace(content="Complete answer"),
            prompt_eval_count=10,
            eval_count=20,
            done=True,
            done_reason="stop",
        )

    monkeypatch.setattr(ollama, "chat", fake_chat)

    answer, metadata = generate_answer("mock-qwen", [], thinking)

    assert answer == "Complete answer"
    assert metadata["output_tokens"] == 20
    assert calls[0]["think"] is thinking
    assert calls[0]["options"]["num_predict"] == GENERATION_MAX_TOKENS


def test_non_stream_generation_rejects_token_limit_termination(monkeypatch):
    monkeypatch.setattr(
        ollama,
        "chat",
        lambda **kwargs: SimpleNamespace(
            message=SimpleNamespace(content="Partial answer"),
            prompt_eval_count=10,
            eval_count=GENERATION_MAX_TOKENS,
            done=True,
            done_reason="length",
        ),
    )

    with pytest.raises(HTTPException) as error:
        generate_answer("mock-qwen", [], True)
    assert "output limit was reached" in error.value.detail
