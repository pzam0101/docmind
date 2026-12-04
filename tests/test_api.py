from __future__ import annotations

import json

import pytest


def _insert_context(collection):
    collection.upsert(
        ids=["sample:0"],
        documents=["The source explains prompt injection and its risks."],
        embeddings=[[0.1, 0.2]],
        metadatas=[{
            "source": "sample.pdf",
            "page": 1,
            "file_hash": "sample",
            "global_chunk_index": 0,
        }],
    )


def test_application_imports_and_startup(client):
    from main import app

    assert app.title == "DocMind"
    assert "/api/ask" in app.openapi()["paths"]
    assert client.get("/").status_code == 200
    assert client.get("/static/favicon.svg").status_code == 200
    assert client.get("/api/health").json()["collection_count"] == 0


def test_pdf_upload_is_indexed(
    client,
    isolated_collection,
    sample_pdf_bytes,
    tmp_path,
):
    response = client.post(
        "/api/upload",
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 200
    job = response.json()
    assert client.get(f"/api/jobs/{job['job_id']}").json()["status"] == "completed"
    assert isolated_collection.count() == 1
    assert client.get("/api/documents").json()["total_chunks"] == 1
    metadata = isolated_collection.get(include=["metadatas"])["metadatas"][0]
    assert str(tmp_path / "uploads") in metadata["source_path"]


@pytest.mark.parametrize(
    ("filename", "content", "error"),
    [
        ("notes.txt", b"not a PDF", "Only PDF files are accepted."),
        ("broken.pdf", b"not a PDF", "not a valid PDF"),
    ],
)
def test_invalid_upload_is_rejected(
    client,
    isolated_collection,
    filename,
    content,
    error,
):
    response = client.post(
        "/api/upload",
        files={"file": (filename, content, "application/pdf")},
    )

    assert response.status_code == 400
    assert error in response.json()["detail"]
    assert isolated_collection.count() == 0


def test_chat_api_returns_answer_and_sources(client, isolated_collection):
    _insert_context(isolated_collection)

    response = client.post(
        "/api/ask",
        json={
            "question": "What does the document say about prompt injection?",
            "top_k": 1,
            "model": "mock-model",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert "Mock answer" in payload["answer"]
    assert payload["sources"][0]["filename"] == "sample.pdf"
    assert payload["sources"][0]["page"] == 1


def test_llm_connection_failure_returns_gateway_error(
    client,
    isolated_collection,
    monkeypatch,
):
    import ollama

    _insert_context(isolated_collection)

    def fail_chat(**kwargs):
        raise RuntimeError("Ollama is unavailable")

    monkeypatch.setattr(ollama, "chat", fail_chat)
    response = client.post(
        "/api/ask",
        json={"question": "Explain prompt injection", "model": "mock-model"},
    )

    assert response.status_code == 502
    assert "Generation failed: Ollama is unavailable" in response.json()["detail"]


def test_streaming_response_emits_sources_tokens_and_done(
    client,
    isolated_collection,
):
    _insert_context(isolated_collection)

    response = client.post(
        "/api/ask/stream",
        json={
            "question": "Explain prompt injection",
            "top_k": 1,
            "model": "mock-model",
        },
    )

    assert response.status_code == 200
    events = [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert events[0]["type"] == "sources"
    assert any(event["type"] == "token" for event in events)
    assert events[-1]["type"] == "done"
