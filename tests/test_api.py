from __future__ import annotations

import asyncio
import json

import pytest

from app.services.llm import response_metrics, stream_answer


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
    favicon = client.get("/static/favicon.svg")
    assert favicon.status_code == 200
    assert favicon.headers["content-type"] == "image/svg+xml"
    for path, content_type in (
        ("/static/css/style.css", "text/css"),
        ("/static/js/sse.js", "javascript"),
        ("/static/js/app.js", "javascript"),
    ):
        asset = client.get(path)
        assert asset.status_code == 200
        assert content_type in asset.headers["content-type"]
    assert client.get("/api/health").json()["collection_count"] == 0


def test_health_reports_missing_configured_models(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["ollama_connected"] is True
    assert payload["embedding_model_available"] is False
    assert payload["llm_model_available"] is False
    assert "bge-m3" in payload["ollama_error"]


def test_health_accepts_ollama_default_tag_for_embedding_model(
    client,
    monkeypatch,
):
    from types import SimpleNamespace

    from app.api.routes import system

    monkeypatch.setattr(
        system.ollama,
        "list",
        lambda: SimpleNamespace(models=[
            SimpleNamespace(model="bge-m3:latest"),
            SimpleNamespace(model="qwen3.5:0.8b"),
        ]),
    )

    payload = client.get("/api/health").json()

    assert payload["status"] == "ok"
    assert payload["embedding_model_available"] is True
    assert payload["llm_model_available"] is True
    assert payload["ollama_error"] is None


def test_health_reports_ollama_connection_failure(
    client,
    monkeypatch,
):
    from app.api.routes import system

    def fail_list():
        raise RuntimeError("Ollama is unavailable")

    monkeypatch.setattr(system.ollama, "list", fail_list)

    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["ollama_connected"] is False
    assert payload["embedding_model_available"] is None
    assert payload["llm_model_available"] is None
    assert payload["ollama_error"] == "Ollama is unavailable"


def test_model_list_reports_ollama_connection_failure(client, monkeypatch):
    import ollama

    def fail_list():
        raise RuntimeError("Ollama is unavailable")

    monkeypatch.setattr(ollama, "list", fail_list)

    response = client.get("/api/models")

    assert response.status_code == 503
    assert "Ollama is unavailable" in response.json()["detail"]


def test_uninstalled_chat_model_returns_actionable_error(client):
    response = client.post(
        "/api/ask",
        json={"question": "Explain the document", "model": "missing-model"},
    )

    assert response.status_code == 400
    assert "missing-model" in response.json()["detail"]
    assert "not installed locally" in response.json()["detail"]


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
    assert metadata["document_type"] == "pdf"
    assert metadata["page"] == 1


def test_csv_upload_indexes_and_retrieves_document_without_page_citation(
    client,
    isolated_collection,
    sample_csv_bytes,
):
    response = client.post(
        "/api/upload",
        files={"file": ("metrics.csv", sample_csv_bytes, "text/csv")},
    )

    assert response.status_code == 200
    job = response.json()
    assert client.get(f"/api/jobs/{job['job_id']}").json()["status"] == "completed"
    document = client.get("/api/documents").json()["documents"][0]
    assert document["filename"] == "metrics.csv"
    assert document["document_type"] == "csv"
    metadata = isolated_collection.get(include=["metadatas"])["metadatas"][0]
    assert metadata["source"] == "metrics.csv"
    assert metadata["document_type"] == "csv"
    assert "page" not in metadata

    answer = client.post(
        "/api/ask",
        json={"question": "What does this CSV say?", "model": "mock-model"},
    )

    assert answer.status_code == 200
    assert answer.json()["sources"][0]["filename"] == "metrics.csv"
    assert answer.json()["sources"][0]["page"] is None


def test_legacy_pdf_records_remain_listed_with_inferred_type(
    client,
    isolated_collection,
):
    isolated_collection.upsert(
        ids=["legacy-pdf:0"],
        documents=["Legacy PDF content remains searchable."],
        embeddings=[[0.1, 0.2]],
        metadatas=[{
            "source": "legacy.pdf",
            "source_path": "uploads/legacy.pdf",
            "file_hash": "legacy-pdf",
            "global_chunk_index": 0,
            "page": 4,
            "page_chunk_index": 0,
        }],
    )

    documents = client.get("/api/documents").json()["documents"]

    assert documents == [{
        "file_hash": "legacy-pdf",
        "filename": "legacy.pdf",
        "chunks": 1,
        "document_type": "pdf",
    }]


def test_cancelled_ingestion_removes_only_its_new_chunks(
    isolated_collection,
    monkeypatch,
    tmp_path,
):
    from app.services import ingestion

    isolated_collection.upsert(
        ids=["sample:0"],
        documents=["Previously indexed text"],
        embeddings=[[0.1, 0.2]],
        metadatas=[{
            "source": "sample.pdf",
            "source_path": str(tmp_path / "existing.pdf"),
            "file_hash": "sample",
            "global_chunk_index": 0,
            "page": 1,
            "page_chunk_index": 0,
        }],
    )
    pdf_path = tmp_path / "cancelled.pdf"
    pdf_path.write_bytes(b"%PDF-")
    job = ingestion.create_ingestion_job("sample.pdf", "sample")
    chunks = [
        {
            "global_chunk_index": index,
            "text": f"chunk {index}",
            "page": 1,
            "page_chunk_index": index,
        }
        for index in range(3)
    ]
    monkeypatch.setattr(ingestion, "extract_document_chunks", lambda path: chunks)
    monkeypatch.setattr(ingestion, "embed_texts", lambda texts: [[0.3, 0.4] for _ in texts])
    monkeypatch.setattr(ingestion, "EMBED_BATCH_SIZE", 1)
    original_upsert = isolated_collection.upsert

    def upsert_then_cancel(**kwargs):
        original_upsert(**kwargs)
        ingestion.request_ingestion_cancel(job["job_id"])

    monkeypatch.setattr(isolated_collection, "upsert", upsert_then_cancel)
    ingestion.run_ingestion(job["job_id"], pdf_path, "sample.pdf", "sample")

    assert ingestion.get_ingestion_job(job["job_id"])["status"] == "cancelled"
    assert isolated_collection.get()["ids"] == ["sample:0"]
    assert pdf_path.exists() is False


def test_ingestion_persists_document_type_and_available_location_metadata(
    isolated_collection,
    monkeypatch,
    tmp_path,
):
    from app.services import ingestion

    document_path = tmp_path / "slides.pptx"
    document_path.write_bytes(b"test document")
    job = ingestion.create_ingestion_job(
        "slides.pptx",
        "slides-hash",
        document_type="pptx",
    )
    monkeypatch.setattr(
        ingestion,
        "extract_document_chunks",
        lambda path: [{
            "global_chunk_index": 0,
            "page_chunk_index": 0,
            "slide_number": 2,
            "text": "Presentation content.",
        }],
    )
    monkeypatch.setattr(
        ingestion,
        "embed_texts",
        lambda texts: [[0.3, 0.4] for _ in texts],
    )

    ingestion.run_ingestion(
        job["job_id"],
        document_path,
        "slides.pptx",
        "slides-hash",
    )

    metadata = isolated_collection.get(include=["metadatas"])["metadatas"][0]
    assert metadata["source"] == "slides.pptx"
    assert metadata["document_type"] == "pptx"
    assert metadata["slide_number"] == 2
    assert "page" not in metadata


def test_job_cancellation_endpoint_marks_active_job(client):
    from app.services.ingestion import create_ingestion_job

    job = create_ingestion_job("sample.pdf", "sample")
    response = client.delete(f"/api/jobs/{job['job_id']}")

    assert response.status_code == 200
    assert response.json()["status"] == "cancelling"


def test_upload_cancelled_before_processing_leaves_no_file(
    client,
    isolated_collection,
    sample_pdf_bytes,
):
    import uuid

    from app.services.documents import UPLOAD_DIR

    upload_id = str(uuid.uuid4())
    cancellation = client.delete(f"/api/jobs/{upload_id}")
    assert cancellation.status_code == 200
    assert cancellation.json()["status"] == "cancelling"

    response = client.post(
        "/api/upload",
        headers={"X-Upload-ID": upload_id},
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 409
    assert list(UPLOAD_DIR.iterdir()) == []


def test_interrupted_upload_removes_partial_file(isolated_collection):
    import asyncio

    from app.services.documents import UPLOAD_DIR, save_document_upload

    class InterruptedUpload:
        filename = "interrupted.pdf"

        def __init__(self):
            self.read_count = 0

        async def read(self, size):
            self.read_count += 1
            if self.read_count == 1:
                return b"%PDF-partial"
            raise asyncio.CancelledError

        async def close(self):
            pass

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(save_document_upload(InterruptedUpload()))

    assert list(UPLOAD_DIR.iterdir()) == []


def test_cancelled_upload_close_removes_saved_file(isolated_collection):
    import asyncio

    from app.services.documents import UPLOAD_DIR, save_document_upload

    class CancelledCloseUpload:
        filename = "interrupted.pdf"

        async def read(self, size):
            return b""

        async def close(self):
            raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(save_document_upload(CancelledCloseUpload()))

    assert list(UPLOAD_DIR.iterdir()) == []


@pytest.mark.parametrize(
    ("filename", "content", "error"),
    [
        ("notes.txt", b"not a PDF", "Unsupported file format"),
        ("broken.pdf", b"not a PDF", "not a valid PDF"),
        ("broken.docx", b"not a ZIP archive", "invalid"),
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


def test_empty_pdf_extraction_fails_without_indexing(
    client,
    isolated_collection,
):
    import pymupdf

    pdf = pymupdf.open()
    pdf.new_page()
    content = pdf.tobytes()
    pdf.close()

    response = client.post(
        "/api/upload",
        files={"file": ("empty.pdf", content, "application/pdf")},
    )

    assert response.status_code == 200
    job = client.get(f"/api/jobs/{response.json()['job_id']}").json()
    assert job["status"] == "failed"
    assert "Scanned PDFs" in job["message"]
    assert isolated_collection.count() == 0


def test_upload_filename_path_is_sanitized_and_preserved_in_metadata(
    client,
    isolated_collection,
    sample_csv_bytes,
):
    response = client.post(
        "/api/upload",
        files={"file": ("../../private/report.csv", sample_csv_bytes, "text/csv")},
    )

    assert response.status_code == 200
    metadata = isolated_collection.get(include=["metadatas"])["metadatas"][0]
    assert metadata["source"] == "report.csv"
    assert "/private/report.csv" not in metadata["source_path"]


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


def test_streaming_response_emits_sources_tokens_usage_and_done(
    client,
    isolated_collection,
    mock_ollama,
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
    metadata = next(event for event in events if event["type"] == "metadata")
    assert metadata["input_tokens"] == 10
    assert metadata["output_tokens"] == 5
    assert metadata["total_tokens"] == 15
    assert metadata["generation_time_seconds"] >= 0
    assert events[-1]["type"] == "done"
    assert mock_ollama["thinking"] == [True]
    assert mock_ollama["stream_closed"] == 1
    assert mock_ollama["client_closed"] == 1


def test_streaming_api_passes_disabled_thinking_to_ollama(
    client,
    isolated_collection,
    mock_ollama,
):
    _insert_context(isolated_collection)

    response = client.post(
        "/api/ask/stream",
        json={
            "question": "Explain prompt injection",
            "top_k": 1,
            "model": "mock-model",
            "thinking": False,
        },
    )

    assert response.status_code == 200
    assert mock_ollama["thinking"] == [False]
    events = [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert events[-1]["type"] == "done"


def test_persian_context_and_stream_preserve_unicode(
    client,
    isolated_collection,
    monkeypatch,
):
    from app.api.routes import chat

    isolated_collection.upsert(
        ids=["persian:0"],
        documents=["این سند دربارهٔ پردازش زبان فارسی است."],
        embeddings=[[0.1, 0.2]],
        metadatas=[{
            "source": "گزارش.pdf",
            "page": 2,
            "file_hash": "persian",
            "global_chunk_index": 0,
        }],
    )

    async def stream_persian_answer(model, messages, thinking):
        assert thinking is True
        assert "پردازش زبان فارسی" in messages[0]["content"]
        yield {"type": "token", "text": "پاسخ فارسی"}
        yield {"type": "done"}

    monkeypatch.setattr(chat, "stream_answer", stream_persian_answer)
    response = client.post(
        "/api/ask/stream",
        json={
            "question": "این سند دربارهٔ چیست؟",
            "top_k": 1,
            "model": "mock-model",
        },
    )

    assert response.status_code == 200
    assert "پاسخ فارسی" in response.text
    assert "گزارش.pdf" in response.text


def test_non_streaming_response_includes_actual_usage_and_duration(
    client,
    isolated_collection,
):
    _insert_context(isolated_collection)

    response = client.post(
        "/api/ask",
        json={"question": "Explain prompt injection", "model": "mock-model"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["input_tokens"] == 10
    assert payload["output_tokens"] == 5
    assert payload["total_tokens"] == 15
    assert payload["generation_time_seconds"] >= 0


def test_missing_llm_token_usage_is_not_estimated():
    metrics = response_metrics(object(), 0.25)

    assert metrics == {
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
        "generation_time_seconds": 0.25,
    }


def test_stream_generator_closes_ollama_connection_when_cancelled(
    monkeypatch,
):
    import ollama

    state = {"stream_closed": False, "client_closed": False}

    class BlockingClient:
        def __init__(self, **kwargs):
            assert kwargs["timeout"] is None

        async def chat(self, **kwargs):
            async def chunks():
                try:
                    yield type(
                        "Chunk",
                        (),
                        {
                            "message": type(
                                "Message",
                                (),
                                {"content": "Partial answer"},
                            )(),
                            "prompt_eval_count": None,
                            "eval_count": None,
                            "done": False,
                        },
                    )()
                    await asyncio.Event().wait()
                finally:
                    state["stream_closed"] = True

            return chunks()

        async def close(self):
            state["client_closed"] = True

    monkeypatch.setattr(ollama, "AsyncClient", BlockingClient)

    async def cancel_stream():
        generator = stream_answer("mock-model", [], True)
        assert (await anext(generator))["text"] == "Partial answer"
        await generator.aclose()

    asyncio.run(cancel_stream())
    assert state == {"stream_closed": True, "client_closed": True}
