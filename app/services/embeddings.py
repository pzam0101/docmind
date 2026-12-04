from __future__ import annotations

import ollama

from app.core.config import EMBED_MODEL


def embed_texts(texts: list[str]) -> list[list[float]]:
    result = ollama.embed(model=EMBED_MODEL, input=texts)
    vectors = result.get("embeddings")
    if not vectors or len(vectors) != len(texts):
        raise RuntimeError("Ollama returned an unexpected embedding response.")
    return vectors
