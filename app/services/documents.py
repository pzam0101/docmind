from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile

from app.core.config import MAX_UPLOAD_MB, UPLOAD_DIR
from app.services.ingestion import create_ingestion_job
from app.services.pdf import sha256_file
from app.services.vector_store import collection

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


async def save_pdf_upload(file: UploadFile) -> tuple[Path, dict[str, Any]]:
    filename = Path(file.filename or "document.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    job_id = str(uuid.uuid4())
    destination = UPLOAD_DIR / f"{job_id}_{filename}"
    size = 0
    try:
        with destination.open("wb") as output:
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
                output.write(block)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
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

    job = create_ingestion_job(filename, file_hash)
    return destination, job
