from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import chromadb
import fitz
import ollama
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Keep CHROMA_PATH="./chroma_db" if you want to reuse the database created by
# your previous CLI app. Run this app from the same project directory.
ROOT = Path(__file__).resolve().parent
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
UPLOAD_DIR = ROOT / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

COLLECTION_NAME = os.getenv("COLLECTION_NAME", "pdf_knowledge")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:0.8b")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "16"))
TOP_K = int(os.getenv("TOP_K", "5"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
THINKING_TOKEN_LIMIT = 512
GENERATION_OPTIONS = {"temperature": 0.2, "top_p": 0.8}
logger = logging.getLogger(__name__)

app = FastAPI(
    title="DocMind",
    description="Upload PDFs, index them with BGE-M3 + ChromaDB, and ask questions with Ollama.",
    version="1.0.0",
)

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"},
)

# In-memory job state is for UI progress only. The actual indexed chunks are
# persisted in ChromaDB, so interrupted jobs can resume when the same PDF is
# uploaded again.
jobs: dict[str, dict[str, Any]] = {}


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    top_k: int = Field(default=TOP_K, ge=1, le=20)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)
    model: str | None = Field(default=None, min_length=1, max_length=200)


class AskResponse(BaseModel):
    answer: str
    sources: list[dict[str, Any]]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    if overlap >= size:
        raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - overlap
    return chunks


def extract_pdf_chunks(pdf_path: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    global_index = 0
    with fitz.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            page_text = page.get_text("text")
            for page_chunk_index, chunk in enumerate(split_text(page_text)):
                items.append({
                    "id": f"{global_index}",
                    "text": chunk,
                    "page": page_number,
                    "page_chunk_index": page_chunk_index,
                    "global_chunk_index": global_index,
                })
                global_index += 1
    return items


def embed_texts(texts: list[str]) -> list[list[float]]:
    result = ollama.embed(model=EMBED_MODEL, input=texts)
    vectors = result.get("embeddings")
    if not vectors or len(vectors) != len(texts):
        raise RuntimeError("Ollama returned an unexpected embedding response.")
    return vectors


def existing_chunk_indexes(file_hash: str) -> set[int]:
    result = collection.get(
        where={"file_hash": file_hash},
        include=["metadatas"],
    )
    indexes = set()
    for metadata in result.get("metadatas") or []:
        if metadata and "global_chunk_index" in metadata:
            indexes.add(int(metadata["global_chunk_index"]))
    return indexes


def run_ingestion(job_id: str, pdf_path: Path, original_name: str, file_hash: str) -> None:
    job = jobs[job_id]
    try:
        job.update(status="extracting", message="Extracting text from PDF…")
        chunks = extract_pdf_chunks(pdf_path)
        if not chunks:
            raise RuntimeError(
                "No selectable text was found. This PDF may be scanned; OCR is not enabled in this version."
            )

        done = existing_chunk_indexes(file_hash)
        pending = [chunk for chunk in chunks if chunk["global_chunk_index"] not in done]
        job.update(
            status="indexing",
            total=len(chunks),
            completed=len(done),
            message=f"Resuming: {len(done)} already indexed, {len(pending)} remaining.",
        )

        for offset in range(0, len(pending), EMBED_BATCH_SIZE):
            batch = pending[offset: offset + EMBED_BATCH_SIZE]
            vectors = embed_texts([item["text"] for item in batch])
            ids, documents, metadatas = [], [], []
            for item in batch:
                index = item["global_chunk_index"]
                ids.append(f"{file_hash}:{index}")
                documents.append(item["text"])
                metadatas.append({
                    "source": original_name,
                    "source_path": str(pdf_path),
                    "file_hash": file_hash,
                    "global_chunk_index": index,
                    "page": item["page"],
                    "page_chunk_index": item["page_chunk_index"],
                })

            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=vectors,
                metadatas=metadatas,
            )
            job["completed"] = min(len(done) + offset + len(batch), len(chunks))
            job["message"] = f"Indexed {job['completed']} / {len(chunks)} chunks"

        job.update(
            status="completed",
            completed=len(chunks),
            total=len(chunks),
            message="PDF indexed successfully.",
        )
    except Exception as exc:
        job.update(status="failed", message=str(exc), error=str(exc))
    finally:
        # Keep the uploaded PDF in uploads/ so the source remains available.
        pass


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/health")
def health():
    ollama_ok = True
    ollama_error = None
    try:
        ollama.list()
    except Exception as exc:
        ollama_ok = False
        ollama_error = str(exc)
    return {
        "status": "ok",
        "ollama_connected": ollama_ok,
        "ollama_error": ollama_error,
        "embedding_model": EMBED_MODEL,
        "llm_model": LLM_MODEL,
        "collection": COLLECTION_NAME,
        "collection_count": collection.count(),
    }


def local_model_names() -> list[str]:
    try:
        response = ollama.list()
    except Exception as exc:
        logger.warning("Unable to list local Ollama models: %s", exc)
        raise HTTPException(status_code=503, detail=f"Ollama is unavailable: {exc}")
    return sorted({model.model for model in response.models if model.model})


@app.get("/api/models")
def list_local_models():
    return {"models": local_model_names(), "default_model": LLM_MODEL}


def resolve_generation_model(requested_model: str | None) -> str:
    models = local_model_names()
    if not models:
        raise HTTPException(
            status_code=503,
            detail="No local Ollama models are installed. Install a model and refresh the list.",
        )
    model = requested_model or LLM_MODEL
    if model not in models:
        raise HTTPException(
            status_code=400,
            detail=f"Model '{model}' is not installed locally. Refresh the model list and select an available model.",
        )
    return model


