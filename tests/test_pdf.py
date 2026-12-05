from pathlib import Path

from app.services.pdf import extract_pdf_chunks, split_text


def test_split_text_uses_configured_overlap():
    assert split_text("abcdefghij", size=6, overlap=2) == [
        "abcdef",
        "efghij",
    ]


def test_split_text_preserves_persian_unicode():
    text = "DocMind از متن فارسی پشتیبانی می‌کند."

    assert split_text(text, size=len(text), overlap=0) == [text]


def test_pdf_text_extraction_preserves_page_metadata(
    tmp_path: Path,
    sample_pdf_bytes: bytes,
):
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(sample_pdf_bytes)

    chunks = extract_pdf_chunks(pdf_path)

    assert len(chunks) == 1
    assert chunks[0]["page"] == 1
    assert chunks[0]["global_chunk_index"] == 0
    assert "selectable text" in chunks[0]["text"]
