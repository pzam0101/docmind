from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from app.core.config import EMBED_BATCH_SIZE
from app.services.embeddings import embed_texts
from app.services.pdf import extract_document_chunks
from app.services.vector_store import collection

logger = logging.getLogger(__name__)
jobs: dict[str, dict[str, Any]] = {}
cancelled_upload_requests: dict[str, float] = {}
UPLOAD_CANCEL_TTL_SECONDS = 300
_file_locks: dict[str, Lock] = {}
_file_locks_guard = Lock()


class IngestionCancelled(Exception):
    pass


def _check_cancel_requested(job: dict[str, Any]) -> None:
    if job.get("cancel_requested"):
        raise IngestionCancelled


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


def create_ingestion_job(
    filename: str,
    file_hash: str,
    job_id: str | None = None,
    document_type: str = "pdf",
) -> dict[str, Any]:
    job_id = job_id or str(uuid.uuid4())
    job = {
        "job_id": job_id,
        "filename": filename,
        "document_type": document_type,
        "file_hash": file_hash,
        "status": "queued",
        "completed": 0,
        "total": 0,
        "message": "Upload received; waiting for indexing.",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    jobs[job_id] = job
    return job


def get_ingestion_job(job_id: str) -> dict[str, Any] | None:
    return jobs.get(job_id)


def request_ingestion_cancel(job_id: str) -> dict[str, Any] | None:
    job = jobs.get(job_id)
    if not job:
        return None
    if job["status"] in {"queued", "extracting", "indexing", "cancelling"}:
        job["cancel_requested"] = True
        job.update(status="cancelling", message="Cancelling document processing…")
    return job


def request_upload_cancel(upload_id: str) -> dict[str, str]:
    _purge_expired_upload_cancellations()
    job = jobs.get(upload_id)
    if job is None:
        cancelled_upload_requests[upload_id] = time.monotonic()
        return {"job_id": upload_id, "status": "cancelling"}
    job = request_ingestion_cancel(upload_id)
    status = job["status"]
    if status in {"queued", "extracting", "indexing", "cancelling"}:
        status = "cancelling"
    return {"job_id": upload_id, "status": status}


def _purge_expired_upload_cancellations() -> None:
    now = time.monotonic()
    expired = [
        key for key, requested_at in cancelled_upload_requests.items()
        if now - requested_at > UPLOAD_CANCEL_TTL_SECONDS
    ]
    for key in expired:
        del cancelled_upload_requests[key]


def upload_cancel_requested(upload_id: str | None) -> bool:
    if upload_id is None:
        return False
    _purge_expired_upload_cancellations()
    return upload_id in cancelled_upload_requests


def clear_upload_cancel(upload_id: str) -> None:
    cancelled_upload_requests.pop(upload_id, None)


def run_ingestion(
    job_id: str,
    document_path: Path,
    original_name: str,
    file_hash: str,
    document_type: str | None = None,
) -> None:
    with _file_locks_guard:
        file_lock = _file_locks.setdefault(file_hash, Lock())
    with file_lock:
        _run_ingestion(
            job_id,
            document_path,
            original_name,
            file_hash,
            document_type or document_path.suffix.lower().removeprefix("."),
        )


def _run_ingestion(
    job_id: str,
    document_path: Path,
    original_name: str,
    file_hash: str,
    document_type: str,
) -> None:
    job = jobs[job_id]
    inserted_ids: set[str] = set()
    try:
        _check_cancel_requested(job)
        job.update(
            status="extracting",
            message="Converting document and extracting text…",
        )
        chunks = extract_document_chunks(document_path)
        _check_cancel_requested(job)
        if not chunks:
            if document_type == "pdf":
                raise RuntimeError(
                    "No text could be extracted. Scanned PDFs are not supported "
                    "because OCR is not enabled."
                )
            raise RuntimeError("No text could be extracted from this document.")

        done = existing_chunk_indexes(file_hash)
        pending = [
            chunk for chunk in chunks
            if chunk["global_chunk_index"] not in done
        ]
        job.update(
            status="indexing",
            total=len(chunks),
            completed=len(done),
            message=(
                f"Resuming: {len(done)} already indexed, "
                f"{len(pending)} remaining."
            ),
        )

        for offset in range(0, len(pending), EMBED_BATCH_SIZE):
            _check_cancel_requested(job)
            batch = pending[offset: offset + EMBED_BATCH_SIZE]
            vectors = embed_texts([item["text"] for item in batch])
            _check_cancel_requested(job)
            ids, documents, metadatas = [], [], []
            for item in batch:
                index = item["global_chunk_index"]
                ids.append(f"{file_hash}:{index}")
                documents.append(item["text"])
                metadata = {
                    "source": original_name,
                    "source_path": str(document_path),
                    "file_hash": file_hash,
                    "global_chunk_index": index,
                    "document_type": document_type,
                    "page_chunk_index": item["page_chunk_index"],
                }
                for key in ("page", "sheet_name", "slide_number"):
                    if key in item:
                        metadata[key] = item[key]
                metadatas.append(metadata)

            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=vectors,
                metadatas=metadatas,
            )
            inserted_ids.update(ids)
            job["completed"] = min(
                len(done) + offset + len(batch),
                len(chunks),
            )
            job["message"] = (
                f"Indexed {job['completed']} / {len(chunks)} chunks"
            )

        _check_cancel_requested(job)
        job.update(
            status="completed",
            completed=len(chunks),
            total=len(chunks),
            message="Document indexed successfully.",
        )
    except IngestionCancelled:
        cleanup_error = None
        try:
            if inserted_ids:
                collection.delete(ids=list(inserted_ids))
        except Exception as exc:
            logger.exception("Could not roll back cancelled document job %s", job_id)
            cleanup_error = exc
        try:
            document_path.unlink(missing_ok=True)
        except OSError as exc:
            logger.exception(
                "Could not remove cancelled document upload for job %s",
                job_id,
            )
            cleanup_error = cleanup_error or exc
        if cleanup_error:
            job.update(
                status="failed",
                message=str(cleanup_error),
                error=str(cleanup_error),
            )
        else:
            job.update(
                status="cancelled",
                message="Document processing was cancelled.",
            )
    except Exception as exc:
        logger.exception("Document ingestion failed for job %s", job_id)
        job.update(status="failed", message=str(exc), error=str(exc))
