from __future__ import annotations

import asyncio
import json
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree
from typing import Any

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring
from fastapi import HTTPException, UploadFile

from app.core.config import EXIFTOOL_PATH, MAX_UPLOAD_MB, UPLOAD_DIR
from app.services.ingestion import (
    clear_upload_cancel,
    create_ingestion_job,
    get_ingestion_job,
    upload_cancel_requested,
)
from app.services.pdf import SUPPORTED_EXTENSIONS, sha256_file
from app.services.vector_store import collection

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

_OOXML_CONTENTS = {
    ".docx": "word/document.xml",
    ".pptx": "ppt/presentation.xml",
    ".xlsx": "xl/workbook.xml",
}


def _validate_document_file(path: Path, extension: str) -> None:
    with path.open("rb") as uploaded_file:
        prefix = uploaded_file.read(8192)

    if extension == ".pdf":
        if not prefix.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")
        return

    if extension in {".jpg", ".jpeg"}:
        if not prefix.startswith(b"\xff\xd8\xff"):
            raise HTTPException(status_code=400, detail="The uploaded file is not a valid JPEG image.")
        if not EXIFTOOL_PATH:
            raise HTTPException(
                status_code=400,
                detail="Local ExifTool is required to extract image metadata; OCR is not enabled.",
            )
        return

    if extension == ".png":
        if not prefix.startswith(b"\x89PNG\r\n\x1a\n"):
            raise HTTPException(status_code=400, detail="The uploaded file is not a valid PNG image.")
        if not EXIFTOOL_PATH:
            raise HTTPException(
                status_code=400,
                detail="Local ExifTool is required to extract image metadata; OCR is not enabled.",
            )
        return

    if extension in {".docx", ".pptx", ".xlsx", ".zip"}:
        try:
            with zipfile.ZipFile(path) as archive:
                entries = archive.infolist()
                if len(entries) > 10_000:
                    raise HTTPException(
                        status_code=400,
                        detail="The uploaded archive exceeds safe processing limits.",
                    )
                total_uncompressed_size = 0
                for info in entries:
                    total_uncompressed_size += info.file_size
                    if (
                        info.file_size > 32 * 1024 * 1024
                        or total_uncompressed_size > 128 * 1024 * 1024
                        or (
                            info.file_size > 1024 * 1024
                            and info.file_size
                            > max(info.compress_size, 1) * 100
                        )
                    ):
                        raise HTTPException(
                            status_code=400,
                            detail="The uploaded archive exceeds safe processing limits.",
                        )
                if extension in _OOXML_CONTENTS:
                    member_name = _OOXML_CONTENTS[extension]
                    info = archive.getinfo(member_name)
                    if info.file_size > 8 * 1024 * 1024:
                        raise HTTPException(
                            status_code=400,
                            detail="The uploaded Office document has an invalid structure.",
                        )
                    with archive.open(info) as member:
                        xml_content = member.read(8 * 1024 * 1024 + 1)
                    if len(xml_content) > 8 * 1024 * 1024:
                        raise HTTPException(
                            status_code=400,
                            detail="The uploaded Office document has an invalid structure.",
                        )
                    fromstring(xml_content)
        except (
            zipfile.BadZipFile,
            KeyError,
            ElementTree.ParseError,
            DefusedXmlException,
            ValueError,
        ) as exc:
            raise HTTPException(
                status_code=400,
                detail="The uploaded archive or Office document is invalid.",
            ) from exc
        return

    if extension == ".json":
        try:
            with path.open("r", encoding="utf-8-sig") as uploaded_file:
                json.load(uploaded_file)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not valid JSON.",
            ) from exc
        return

    if extension == ".xml":
        try:
            with path.open("rb") as uploaded_file:
                fromstring(uploaded_file.read())
        except (ElementTree.ParseError, DefusedXmlException, ValueError) as exc:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not valid XML.",
            ) from exc
        return

    if b"\x00" in prefix:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file content does not match its document extension.",
        )


async def save_document_upload(
    file: UploadFile,
    upload_id: str | None = None,
) -> tuple[Path, dict[str, Any]]:
    original_name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    original_name = "".join(
        character for character in original_name if character.isprintable()
    ).strip()
    extension = Path(original_name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Upload a supported document type.",
        )
    filename = original_name or f"document{extension}"

    job_id = upload_id or str(uuid.uuid4())
    if upload_id and get_ingestion_job(upload_id):
        raise HTTPException(
            status_code=409,
            detail="This upload ID has already been used.",
        )
    destination = UPLOAD_DIR / f"{uuid.uuid4()}{extension}"
    destination_created = False
    size = 0
    try:
        with destination.open("xb") as output:
            destination_created = True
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
        if destination_created:
            destination.unlink(missing_ok=True)
        raise
    except Exception:
        if destination_created:
            destination.unlink(missing_ok=True)
        raise
    finally:
        try:
            await file.close()
        except asyncio.CancelledError:
            if destination_created:
                destination.unlink(missing_ok=True)
            raise
        except Exception:
            if destination_created:
                destination.unlink(missing_ok=True)
            raise

    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded document is empty.")

    try:
        if upload_cancel_requested(upload_id):
            clear_upload_cancel(upload_id)
            raise HTTPException(
                status_code=409,
                detail="Upload was cancelled.",
            )
        _validate_document_file(destination, extension)
        file_hash = sha256_file(destination)
        collection.get(where={"file_hash": file_hash}, limit=1)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    job = create_ingestion_job(
        filename,
        file_hash,
        job_id,
        document_type=extension.removeprefix("."),
    )
    return destination, job
