from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class IngestionJob(BaseModel):
    job_id: str
    filename: str
    file_hash: str
    status: Literal[
        "queued",
        "extracting",
        "indexing",
        "completed",
        "failed",
        "cancelling",
        "cancelled",
    ]
    completed: int
    total: int
    message: str
    created_at: str
    error: str | None = None


class CancelIngestionResponse(BaseModel):
    job_id: str
    status: Literal["cancelling", "cancelled", "completed", "failed"]


class DocumentSummary(BaseModel):
    file_hash: str
    filename: str
    chunks: int
    document_type: str | None = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentSummary]
    total_chunks: int


class DeleteDocumentResponse(BaseModel):
    deleted: bool
    chunks_deleted: int
