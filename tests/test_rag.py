from app.schemas.chat import AskRequest, ChatMessage
from app.services.rag import prepare_answer


def test_rag_retrieves_context_and_builds_citations(
    isolated_collection,
    mock_ollama,
):
    isolated_collection.upsert(
        ids=["rag:0"],
        documents=["Prompt injection is a risk described in this source."],
        embeddings=[[0.1, 0.2]],
        metadatas=[{
            "source": "security.pdf",
            "page": 7,
            "file_hash": "rag",
            "global_chunk_index": 0,
        }],
    )
    request = AskRequest(
        question="What is prompt injection?",
        history=[
            ChatMessage(role="user", content="Tell me about this document.")
        ],
    )

    messages, sources = prepare_answer(request)

    assert "Prompt injection is a risk" in messages[0]["content"]
    assert messages[-2]["content"] == "Tell me about this document."
    assert messages[-1]["content"] == "What is prompt injection?"
    assert sources[0]["filename"] == "security.pdf"
    assert sources[0]["page"] == 7


def test_rag_uses_sheet_metadata_without_inventing_a_page(
    isolated_collection,
    mock_ollama,
):
    isolated_collection.upsert(
        ids=["workbook:0"],
        documents=["Quarterly totals are listed in this sheet."],
        embeddings=[[0.1, 0.2]],
        metadatas=[{
            "source": "report.xlsx",
            "document_type": "xlsx",
            "sheet_name": "Summary",
            "file_hash": "workbook",
            "global_chunk_index": 0,
        }],
    )

    messages, sources = prepare_answer(AskRequest(question="What are the totals?"))

    assert "[Source: report.xlsx, sheet Summary]" in messages[0]["content"]
    assert sources[0]["filename"] == "report.xlsx"
    assert sources[0]["sheet_name"] == "Summary"
    assert "page" not in sources[0]
