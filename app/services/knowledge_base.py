from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.services.vector_store import collection


def list_documents() -> dict[str, Any]:
    result = collection.get(include=["metadatas"])
    grouped: dict[str, dict[str, Any]] = {}
    for metadata in result.get("metadatas") or []:
        if not metadata:
            continue
        file_hash = metadata.get("file_hash", "unknown")
        filename = metadata.get("source", "Unknown")
        item = grouped.setdefault(
            file_hash,
            {
                "file_hash": file_hash,
                "filename": filename,
                "document_type": metadata.get(
                    "document_type",
                    Path(filename).suffix.lower().removeprefix(".") or None,
                ),
                "chunks": 0,
            },
        )
        item["chunks"] += 1
    return {
        "documents": sorted(
            grouped.values(),
            key=lambda item: item["filename"].lower(),
        ),
        "total_chunks": collection.count(),
    }


def delete_document(file_hash: str) -> dict[str, int | bool]:
    result = collection.get(where={"file_hash": file_hash}, include=[])
    ids = result.get("ids") or []
    if not ids:
        raise HTTPException(status_code=404, detail="Document not found.")
    collection.delete(ids=ids)
    return {"deleted": True, "chunks_deleted": len(ids)}
