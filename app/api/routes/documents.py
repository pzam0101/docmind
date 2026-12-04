from __future__ import annotations

from typing import Any

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from app.schemas.documents import (
    DeleteDocumentResponse,
    DocumentListResponse,
    IngestionJob,
)
from app.services.documents import save_pdf_upload
from app.services.ingestion import (
    get_ingestion_job,
    run_ingestion,
)
from app.services.knowledge_base import delete_document, list_documents

router = APIRouter()


@router.post(
    "/api/upload",
    response_model=IngestionJob,
    response_model_exclude_unset=True,
)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> IngestionJob:
    destination, job = await save_pdf_upload(file)
    background_tasks.add_task(
        run_ingestion,
        job["job_id"],
        destination,
        job["filename"],
        job["file_hash"],
    )
    return IngestionJob(**job)


@router.get(
    "/api/jobs/{job_id}",
    response_model=IngestionJob,
    response_model_exclude_unset=True,
)
def get_job(job_id: str) -> IngestionJob:
    job = get_ingestion_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return IngestionJob(**job)


@router.get("/api/documents", response_model=DocumentListResponse)
def documents() -> DocumentListResponse:
    return DocumentListResponse(**list_documents())


@router.delete(
    "/api/documents/{file_hash}",
    response_model=DeleteDocumentResponse,
)
def remove_document(file_hash: str) -> DeleteDocumentResponse:
    return DeleteDocumentResponse(**delete_document(file_hash))
