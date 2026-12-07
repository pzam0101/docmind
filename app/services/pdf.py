from __future__ import annotations

import hashlib
import io
import re
import zipfile
from pathlib import Path
from typing import Any

from markitdown import ArchiveLimits, MarkItDown, PdfLimits, StreamInfo
import pymupdf

from app.core.config import CHUNK_OVERLAP, CHUNK_SIZE, EXIFTOOL_PATH

SUPPORTED_EXTENSIONS = frozenset({
    ".pdf",
    ".docx",
    ".pptx",
    ".xlsx",
    ".csv",
    ".html",
    ".htm",
    ".json",
    ".xml",
    ".zip",
    ".jpg",
    ".jpeg",
    ".png",
})

_SLIDE_MARKER = re.compile(r"<!-- Slide number: (\d+) -->")
_SHEET_HEADING = re.compile(r"(?m)^## (.+?)\s*$")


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


def _chunk_sections(
    sections: list[tuple[str, dict[str, Any]]],
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    global_index = 0
    for section_text, metadata in sections:
        for section_chunk_index, chunk in enumerate(split_text(section_text)):
            items.append({
                "id": str(global_index),
                "text": chunk,
                "page_chunk_index": section_chunk_index,
                "global_chunk_index": global_index,
                **metadata,
            })
            global_index += 1
    return items


def _markdown_sections(markdown: str, extension: str) -> list[tuple[str, dict[str, Any]]]:
    if extension == ".pptx":
        matches = list(_SLIDE_MARKER.finditer(markdown))
        if matches:
            return [
                (
                    markdown[
                        match.end():
                        matches[index + 1].start()
                        if index + 1 < len(matches)
                        else len(markdown)
                    ],
                    {"slide_number": int(match.group(1))},
                )
                for index, match in enumerate(matches)
            ]

    if extension == ".xlsx":
        matches = list(_SHEET_HEADING.finditer(markdown))
        if matches:
            return [
                (
                    markdown[
                        match.end():
                        matches[index + 1].start()
                        if index + 1 < len(matches)
                        else len(markdown)
                    ],
                    {"sheet_name": match.group(1).strip()},
                )
                for index, match in enumerate(matches)
            ]

    return [(markdown, {})]


def _extract_pdf_sections(path: Path) -> list[tuple[str, dict[str, Any]]]:
    converter = MarkItDown(
        enable_plugins=False,
        exiftool_path=EXIFTOOL_PATH,
    )
    sections = []
    with pymupdf.open(path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            page_document = pymupdf.open()
            try:
                page_document.insert_pdf(pdf, from_page=page_number - 1, to_page=page_number - 1)
                page_bytes = page_document.tobytes()
            finally:
                page_document.close()

            result = converter.convert_stream(
                io.BytesIO(page_bytes),
                stream_info=StreamInfo(
                    extension=".pdf",
                    filename=path.name,
                    mimetype="application/pdf",
                ),
                pdf_limits=PdfLimits(max_input_bytes=max(len(page_bytes), 1)),
            )
            sections.append((result.markdown, {"page": page_number}))
    return sections


def extract_document_chunks(path: Path) -> list[dict[str, Any]]:
    extension = path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported document format: {extension or 'unknown'}.")

    if extension == ".pdf":
        sections = _extract_pdf_sections(path)
    else:
        converter = MarkItDown(
            enable_plugins=False,
            exiftool_path=EXIFTOOL_PATH,
        )
        result = converter.convert_local(
            path,
            archive_limits=ArchiveLimits(
                max_member_bytes=32 * 1024 * 1024,
                max_total_bytes=128 * 1024 * 1024,
                max_entries=10000,
                max_depth=16,
                max_compression_ratio=100,
                ratio_grace_bytes=1024 * 1024,
            ),
        )
        sections = _markdown_sections(result.markdown, extension)

    return _chunk_sections(sections)


def extract_pdf_chunks(pdf_path: Path) -> list[dict[str, Any]]:
    return extract_document_chunks(pdf_path)
