import hashlib
import re
import uuid
from pathlib import Path
from typing import BinaryIO

from fastapi import HTTPException, UploadFile

from .config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md"}
ALLOWED_MIME_TYPES = {"application/pdf", "image/png", "image/jpeg", "text/plain", "text/markdown", "application/octet-stream"}
FILENAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def sanitize_filename(filename: str) -> str:
    raw = Path(filename or "upload.bin").name
    cleaned = FILENAME_SAFE.sub("_", raw).strip("._")
    return cleaned[:120] or "upload.bin"


def validate_upload(file: UploadFile) -> None:
    settings = get_settings()
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")
    content_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        # Some browsers send octet-stream for PDFs; the extension check above still gates the accepted set.
        raise HTTPException(status_code=400, detail=f"Unsupported MIME type: {file.content_type}")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    size = getattr(file, "size", None)
    if size and size > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit")


def save_stream_safely(src: BinaryIO, dest: Path, max_bytes: int) -> tuple[int, str]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256()
    total = 0
    with dest.open("wb") as out:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                try:
                    dest.unlink(missing_ok=True)
                finally:
                    raise HTTPException(status_code=413, detail="File too large")
            sha.update(chunk)
            out.write(chunk)
    return total, sha.hexdigest()
