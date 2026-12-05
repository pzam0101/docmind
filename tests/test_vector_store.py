import subprocess
import sys


def test_chromadb_insert_and_retrieve(isolated_collection):
    isolated_collection.upsert(
        ids=["test:0"],
        documents=["A document chunk for retrieval."],
        embeddings=[[0.1, 0.2]],
        metadatas=[{"source": "test.pdf", "page": 3}],
    )

    result = isolated_collection.query(
        query_embeddings=[[0.1, 0.2]],
        n_results=1,
        include=["documents", "metadatas"],
    )

    assert isolated_collection.count() == 1
    assert result["ids"][0] == ["test:0"]
    assert result["documents"][0] == ["A document chunk for retrieval."]
    assert result["metadatas"][0][0]["page"] == 3


def test_chromadb_persists_records_after_reopening_client(tmp_path):
    database_path = str(tmp_path / "persistent-chroma")
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import chromadb, sys; "
                "client = chromadb.PersistentClient(path=sys.argv[1]); "
                "collection = client.get_or_create_collection('persistent-documents'); "
                "collection.upsert(ids=['persistent:0'], "
                "documents=['A persisted document chunk.'], "
                "embeddings=[[0.1, 0.2]], "
                "metadatas=[{'source': 'persistent.pdf', 'page': 1}])"
            ),
            database_path,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import chromadb, sys; "
                "client = chromadb.PersistentClient(path=sys.argv[1]); "
                "collection = client.get_collection('persistent-documents'); "
                "result = collection.get(ids=['persistent:0'], "
                "include=['documents', 'metadatas']); "
                "assert result['documents'] == ['A persisted document chunk.']; "
                "assert result['metadatas'][0]['source'] == 'persistent.pdf'"
            ),
            database_path,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
