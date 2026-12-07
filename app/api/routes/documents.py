from __future__ import annotations

import uuid
from typing import Any

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Header,
    HTTPException,
    UploadFile,
)

from app.schemas.documents import (
    CancelIngestionResponse,
    DeleteDocumentResponse,
    DocumentListResponse,
    IngestionJob,
)
from app.services.documents import save_document_upload
from app.services.ingestion import (
    get_ingestion_job,
    request_upload_cancel,
    run_ingestion,
)
from app.services.knowledge_base import delete_document, list_documents

router = APIRouter()


@router.post(
    "/api/upload",
    response_model=IngestionJob,
    response_model_exclude_unset=True,
)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    upload_id: uuid.UUID | None = Header(default=None, alias="X-Upload-ID"),
) -> IngestionJob:
    destination, job = await save_document_upload(
        file,
        str(upload_id) if upload_id else None,
    )
    background_tasks.add_task(
        run_ingestion,
        job["job_id"],
        destination,
        job["filename"],
        job["file_hash"],
        job["document_type"],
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


@router.delete(
    "/api/jobs/{job_id}",
    response_model=CancelIngestionResponse,
    response_model_exclude_unset=True,
)
def cancel_job(job_id: uuid.UUID) -> CancelIngestionResponse:
    cancellation = request_upload_cancel(str(job_id))
    return CancelIngestionResponse(**cancellation)


@router.get("/api/documents", response_model=DocumentListResponse)
def documents() -> DocumentListResponse:
    return DocumentListResponse(**list_documents())


@router.delete(
    "/api/documents/{file_hash}",
    response_model=DeleteDocumentResponse,
)
def remove_document(file_hash: str) -> DeleteDocumentResponse:
    return DeleteDocumentResponse(**delete_document(file_hash))
