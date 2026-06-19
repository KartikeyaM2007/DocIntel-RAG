from __future__ import annotations

from collections import Counter
from typing import Any

from .llm import extract_json_object, ollama_generate

SENSITIVE_TERMS = {
    "high": ["aadhaar", "passport", "bank account", "diagnosis", "medical", "salary", "ssn", "credit card", "confidential"],
    "medium": ["invoice", "payment", "customer", "employee", "address", "phone", "email", "contract"],
}

TOPIC_KEYWORDS = {
    "finance": ["invoice", "bank", "payment", "revenue", "tax", "balance", "amount", "credit", "debit"],
    "healthcare": ["patient", "medical", "diagnosis", "prescription", "symptom", "doctor"],
    "legal": ["agreement", "clause", "contract", "liability", "terms", "policy"],
    "operations": ["workflow", "process", "inventory", "shipment", "delivery", "status"],
    "research": ["study", "dataset", "method", "experiment", "results", "analysis"],
}


def classify_document(document_name: str, page_texts: list[str]) -> dict[str, Any]:
    sample = "\n\n".join(page_texts)[:8000]
    llm_result = _classify_with_llm(document_name, sample)
    if llm_result:
        return _normalize_classification(llm_result, document_name, page_texts)
    return _classify_with_rules(document_name, page_texts)


def _classify_with_llm(document_name: str, sample: str) -> dict[str, Any] | None:
    prompt = f"""
Classify this parsed document and return only valid JSON.

Schema:
{{
  "document_type": "invoice | report | memo | form | receipt | contract | policy | plain_text | unknown",
  "topics": ["topic"],
  "content_characteristics": ["table", "scan", "plain text", "image-heavy"],
  "sensitivity_level": "public | internal | confidential | restricted",
  "contains_tables": true,
  "contains_handwriting_or_scan": false,
  "summary": "two sentence summary",
  "security_notes": ["PII", "financial", "medical", "legal", "none"]
}}

Document name: {document_name}
Parsed content sample:
{sample}
""".strip()
    response = ollama_generate(prompt)
    data = extract_json_object(response or "")
    if not isinstance(data, dict):
        return None
    return data


def _normalize_classification(data: dict[str, Any], document_name: str, page_texts: list[str]) -> dict[str, Any]:
    fallback = _classify_with_rules(document_name, page_texts)
    topics = data.get("topics")
    if not isinstance(topics, list):
        topics = [data.get("primary_topic")] + list(data.get("secondary_topics") or [])
    topics = [str(topic).strip() for topic in topics if str(topic).strip()] or fallback["topics"]

    characteristics = data.get("content_characteristics")
    if isinstance(characteristics, dict):
        characteristics = [key for key, value in characteristics.items() if value]
    if not isinstance(characteristics, list):
        characteristics = fallback["content_characteristics"]

    return {
        "document_type": str(data.get("document_type") or fallback["document_type"]),
        "topics": topics[:5],
        "content_characteristics": [str(item) for item in characteristics][:8],
        "sensitivity_level": str(data.get("sensitivity_level") or fallback["sensitivity_level"]),
        "contains_tables": bool(data.get("contains_tables", fallback["contains_tables"])),
        "contains_handwriting_or_scan": bool(data.get("contains_handwriting_or_scan", fallback["contains_handwriting_or_scan"])),
        "summary": str(data.get("summary") or fallback["summary"]),
        "security_notes": data.get("security_notes") if isinstance(data.get("security_notes"), list) else fallback["security_notes"],
        "classifier": "ollama" if data else "rules",
    }


def _classify_with_rules(document_name: str, page_texts: list[str]) -> dict[str, Any]:
    text = "\n".join(page_texts).lower()
    name = document_name.lower()
    terms = Counter()
    for topic, keywords in TOPIC_KEYWORDS.items():
        terms[topic] = sum(text.count(keyword) for keyword in keywords)
    topic = terms.most_common(1)[0][0] if terms else "general"
    if terms and terms[topic] == 0:
        topic = "general"

    if "invoice" in text or "invoice" in name:
        doc_type = "invoice"
    elif "receipt" in text or "receipt" in name:
        doc_type = "receipt"
    elif "policy" in text or "policy" in name:
        doc_type = "policy"
    elif "agreement" in text or "contract" in text:
        doc_type = "contract"
    elif "patient" in text or "medical" in text:
        doc_type = "form"
    elif "report" in text or "report" in name:
        doc_type = "report"
    elif name.endswith((".txt", ".md")):
        doc_type = "plain_text"
    else:
        doc_type = "unknown"

    flags: list[str] = []
    if any(term in text for term in ["email", "phone", "address", "aadhaar", "passport"]):
        flags.append("PII")
    if any(term in text for term in ["invoice", "payment", "bank", "salary", "amount"]):
        flags.append("financial")
    if any(term in text for term in ["patient", "medical", "diagnosis", "prescription"]):
        flags.append("medical")
    if any(term in text for term in ["agreement", "contract", "liability", "clause"]):
        flags.append("legal")
    if not flags:
        flags = ["none"]

    if any(term in text for term in SENSITIVE_TERMS["high"]):
        sensitivity = "restricted"
    elif any(term in text for term in SENSITIVE_TERMS["medium"]):
        sensitivity = "confidential"
    else:
        sensitivity = "internal"

    has_tables = "| ---" in text or "[extracted table" in text
    has_ocr = "[ocr text]" in text
    image_heavy = len(text) < 700 and has_ocr
    handwritten_or_scan = has_ocr or "handwritten" in name or "scanned" in name or "intake" in name
    characteristics = []
    if has_tables:
        characteristics.append("tables")
    if has_ocr:
        characteristics.append("OCR text")
    if image_heavy:
        characteristics.append("image-heavy")
    if handwritten_or_scan:
        characteristics.append("handwriting or scan likely")
    if name.endswith((".txt", ".md")):
        characteristics.append("plain text")
    if not characteristics:
        characteristics.append("machine-readable text")

    topic_list = [topic] + [key for key, score in terms.items() if score > 0 and key != topic][:3]
    summary = f"Rule-based classification identified this as a {doc_type} document about {topic_list[0]}."

    return {
        "document_type": doc_type,
        "topics": topic_list,
        "content_characteristics": characteristics,
        "sensitivity_level": sensitivity,
        "contains_tables": has_tables,
        "contains_handwriting_or_scan": handwritten_or_scan,
        "summary": summary,
        "security_notes": flags,
        "classifier": "rules",
    }
