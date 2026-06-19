import json
from pathlib import Path

from .chunker import chunk_text
from .classifier import classify_document
from .db import connect, now_iso
from .parser import parse_document
from .security import new_id
from .vector_store import delete_document_chunks, upsert_chunks


def process_document(document_id: str, stored_path: Path) -> None:
    with connect() as conn:
        conn.execute("UPDATE documents SET status=?, updated_at=? WHERE id=?", ("parsing", now_iso(), document_id))

    try:
        pages = parse_document(stored_path, document_id)
        with connect() as conn:
            conn.execute("DELETE FROM pages WHERE document_id=?", (document_id,))
            conn.execute("DELETE FROM chunks WHERE document_id=?", (document_id,))
            delete_document_chunks(document_id)
            for page in pages:
                conn.execute(
                    "INSERT INTO pages(id, document_id, page_number, text, tables_json, image_path, created_at) VALUES(?,?,?,?,?,?,?)",
                    (page.id, document_id, page.page_number, page.text, json.dumps(page.tables), page.image_path, now_iso()),
                )
            conn.execute("UPDATE documents SET status=?, updated_at=? WHERE id=?", ("classifying", now_iso(), document_id))

        classification = classify_document(stored_path.name, [page.text for page in pages])
        with connect() as conn:
            conn.execute(
                "UPDATE documents SET classification_json=?, status=?, updated_at=? WHERE id=?",
                (json.dumps(classification), "indexing", now_iso(), document_id),
            )

        chunk_ids: list[str] = []
        chunk_texts: list[str] = []
        metadatas: list[dict] = []
        with connect() as conn:
            doc_row = conn.execute("SELECT original_name FROM documents WHERE id=?", (document_id,)).fetchone()
            original_name = doc_row["original_name"] if doc_row else stored_path.name
            for page in pages:
                for chunk in chunk_text(page.text):
                    chunk_id = new_id("chunk")
                    conn.execute(
                        "INSERT INTO chunks(id, document_id, page_id, page_number, chunk_text, created_at) VALUES(?,?,?,?,?,?)",
                        (chunk_id, document_id, page.id, page.page_number, chunk, now_iso()),
                    )
                    chunk_ids.append(chunk_id)
                    chunk_texts.append(chunk)
                    metadatas.append(
                        {
                            "document_id": document_id,
                            "document_name": original_name,
                            "page_id": page.id,
                            "page_number": page.page_number,
                        }
                    )
        upsert_chunks(chunk_ids, chunk_texts, metadatas)
        with connect() as conn:
            conn.execute("UPDATE documents SET status=?, updated_at=? WHERE id=?", ("indexed", now_iso(), document_id))
    except Exception as exc:
        with connect() as conn:
            conn.execute("UPDATE documents SET status=?, error=?, updated_at=? WHERE id=?", ("failed", str(exc), now_iso(), document_id))
        raise
