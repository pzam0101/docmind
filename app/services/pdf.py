from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import pymupdf

from app.core.config import CHUNK_OVERLAP, CHUNK_SIZE


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def split_text(
    text: str,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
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
    with pymupdf.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            page_text = page.get_text("text")
            for page_chunk_index, chunk in enumerate(split_text(page_text)):
                items.append({
                    "id": str(global_index),
                    "text": chunk,
                    "page": page_number,
                    "page_chunk_index": page_chunk_index,
                    "global_chunk_index": global_index,
                })
                global_index += 1
    return items
