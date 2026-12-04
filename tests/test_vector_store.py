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
