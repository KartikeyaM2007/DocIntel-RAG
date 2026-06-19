import re


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, max_chars: int = 1100, overlap: int = 160) -> list[str]:
    text = clean_text(text)
    if not text:
        return []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip()
            continue
        if current:
            chunks.append(current)
        if len(para) <= max_chars:
            current = para
        else:
            start = 0
            while start < len(para):
                end = start + max_chars
                chunks.append(para[start:end].strip())
                start = max(0, end - overlap)
            current = ""
    if current:
        chunks.append(current)

    final: list[str] = []
    for i, chunk in enumerate(chunks):
        if i > 0 and overlap > 0:
            prefix = chunks[i - 1][-overlap:]
            chunk = f"{prefix}\n{chunk}"
        final.append(chunk[: max_chars + overlap].strip())
    return final
