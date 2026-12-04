from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import EMBED_BATCH_SIZE
from app.services.embeddings import embed_texts
from app.services.pdf import extract_pdf_chunks
from app.services.vector_store import collection

logger = logging.getLogger(__name__)
jobs: dict[str, dict[str, Any]] = {}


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


def create_ingestion_job(filename: str, file_hash: str) -> dict[str, Any]:
    job_id = str(uuid.uuid4())
    job = {
        "job_id": job_id,
        "filename": filename,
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


def run_ingestion(
    job_id: str,
    pdf_path: Path,
    original_name: str,
    file_hash: str,
) -> None:
    job = jobs[job_id]
    try:
        job.update(status="extracting", message="Extracting text from PDF…")
        chunks = extract_pdf_chunks(pdf_path)
        if not chunks:
            raise RuntimeError(
                "No selectable text was found. This PDF may be scanned; "
                "OCR is not enabled in this version."
            )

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
            job["completed"] = min(
                len(done) + offset + len(batch),
                len(chunks),
            )
            job["message"] = (
                f"Indexed {job['completed']} / {len(chunks)} chunks"
            )

        job.update(
            status="completed",
            completed=len(chunks),
            total=len(chunks),
            message="PDF indexed successfully.",
        )
    except Exception as exc:
        logger.exception("PDF ingestion failed for job %s", job_id)
        job.update(status="failed", message=str(exc), error=str(exc))
