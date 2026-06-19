from __future__ import annotations

import textwrap
from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber
import pytesseract
from PIL import Image, ImageDraw, ImageFont

from .chunker import clean_text
from .config import get_settings
from .security import new_id


@dataclass
class PageExtraction:
    id: str
    page_number: int
    text: str
    tables: list[str]
    image_path: str


def _table_to_markdown(table: list[list[str | None]]) -> str:
    rows = [[(cell or "").replace("\n", " ").strip() for cell in row] for row in table if row]
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    header = rows[0]
    sep = ["---"] * width
    body = rows[1:]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(sep) + " |"]
    lines.extend("| " + " | ".join(row) + " |" for row in body)
    return "\n".join(lines)


def _safe_ocr(image_path: Path) -> str:
    try:
        image = Image.open(image_path)
        return pytesseract.image_to_string(image, timeout=30).strip()
    except Exception as exc:
        return f"[OCR unavailable or failed: {exc}]"


def _relative_to_data(path: Path) -> str:
    settings = get_settings()
    return str(path.resolve().relative_to(settings.data_dir))


def parse_document(file_path: Path, document_id: str) -> list[PageExtraction]:
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return _parse_pdf(file_path, document_id)
    if suffix in {".png", ".jpg", ".jpeg"}:
        return _parse_image(file_path, document_id)
    if suffix in {".txt", ".md"}:
        return _parse_text(file_path, document_id)
    raise ValueError(f"Unsupported parser input: {suffix}")


def _parse_pdf(file_path: Path, document_id: str) -> list[PageExtraction]:
    settings = get_settings()
    page_dir = settings.pages_dir / document_id
    page_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(file_path)
    plumber_pdf = pdfplumber.open(str(file_path))
    pages: list[PageExtraction] = []

    try:
        for index, page in enumerate(doc):
            page_no = index + 1
            image_file = page_dir / f"page_{page_no:03d}.png"
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            pix.save(str(image_file))

            text_parts: list[str] = []
            table_markdown: list[str] = []
            fitz_text = clean_text(page.get_text("text") or "")
            if fitz_text:
                text_parts.append(fitz_text)

            if index < len(plumber_pdf.pages):
                plumber_page = plumber_pdf.pages[index]
                plumber_text = clean_text(plumber_page.extract_text() or "")
                if plumber_text and plumber_text not in text_parts:
                    text_parts.append(plumber_text)
                tables = plumber_page.extract_tables() or []
                for table_index, table in enumerate(tables, start=1):
                    md = _table_to_markdown(table)
                    if md:
                        table_markdown.append(md)
                        text_parts.append(f"\n[Extracted table {table_index} on page {page_no}]\n{md}")

            combined = clean_text("\n\n".join(text_parts))
            if len(combined) < 80:
                ocr_text = _safe_ocr(image_file)
                combined = clean_text(f"{combined}\n\n[OCR text]\n{ocr_text}")

            pages.append(
                PageExtraction(
                    id=new_id("page"),
                    page_number=page_no,
                    text=combined or "[No text extracted]",
                    tables=table_markdown,
                    image_path=_relative_to_data(image_file),
                )
            )
    finally:
        plumber_pdf.close()
        doc.close()
    return pages


def _parse_image(file_path: Path, document_id: str) -> list[PageExtraction]:
    settings = get_settings()
    page_dir = settings.pages_dir / document_id
    page_dir.mkdir(parents=True, exist_ok=True)
    dest = page_dir / "page_001.png"
    image = Image.open(file_path).convert("RGB")
    image.save(dest)
    text = clean_text(_safe_ocr(dest))
    return [PageExtraction(id=new_id("page"), page_number=1, text=text or "[No text extracted]", tables=[], image_path=_relative_to_data(dest))]


def _parse_text(file_path: Path, document_id: str) -> list[PageExtraction]:
    settings = get_settings()
    page_dir = settings.pages_dir / document_id
    page_dir.mkdir(parents=True, exist_ok=True)
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    chunks = [raw[i : i + 3500] for i in range(0, len(raw), 3500)] or [""]
    pages: list[PageExtraction] = []
    font = ImageFont.load_default()
    for index, chunk in enumerate(chunks, start=1):
        image_file = page_dir / f"page_{index:03d}.png"
        image = Image.new("RGB", (1200, 1600), "white")
        draw = ImageDraw.Draw(image)
        y = 40
        draw.text((40, 20), f"Text document page {index}", fill="black", font=font)
        for line in chunk.splitlines():
            for wrapped in textwrap.wrap(line, width=120) or [""]:
                draw.text((40, y), wrapped, fill="black", font=font)
                y += 18
                if y > 1540:
                    break
            if y > 1540:
                break
        image.save(image_file)
        pages.append(PageExtraction(id=new_id("page"), page_number=index, text=clean_text(chunk), tables=[], image_path=_relative_to_data(image_file)))
    return pages
