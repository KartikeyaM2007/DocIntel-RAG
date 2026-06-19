"""Seed the knowledge base with the six sample documents in ../samples.

Run from backend/ after installing requirements:
    python seed_samples.py
"""
from __future__ import annotations

import shutil
import hashlib
from pathlib import Path

from app.config import get_settings
from app.db import connect, initialize_database, now_iso
from app.processor import process_document
from app.security import new_id, sanitize_filename

SAMPLES_DIR = Path(__file__).resolve().parents[1] / "samples"


def seed() -> None:
    settings = get_settings()
    initialize_database()
    files = sorted([p for p in SAMPLES_DIR.iterdir() if p.is_file()])
    if not files:
        raise SystemExit(f"No samples found in {SAMPLES_DIR}")
    for sample in files:
        document_id = new_id("doc")
        safe_name = sanitize_filename(sample.name)
        stored_name = f"{document_id}_{safe_name}"
        dest_dir = settings.uploads_dir / document_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / stored_name
        shutil.copy2(sample, dest)
        content = dest.read_bytes()
        content_hash = hashlib.sha256(content).hexdigest()
        created_at = now_iso()
        with connect() as conn:
            existing = conn.execute(
                "SELECT id, status FROM documents WHERE content_hash=? AND original_name=? ORDER BY created_at DESC LIMIT 1",
                (content_hash, safe_name),
            ).fetchone()
            if existing:
                print(f"Skipping {sample.name}; already present as {existing['id']} ({existing['status']}).")
                shutil.rmtree(dest_dir, ignore_errors=True)
                continue
            conn.execute(
                """
                INSERT INTO documents(id, original_name, stored_name, mime_type, size_bytes, content_hash, status, created_at, updated_at)
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    document_id,
                    safe_name,
                    str(dest.relative_to(settings.data_dir)),
                    "application/pdf" if sample.suffix.lower() == ".pdf" else "text/plain",
                    len(content),
                    content_hash,
                    "uploaded",
                    created_at,
                    created_at,
                ),
            )
        print(f"Processing {sample.name}...")
        process_document(document_id, dest)
    print("Done. Open /chat and ask questions against the seeded sample documents.")


if __name__ == "__main__":
    seed()
