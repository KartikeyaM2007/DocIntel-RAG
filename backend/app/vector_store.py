from typing import Any

import chromadb

from .config import get_settings
from .embeddings import get_embedder

COLLECTION_NAME = "document_chunks"


def get_collection():
    settings = get_settings()
    client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def upsert_chunks(ids: list[str], texts: list[str], metadatas: list[dict[str, Any]]) -> None:
    if not ids:
        return
    embeddings = get_embedder().encode(texts)
    collection = get_collection()
    collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)


def delete_document_chunks(document_id: str) -> None:
    collection = get_collection()
    try:
        collection.delete(where={"document_id": document_id})
    except Exception:
        # Chroma raises if there are no matching records in some versions.
        pass


def query_chunks(question: str, top_k: int = 8) -> list[dict[str, Any]]:
    collection = get_collection()
    query_embedding = get_embedder().encode([question])[0]
    result = collection.query(query_embeddings=[query_embedding], n_results=top_k, include=["documents", "metadatas", "distances"])
    rows: list[dict[str, Any]] = []
    for idx, chunk_id in enumerate(result.get("ids", [[]])[0]):
        rows.append(
            {
                "id": chunk_id,
                "text": result.get("documents", [[]])[0][idx],
                "metadata": result.get("metadatas", [[]])[0][idx],
                "distance": result.get("distances", [[]])[0][idx],
            }
        )
    return rows
