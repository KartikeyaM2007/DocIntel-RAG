from __future__ import annotations

import re
from collections import OrderedDict

from .db import connect
from .llm import ollama_generate
from .vector_store import query_chunks

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "what", "when", "where", "which", "there", "their",
    "about", "into", "does", "have", "has", "are", "was", "were", "how", "why", "can", "you", "tell", "show",
    "contain", "contains", "contained",
}
WEAK_MATCH_TOKENS = {"name", "document", "file", "page", "data", "information"}
DOCUMENT_TYPE_TOKENS = {"invoice", "receipt", "contract", "agreement", "policy", "memo", "report", "form"}


def _tokens(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-zA-Z0-9]{3,}", text.lower()) if tok not in STOPWORDS}


def _quote(text: str, max_len: int = 260) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text[: max_len - 3] + "..." if len(text) > max_len else text


def retrieve_relevant(question: str, top_k: int = 15) -> list[dict]:
    question_tokens = _tokens(question)
    strong_question_tokens = question_tokens - WEAK_MATCH_TOKENS
    rows_by_id = {row["id"]: row for row in query_chunks(question, top_k=top_k)}
    for row in _query_sqlite_lexical(question_tokens, top_k=top_k):
        existing = rows_by_id.get(row["id"])
        if existing:
            existing["search_text"] = row["search_text"]
            existing["lexical_overlap"] = row["lexical_overlap"]
        else:
            rows_by_id[row["id"]] = row

    rows = list(rows_by_id.values())
    filtered = []
    for row in rows:
        text_tokens = _tokens(row.get("search_text") or row["text"])
        overlap_tokens = question_tokens & text_tokens
        strong_overlap = strong_question_tokens & text_tokens
        overlap = len(overlap_tokens)
        # Keep semantically close rows or direct lexical matches. Hash embeddings are lexical, so this avoids hallucinations.
        if strong_question_tokens and not strong_overlap:
            continue
        requested_types = question_tokens & DOCUMENT_TYPE_TOKENS
        if requested_types and not (requested_types & text_tokens):
            continue
        if overlap > 0 or row.get("distance", 1.0) < 0.78:
            row["overlap"] = overlap + _intent_boost(question_tokens, row)
            filtered.append(row)
    filtered.sort(key=lambda r: (-(r.get("overlap") or 0), r.get("distance") or 1.0))
    return filtered[:5]


def _query_sqlite_lexical(question_tokens: set[str], top_k: int) -> list[dict]:
    if not question_tokens:
        return []
    rows: list[dict] = []
    with connect() as conn:
        db_rows = conn.execute(
            """
            SELECT chunks.id, chunks.chunk_text, documents.id AS document_id, documents.original_name,
                   documents.classification_json, pages.id AS page_id, pages.page_number
            FROM chunks
            JOIN documents ON documents.id = chunks.document_id
            JOIN pages ON pages.id = chunks.page_id
            """
        ).fetchall()
    for row in db_rows:
        search_text = f"{row['chunk_text']}\n{row['original_name']}\n{row['classification_json'] or ''}"
        overlap = len(question_tokens & _tokens(search_text))
        if overlap == 0:
            continue
        rows.append(
            {
                "id": row["id"],
                "text": row["chunk_text"],
                "search_text": search_text,
                "metadata": {
                    "document_id": row["document_id"],
                    "document_name": row["original_name"],
                    "page_id": row["page_id"],
                    "page_number": row["page_number"],
                },
                "distance": max(0.0, 0.85 - min(overlap * 0.08, 0.4)),
                "lexical_overlap": overlap,
            }
        )
    rows.sort(key=lambda item: (-item["lexical_overlap"], item["distance"]))
    return rows[:top_k]


def _intent_boost(question_tokens: set[str], row: dict) -> int:
    metadata = row["metadata"]
    haystack = _tokens(f"{metadata.get('document_name', '')}\n{row.get('search_text', '')}")
    boost = len(question_tokens & haystack)
    text = row["text"].lower()
    if "medical" in question_tokens and ("patient" in text or "diagnosis" in text or "prescription" in text):
        boost += 3
    if "invoice" in question_tokens and "invoice" in metadata.get("document_name", "").lower():
        boost += 3
    if "receipt" in question_tokens and "receipt" in metadata.get("document_name", "").lower():
        boost += 3
    return boost


def answer_question(question: str, history: list[dict] | None = None) -> tuple[str, list[dict]]:
    hits = retrieve_relevant(question)
    if not hits:
        return "I could not find relevant information in the uploaded documents.", []

    citations_by_key: OrderedDict[tuple[str, int], dict] = OrderedDict()
    context_lines = []
    for idx, hit in enumerate(hits, start=1):
        md = hit["metadata"]
        citation_key = (md["document_name"], int(md["page_number"]))
        citations_by_key.setdefault(
            citation_key,
            {
                "document_id": md["document_id"],
                "document_name": md["document_name"],
                "page_id": md["page_id"],
                "page_number": int(md["page_number"]),
                "quote": _quote(hit["text"]),
                "thumbnail_url": f"/api/page-image/{md['page_id']}",
            },
        )
        context_lines.append(f"Source {idx}: {md['document_name']} page {md['page_number']}\n{hit['text']}")

    context = "\n\n---\n\n".join(context_lines)
    prompt = f"""
Answer the user's question using only the source text below.
Rules:
- Every factual sentence must end with an inline citation in this exact format: [document name, p. page].
- If the sources do not contain the answer, say you could not find it.
- Do not cite sources that do not support the sentence.
- Be concise and direct.

Question: {question}

Sources:
{context}
""".strip()
    llm_answer = ollama_generate(prompt, timeout=120)
    if llm_answer:
        return llm_answer, list(citations_by_key.values())

    # Offline fallback: extractive answer. This is intentionally conservative.
    bullets = []
    for citation in citations_by_key.values():
        bullets.append(f"- {citation['quote']} [{citation['document_name']}, p. {citation['page_number']}]")
    answer = "I found the following relevant source excerpts:\n" + "\n".join(bullets)
    return answer, list(citations_by_key.values())
