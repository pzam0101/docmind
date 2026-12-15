import shutil
import zipfile
from pathlib import Path

from openpyxl import Workbook
from pptx import Presentation
import pytest
import requests

from app.services.pdf import (
    extract_document_chunks,
    extract_pdf_chunks,
    split_text,
)


def _write_minimal_docx(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            (
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
                'content-types"><Default Extension="rels" '
                'ContentType="application/vnd.openxmlformats-package.'
                'relationships+xml"/><Default Extension="xml" '
                'ContentType="application/xml"/><Override '
                'PartName="/word/document.xml" ContentType="application/'
                'vnd.openxmlformats-officedocument.wordprocessingml.document.'
                'main+xml"/></Types>'
            ),
        )
        archive.writestr(
            "_rels/.rels",
            (
                '<Relationships xmlns="http://schemas.openxmlformats.org/'
                'package/2006/relationships"><Relationship Id="rId1" '
                'Type="http://schemas.openxmlformats.org/officeDocument/'
                '2006/relationships/officeDocument" '
                'Target="word/document.xml"/></Relationships>'
            ),
        )
        archive.writestr(
            "word/document.xml",
            (
                '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
                "DocMind DOCX extraction works."
                "</w:t></w:r></w:p></w:body></w:document>"
            ),
        )


def test_split_text_uses_configured_overlap():
    assert split_text("abcdefghij", size=6, overlap=2) == [
        "abcdef",
        "efghij",
    ]


def test_split_text_preserves_markdown_structure():
    text = (
        "| Item | Qty |\n"
        "| --- | --- |\n"
        "| Apple | 2 |\n\n"
        "- Fruit\n"
        "  - Apple\n\n"
        "    example()"
    )
    assert split_text(text, size=len(text), overlap=0) == [text]


def test_split_text_preserves_indentation_across_overlap():
    assert split_text("List\n  - item", size=7, overlap=2) == [
        "List\n  ",
        "  - ite",
        "tem",
    ]


def test_split_text_skips_whitespace_only_chunks():
    assert split_text("abc   def", size=3, overlap=0) == ["abc", "def"]
    assert split_text(" \n\t") == []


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


def test_pdf_page_conversion_preserves_distinct_page_numbers(tmp_path: Path):
    import pymupdf

    pdf = pymupdf.open()
    for text in ("First page text.", "Second page text."):
        page = pdf.new_page()
        page.insert_text((72, 72), text)
    pdf_path = tmp_path / "two-pages.pdf"
    pdf.save(pdf_path)
    pdf.close()

    chunks = extract_pdf_chunks(pdf_path)

    assert [chunk["page"] for chunk in chunks] == [1, 2]
    assert "First page text" in chunks[0]["text"]
    assert "Second page text" in chunks[1]["text"]


def test_docx_text_extraction(tmp_path: Path):
    docx_path = tmp_path / "sample.docx"
    _write_minimal_docx(docx_path)

    chunks = extract_document_chunks(docx_path)

    assert len(chunks) == 1
    assert "DOCX extraction works" in chunks[0]["text"]
    assert "page" not in chunks[0]


def test_pptx_extraction_preserves_slide_number(tmp_path: Path):
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Presentation title"
    slide.placeholders[1].text = "PPTX extraction works."
    pptx_path = tmp_path / "sample.pptx"
    presentation.save(pptx_path)

    chunks = extract_document_chunks(pptx_path)

    assert len(chunks) == 1
    assert "PPTX extraction works" in chunks[0]["text"]
    assert chunks[0]["slide_number"] == 1


def test_xlsx_extraction_preserves_sheet_name(tmp_path: Path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Summary"
    sheet.append(["Name", "Value"])
    sheet.append(["DocMind", "XLSX extraction works."])
    xlsx_path = tmp_path / "sample.xlsx"
    workbook.save(xlsx_path)

    chunks = extract_document_chunks(xlsx_path)

    assert len(chunks) == 1
    assert "XLSX extraction works" in chunks[0]["text"]
    assert chunks[0]["sheet_name"] == "Summary"


def test_csv_extraction_does_not_invent_page_metadata(tmp_path: Path):
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text(
        "Name,Value\nDocMind,CSV extraction works.\n",
        encoding="utf-8",
    )

    chunks = extract_document_chunks(csv_path)

    assert len(chunks) == 1
    assert "CSV extraction works" in chunks[0]["text"]
    assert "page" not in chunks[0]


def test_text_format_extraction_for_html_json_and_xml(tmp_path: Path):
    inputs = {
        "sample.html": "<html><body>HTML extraction works.</body></html>",
        "sample.json": '{"message": "JSON extraction works."}',
        "sample.xml": "<root>XML extraction works.</root>",
    }

    for filename, content in inputs.items():
        path = tmp_path / filename
        path.write_text(content, encoding="utf-8")
        chunks = extract_document_chunks(path)
        assert chunks
        assert "extraction works" in chunks[0]["text"]
        assert "page" not in chunks[0]


def test_zip_extraction_converts_local_archive_contents(tmp_path: Path):
    zip_path = tmp_path / "archive.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr(
            "notes.csv",
            "Name,Value\nDocMind,ZIP extraction works.\n",
        )

    chunks = extract_document_chunks(zip_path)

    assert chunks
    assert "ZIP extraction works" in chunks[0]["text"]
    assert "page" not in chunks[0]


def test_markitdown_local_conversion_does_not_fetch_remote_content(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    csv_path = tmp_path / "local.csv"
    csv_path.write_text("Name,Value\nDocMind,Local only.\n", encoding="utf-8")

    def reject_http(*args, **kwargs):
        raise AssertionError("Local document conversion must not make HTTP requests.")

    monkeypatch.setattr(requests.Session, "get", reject_http)

    chunks = extract_document_chunks(csv_path)

    assert chunks
    assert "Local only" in chunks[0]["text"]


@pytest.mark.skipif(
    shutil.which("exiftool") is None,
    reason="Image metadata extraction requires local ExifTool.",
)
def test_jpeg_image_extraction_uses_local_metadata_only(tmp_path: Path):
    from PIL import Image

    image_path = tmp_path / "photo.jpg"
    Image.new("RGB", (16, 16), "white").save(image_path)

    chunks = extract_document_chunks(image_path)

    assert chunks
    assert any("ImageSize" in chunk["text"] for chunk in chunks)
    assert "page" not in chunks[0]


def test_unsupported_document_extension_is_rejected(tmp_path: Path):
    unsupported_path = tmp_path / "notes.txt"

    with pytest.raises(ValueError, match="Unsupported document format"):
        extract_document_chunks(unsupported_path)
