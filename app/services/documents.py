from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile

from app.core.config import MAX_UPLOAD_MB, UPLOAD_DIR
from app.services.ingestion import (
    clear_upload_cancel,
    create_ingestion_job,
    get_ingestion_job,
    upload_cancel_requested,
)
from app.services.pdf import sha256_file
from app.services.vector_store import collection

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


async def save_pdf_upload(
    file: UploadFile,
    upload_id: str | None = None,
) -> tuple[Path, dict[str, Any]]:
    filename = Path(file.filename or "document.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    job_id = upload_id or str(uuid.uuid4())
    if upload_id and get_ingestion_job(upload_id):
        raise HTTPException(
            status_code=409,
            detail="This upload ID has already been used.",
        )
    destination = UPLOAD_DIR / f"{job_id}_{filename}"
    size = 0
    try:
        with destination.open("wb") as output:
            while True:
                block = await file.read(1024 * 1024)
                if upload_cancel_requested(upload_id):
                    clear_upload_cancel(upload_id)
                    raise HTTPException(
                        status_code=409,
                        detail="Upload was cancelled.",
                    )
                if not block:
                    break
                size += len(block)
                if size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds the {MAX_UPLOAD_MB} MB upload limit.",
                    )
                output.write(block)
    except asyncio.CancelledError:
        destination.unlink(missing_ok=True)
        raise
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        try:
            await file.close()
        except asyncio.CancelledError:
            destination.unlink(missing_ok=True)
            raise
        except Exception:
            destination.unlink(missing_ok=True)
            raise

    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        if upload_cancel_requested(upload_id):
            clear_upload_cancel(upload_id)
            raise HTTPException(
                status_code=409,
                detail="Upload was cancelled.",
            )
        with destination.open("rb") as uploaded_file:
            if uploaded_file.read(5) != b"%PDF-":
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded file is not a valid PDF.",
                )
        file_hash = sha256_file(destination)
        collection.get(where={"file_hash": file_hash}, limit=1)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    job = create_ingestion_job(filename, file_hash, job_id)
    return destination, job
