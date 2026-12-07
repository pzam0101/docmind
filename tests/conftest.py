from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import chromadb
import ollama
import pymupdf
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

_ORIGINAL_CHROMA_PATH = os.environ.get("CHROMA_PATH")
_TEST_STORAGE = tempfile.TemporaryDirectory(prefix="docmind-pytest-")
os.environ["CHROMA_PATH"] = str(Path(_TEST_STORAGE.name) / "default-chroma")


@pytest.fixture
def isolated_collection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app.api.routes import system
    from app.services import (
        documents,
        ingestion,
        knowledge_base,
        rag,
        vector_store,
    )

    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    collection = client.get_or_create_collection("pytest-documents")

    for service in (documents, ingestion, knowledge_base, rag, system, vector_store):
        monkeypatch.setattr(service, "collection", collection)

    upload_directory = tmp_path / "uploads"
    upload_directory.mkdir()
    monkeypatch.setattr(documents, "UPLOAD_DIR", upload_directory)
    monkeypatch.setattr(ingestion, "jobs", {})
    try:
        yield collection
    finally:
        client._system.stop()


@pytest.fixture
def mock_ollama(monkeypatch: pytest.MonkeyPatch):
    state = {
        "stream_closed": 0,
        "client_closed": 0,
        "timeout": None,
        "thinking": [],
    }

    def list_models():
        return SimpleNamespace(
            models=[SimpleNamespace(model="mock-model")]
        )

    def embed_texts(model: str, input: list[str]):
        return {"embeddings": [[0.1, 0.2] for _ in input]}

    def chat(model: str, messages: list[dict], stream: bool = False, **kwargs):
        chunk = SimpleNamespace(
            message=SimpleNamespace(
                content="Mock answer grounded in [sample.pdf, page 1]."
            ),
            prompt_eval_count=10,
            eval_count=5,
        )
        return iter([chunk]) if stream else chunk

    class MockAsyncClient:
        def __init__(self, **kwargs):
            state["timeout"] = kwargs.get("timeout")

        async def chat(self, model: str, messages: list[dict], **kwargs):
            state["thinking"].append(kwargs["think"])

            async def chunks():
                try:
                    yield SimpleNamespace(
                        message=SimpleNamespace(content="Mock streamed answer."),
                        prompt_eval_count=None,
                        eval_count=None,
                        done=False,
                    )
                    yield SimpleNamespace(
                        message=SimpleNamespace(content=""),
                        prompt_eval_count=10,
                        eval_count=5,
                        done=True,
                        done_reason="stop",
                    )
                finally:
                    state["stream_closed"] += 1

            return chunks()

        async def close(self):
            state["client_closed"] += 1

    monkeypatch.setattr(ollama, "list", list_models)
    monkeypatch.setattr(ollama, "embed", embed_texts)
    monkeypatch.setattr(ollama, "chat", chat)
    monkeypatch.setattr(ollama, "AsyncClient", MockAsyncClient)
    return state


@pytest.fixture
def client(isolated_collection, mock_ollama, monkeypatch: pytest.MonkeyPatch):
    from app import main

    from main import app

    monkeypatch.setattr(main, "check_windows_vc_runtime", lambda: None)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "DocMind test PDF with selectable text.")
    content = pdf.tobytes()
    pdf.close()
    return content


@pytest.fixture
def sample_csv_bytes() -> bytes:
    return b"Name,Value\nDocMind,CSV extraction works.\n"


def pytest_unconfigure(config):
    vector_store = sys.modules.get("app.services.vector_store")
    if vector_store is not None:
        vector_store.client._system.stop()
    _TEST_STORAGE.cleanup()
    if _ORIGINAL_CHROMA_PATH is None:
        os.environ.pop("CHROMA_PATH", None)
    else:
        os.environ["CHROMA_PATH"] = _ORIGINAL_CHROMA_PATH