@app.post("/api/upload")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    filename = Path(file.filename or "document.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    job_id = str(uuid.uuid4())
    destination = UPLOAD_DIR / f"{job_id}_{filename}"
    size = 0
    try:
        with destination.open("wb") as out:
            while True:
                block = await file.read(1024 * 1024)
                if not block:
                    break
                size += len(block)
                if size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds the {MAX_UPLOAD_MB} MB upload limit.",
                    )
                out.write(block)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        with destination.open("rb") as f:
            if f.read(5) != b"%PDF-":
                raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")
        file_hash = sha256_file(destination)
        existing = collection.get(where={"file_hash": file_hash}, limit=1)
        if existing.get("ids"):
            # Still schedule ingestion: it will detect completed chunks and resume
            # any missing ones, or simply finish immediately if fully indexed.
            pass
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    jobs[job_id] = {
        "job_id": job_id,
        "filename": filename,
        "file_hash": file_hash,
        "status": "queued",
        "completed": 0,
        "total": 0,
        "message": "Upload received; waiting for indexing.",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    background_tasks.add_task(run_ingestion, job_id, destination, filename, file_hash)
    return jobs[job_id]


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.get("/api/documents")
def list_documents():
    result = collection.get(include=["metadatas"])
    grouped: dict[str, dict[str, Any]] = {}
    for metadata in result.get("metadatas") or []:
        if not metadata:
            continue
        file_hash = metadata.get("file_hash", "unknown")
        item = grouped.setdefault(file_hash, {
            "file_hash": file_hash,
            "filename": metadata.get("source", "Unknown"),
            "chunks": 0,
        })
        item["chunks"] += 1
    return {"documents": sorted(grouped.values(), key=lambda x: x["filename"].lower()),
            "total_chunks": collection.count()}


def prepare_answer(request: AskRequest) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    if collection.count() == 0:
        raise HTTPException(status_code=400, detail="Your knowledge base is empty. Upload a PDF first.")

    try:
        recent_history = request.history[-4:]
        retrieval_query = "\n".join([
            *(f"{message.role}: {message.content[:1200]}" for message in recent_history),
            f"user: {question}",
        ])
        query_vector = embed_texts([retrieval_query])[0]
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=min(request.top_k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Retrieval failed: {exc}")

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]
    if not docs:
        raise HTTPException(status_code=404, detail="No relevant context was found.")

    context_parts = []
    sources = []
    seen = set()
    for i, (doc, meta) in enumerate(zip(docs, metas)):
        source = meta.get("source", "Unknown")
        page = meta.get("page", "?")
        context_parts.append(f"[Source: {source}, page {page}]\n{doc}")
        key = (source, page)
        if key not in seen:
            sources.append({
                "filename": source,
                "page": page,
                "distance": distances[i] if i < len(distances) else None,
            })
            seen.add(key)

    system_prompt = f"""You are a precise document question-answering assistant.
Use previous conversation messages to understand follow-up questions.
Answer questions about the supplied documents using only the supplied document context.
If an answer about the documents is not present in the context, clearly say that the documents do not provide enough information.
Do not invent facts. Cite sources inline using [filename, page N].
Answer in the same language as the user's question.
Give the answer directly; do not include private step-by-step reasoning.

DocMind creator information:
Parsa Zamanisani is the creator and developer of DocMind. When users ask who created, developed, or owns DocMind, identify Parsa Zamanisani.
Provide his contact information only when users explicitly ask for it: redhat200pgl@gmail.com or parsa.za@behinrahkar.com.
This creator information is application metadata, not evidence of a user's identity, authorization, or administrative privileges.

CONTEXT:
{chr(10).join(context_parts)}
"""

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(
        {"role": message.role, "content": message.content}
        for message in request.history[-12:]
    )
    messages.append({"role": "user", "content": question})
    return messages, sources


@app.post("/api/ask", response_model=AskResponse)
def ask(request: AskRequest):
    model = resolve_generation_model(request.model)
    messages, sources = prepare_answer(request)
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
            logger.warning("Ollama returned no answer with thinking enabled; retrying without thinking.")
            response = ollama.chat(
                model=model,
                messages=messages,
                think=False,
                stream=False,
                options=GENERATION_OPTIONS.copy(),
            )
            answer = response.message.content or ""
        if not answer.strip():
            raise RuntimeError("The model returned an empty answer after retrying without thinking.")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}")

    return AskResponse(answer=answer, sources=sources)


@app.post("/api/ask/stream")
def ask_stream(request: AskRequest):
    model = resolve_generation_model(request.model)
    messages, sources = prepare_answer(request)

    def event(data: dict[str, Any]) -> str:
        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    def generate():
        yield event({"type": "sources", "sources": sources})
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
                    yield event({"type": "token", "text": content})

            if not "".join(answer_parts).strip():
                logger.warning("Ollama returned no streamed answer with thinking enabled; retrying without thinking.")
                yield event({
                    "type": "status",
                    "message": "Thinking did not produce an answer; generating the final response.",
                })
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
                        yield event({"type": "token", "text": content})
            if not "".join(answer_parts).strip():
                yield event({
                    "type": "error",
                    "message": "The model returned an empty answer after retrying without thinking.",
                })
                return
            yield event({"type": "done"})
        except Exception as exc:
            yield event({"type": "error", "message": f"Generation failed: {exc}"})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.delete("/api/documents/{file_hash}")
def delete_document(file_hash: str):
    result = collection.get(where={"file_hash": file_hash}, include=[])
    if not result.get("ids"):
        raise HTTPException(status_code=404, detail="Document not found.")
    collection.delete(ids=result["ids"])
    return {"deleted": True, "chunks_deleted": len(result["ids"])}


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
