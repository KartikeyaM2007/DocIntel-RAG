import json
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import get_settings
from .db import connect, initialize_database, now_iso, row_to_dict
from .processor import process_document
from .rag import answer_question
from .schemas import ChatRequest, ChatResponse, DocumentSummary
from .security import new_id, sanitize_filename, save_stream_safely, validate_upload

settings = get_settings()
initialize_database()

app = FastAPI(title="Document Intelligence + Agentic RAG", version="1.0.0")

origins = [origin.strip() for origin in settings.frontend_origin.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "env": settings.app_env}


@app.post("/api/upload")
def upload_documents(background_tasks: BackgroundTasks, files: list[UploadFile] = File(...)) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
    created = []
    max_bytes = settings.max_upload_mb * 1024 * 1024
    for file in files:
        validate_upload(file)
        document_id = new_id("doc")
        safe_name = sanitize_filename(file.filename or "upload.bin")
        stored_name = f"{document_id}_{safe_name}"
        document_dir = settings.uploads_dir / document_id
        stored_path = document_dir / stored_name
        size_bytes, content_hash = save_stream_safely(file.file, stored_path, max_bytes=max_bytes)
        created_at = now_iso()
        with connect() as conn:
            conn.execute(
                """
                INSERT INTO documents(id, original_name, stored_name, mime_type, size_bytes, content_hash, status, created_at, updated_at)
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    document_id,
                    safe_name,
                    str(stored_path.relative_to(settings.data_dir)),
                    file.content_type or "application/octet-stream",
                    size_bytes,
                    content_hash,
                    "uploaded",
                    created_at,
                    created_at,
                ),
            )
        background_tasks.add_task(process_document, document_id, stored_path)
        created.append({"id": document_id, "name": safe_name, "status": "uploaded"})
    return {"documents": created}


@app.get("/api/documents", response_model=list[DocumentSummary])
def list_documents() -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
    return [row_to_dict(row) for row in rows]


@app.get("/api/documents/{document_id}")
def get_document(document_id: str) -> dict:
    with connect() as conn:
        doc = row_to_dict(conn.execute("SELECT * FROM documents WHERE id=?", (document_id,)).fetchone())
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        pages = []
        for row in conn.execute("SELECT id, page_number, text, tables_json, image_path FROM pages WHERE document_id=? ORDER BY page_number", (document_id,)).fetchall():
            page = dict(row)
            try:
                page["tables"] = json.loads(page.pop("tables_json") or "[]")
            except json.JSONDecodeError:
                page["tables"] = []
            pages.append(page)
    doc["pages"] = pages
    return doc


@app.get("/api/page-image/{page_id}")
def page_image(page_id: str) -> FileResponse:
    with connect() as conn:
        row = conn.execute("SELECT image_path FROM pages WHERE id=?", (page_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Page image not found")
    path = (settings.data_dir / row["image_path"]).resolve()
    if not path.exists() or settings.pages_dir.resolve() not in path.parents:
        raise HTTPException(status_code=404, detail="Page image not found")
    return FileResponse(path, media_type="image/png")


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> dict:
    answer, citations = answer_question(
        request.question,
        history=[message.model_dump() for message in request.history],
    )
    # Convert relative API routes to absolute backend URLs for the frontend.
    for citation in citations:
        citation["thumbnail_url"] = f"{settings.app_host}{citation['thumbnail_url']}"
    return {"answer": answer, "citations": citations}


@app.post("/api/reprocess/{document_id}")
def reprocess(document_id: str, background_tasks: BackgroundTasks) -> dict:
    with connect() as conn:
        row = conn.execute("SELECT stored_name FROM documents WHERE id=?", (document_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Document not found")
    stored_path = settings.data_dir / row["stored_name"]
    background_tasks.add_task(process_document, document_id, stored_path)
    return {"id": document_id, "status": "queued"}
