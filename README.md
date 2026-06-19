# BFAI Document Intelligence + Agentic RAG

A full-stack AI Engineer assessment submission for messy document ingestion, OCR, page rendering, structured classification, local indexing, and grounded chat with page-level citations.

The app runs without paid APIs. It uses FastAPI, SQLite, PyMuPDF, pdfplumber, pytesseract, Chroma, and a Next.js TypeScript frontend. Ollama is optional for stronger local LLM classification and answer synthesis; deterministic fallbacks keep the project usable without it.

## Evaluator Quick Start

Backend, Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python seed_samples.py
uvicorn app.main:app --reload --port 8000
```

Frontend, in a second terminal:

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open:

- Frontend: `http://localhost:3000`
- Bulk Upload: `http://localhost:3000/upload`
- Chatbot: `http://localhost:3000/chat`
- Backend health check: `http://localhost:8000/health`

macOS/Linux uses the same commands except:

```bash
source .venv/bin/activate
cp .env.example .env
cp .env.example .env.local
```

## Assessment Requirement Mapping

| Requirement | Implementation |
| --- | --- |
| Python backend | FastAPI app in `backend/app/main.py` |
| Next.js TypeScript frontend | App Router frontend in `frontend/app` |
| Bulk document upload | `/api/upload` accepts multiple files; `/upload` page submits `FormData` |
| Parse scanned PDFs, handwriting, image-heavy PDFs, tables, plain text | PyMuPDF rendering, pdfplumber text/table extraction, pytesseract OCR fallback, direct text parsing |
| Store extracted text and page images | SQLite `pages` table stores text/table metadata; rendered PNGs are stored under `backend/data/pages` |
| LLM classification to JSON | Optional Ollama classifier with rule-based strict JSON fallback |
| Agentic RAG with grounded answers | Chroma vector search plus SQLite lexical fallback and conservative refusal behavior |
| Inline citations | Answers use `[document_name, p. X]` citations |
| Chatbot with history | `/chat` page sends recent message history to `/api/chat` |
| Citation thumbnails and full page view | Citation cards show thumbnails; clicking opens a full-page modal |
| Bulk upload processing status | `/upload` polls `/api/documents` and shows parsing/classifying/indexing/indexed/failed states |
| 5+ sample documents | Six files are included in `samples/` |
| Document security | File allowlist, upload size limit, MIME validation, safe filenames, generated IDs, private storage, safe page serving, CORS, env samples |
| Setup and architecture docs | This README plus `PROJECT_PLAN.md` and `AGENT_RULES.md` |

## Features

- Upload multiple PDFs, images, text files, and Markdown files.
- Render every PDF/image/text page into a PNG page image.
- Extract machine text with PyMuPDF/pdfplumber.
- Extract PDF tables as Markdown-like text and store them per page.
- Use pytesseract OCR fallback for scanned or low-text pages.
- Classify each document into structured JSON:
  - `document_type`
  - `topics`
  - `content_characteristics`
  - `sensitivity_level`
  - `contains_tables`
  - `contains_handwriting_or_scan`
  - `summary`
  - `security_notes`
- Chunk by page so each answer maps back to exact source pages.
- Index chunks locally in Chroma using deterministic hashing embeddings.
- Answer from retrieved source text only, with inline citations and structured citation JSON.
- Show cited page thumbnails and open full page previews.
- Include browser voice input when Web Speech API is available.
- Refuse when relevant document content is not found.

## Architecture Overview

```txt
Next.js frontend
  /              landing page with links
  /upload        bulk upload and processing status
  /chat          multi-turn chat, citations, thumbnails, voice input

FastAPI backend
  /health
  /api/upload
  /api/documents
  /api/documents/{document_id}
  /api/page-image/{page_id}
  /api/chat

Processing pipeline
  validate upload
    -> store privately under backend/data/uploads/{document_id}
    -> render each page to backend/data/pages/{document_id}
    -> extract text and tables
    -> OCR fallback when text is sparse
    -> classify to strict JSON
    -> chunk page text
    -> embed locally
    -> upsert into Chroma
    -> retrieve and answer with page citations
```

Runtime storage is intentionally outside the frontend public directory:

```txt
backend/data/app.db           SQLite metadata
backend/data/uploads/         private uploaded source files
backend/data/pages/           rendered page PNGs
backend/data/chroma/          local vector index
```

These runtime artifacts are ignored by git.

## Repository Structure

```txt
bfai_docintel_rag/
  backend/
    app/
      main.py          FastAPI routes
      parser.py        PDF/image/text parsing, page rendering, OCR
      classifier.py    Ollama JSON classifier plus deterministic fallback
      rag.py           retrieval, refusal logic, answer synthesis
      vector_store.py  Chroma persistence
      db.py            SQLite schema and migration
      security.py      upload validation and safe storage helpers
    seed_samples.py
    requirements.txt
    .env.example
  frontend/
    app/
      page.tsx
      upload/page.tsx
      chat/page.tsx
      globals.css
    package.json
    package-lock.json
    .env.example
  samples/
    sample_handwritten_medical_intake.pdf
    sample_image_heavy_report.pdf
    sample_invoice_with_table.pdf
    sample_scanned_receipt.pdf
    sample_security_policy_memo.txt
    sample_vendor_agreement.pdf
  README.md
  PROJECT_PLAN.md
  AGENT_RULES.md
  .gitignore
```

## Prerequisites

- Python 3.11+
- Node.js 20+
- Tesseract OCR installed locally
- Optional: Ollama for local LLM classification and answer synthesis

Install Tesseract:

```powershell
winget install UB-Mannheim.TesseractOCR
```

```bash
brew install tesseract
```

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr
```

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Health check:

```powershell
curl http://localhost:8000/health
```

Expected response:

```json
{"ok": true, "env": "development"}
```

## Frontend Setup

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

The frontend expects the backend at `NEXT_PUBLIC_API_BASE`, defaulting to `http://localhost:8000`.

## Sample Document Seeding

From `backend/` with the Python environment active:

```powershell
python seed_samples.py
```

The script ingests all six files from `samples/`, stores them under generated document IDs, parses pages, classifies documents, indexes chunks, and renders page images. After it finishes, `/api/documents` should show each sample as `indexed`.

## Demo Questions

After running `python seed_samples.py`, ask:

- What is the total amount in the invoice?
- What is the receipt total?
- Which document contains medical data?
- What does the vendor agreement say about confidentiality?
- What are the security rules for uploaded documents?
- What improved in the quarterly operations report?
- What medication is listed in the patient intake form?

Negative test:

- What is the CEO's name?

The negative test should refuse with: `I could not find relevant information in the uploaded documents.`

## API Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Backend liveness check |
| `POST` | `/api/upload` | Multi-file upload; queues processing in background tasks |
| `GET` | `/api/documents` | Document status list with classification JSON |
| `GET` | `/api/documents/{document_id}` | Document metadata and page-level text/tables |
| `GET` | `/api/page-image/{page_id}` | Safely serves rendered page PNG by page ID |
| `POST` | `/api/chat` | Returns answer plus structured citations |
| `POST` | `/api/reprocess/{document_id}` | Reprocesses an existing uploaded document |

`/api/chat` returns:

```json
{
  "answer": "I found ... [sample_invoice_with_table.pdf, p. 1]",
  "citations": [
    {
      "document_id": "doc_...",
      "document_name": "sample_invoice_with_table.pdf",
      "page_id": "page_...",
      "page_number": 1,
      "quote": "Source excerpt...",
      "thumbnail_url": "http://localhost:8000/api/page-image/page_..."
    }
  ]
}
```

## Citation Behavior

- Backend answers include inline citations in `[document_name, p. X]` format.
- `/api/chat` also returns structured citation objects.
- The chat frontend renders citation cards with document name, page number, quote, and thumbnail.
- Clicking a citation thumbnail opens the full rendered page image in a modal.
- The app refuses when retrieval cannot ground the answer.

## Optional Ollama Setup

The default mode is local and free: deterministic classification plus extractive answers.

For optional local LLM mode:

```bash
ollama run qwen2.5:3b
```

Then edit `backend/.env`:

```env
USE_LLM=true
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
```

Restart FastAPI after changing `.env`.

## Security Decisions

### Implemented

Upload and validation:

- File extension allowlist: `.pdf`, `.png`, `.jpg`, `.jpeg`, `.txt`, `.md`.
- MIME allowlist for PDF, PNG, JPEG, plain text, Markdown, and browser `application/octet-stream`.
- Maximum upload size controlled by `MAX_UPLOAD_MB`.
- Filenames are sanitized before metadata storage.
- Stored files use generated document IDs rather than raw user-provided paths.

Storage and serving:

- Uploaded files, Chroma index, SQLite DB, and rendered pages stay under `backend/data`.
- Runtime data is excluded from git.
- API responses expose document/page IDs and API URLs, not raw filesystem paths.
- Page images are served only through `/api/page-image/{page_id}`.
- Page image serving resolves paths under `backend/data/pages` and returns 404 if the stored path escapes that directory.

API and retrieval:

- CORS is configured from `FRONTEND_ORIGIN`.
- Secrets are not hardcoded; `.env.example` documents expected configuration.
- Chat answers are generated from retrieved chunks and cite stored document/page metadata.
- Low-confidence or absent retrieval returns a refusal instead of inventing an answer.

Processing:

- Parser failures are captured per document and shown as `failed` status.
- OCR happens inside backend processing, not in the browser.
- Tables are preserved as Markdown-like text and stored with the page.

### Considered But Skipped

- User authentication and per-user/tenant document isolation.
- Encryption at rest for uploaded files, rendered pages, SQLite, and Chroma.
- Antivirus or malware scanning before parsing.
- Signed URLs for page images.
- Redis/Celery or another durable processing queue.
- Full audit logs and document access history.
- Automatic PII redaction before indexing.

### Future Work

- Add auth with workspace-level RBAC.
- Add tenant-isolated storage and vector collections.
- Encrypt uploads, page images, metadata, and vector data at rest.
- Add malware scanning and file content sniffing.
- Add document deletion that removes uploaded files, rendered pages, SQLite rows, and Chroma chunks.
- Add prompt-injection detection for uploaded document content.
- Add a human review workflow for restricted documents.

## Quality Checks

Backend:

```powershell
cd backend
python -m compileall app seed_samples.py
python seed_samples.py
```

Smoke test with FastAPI running:

```powershell
curl http://localhost:8000/health
curl http://localhost:8000/api/documents
```

Chat smoke test:

```powershell
curl -X POST http://localhost:8000/api/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"question\":\"What is the total amount in the invoice?\",\"history\":[]}"
```

Frontend:

```powershell
cd frontend
npm audit --json
npm run build
```

## Deployment Notes

### Render Backend

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment variables:
  - `APP_ENV=production`
  - `APP_HOST=https://your-render-service.onrender.com`
  - `FRONTEND_ORIGIN=https://your-vercel-app.vercel.app`
  - `MAX_UPLOAD_MB=25`
  - `STORAGE_DIR=./data`
  - `EMBEDDING_DIM=384`
  - `USE_LLM=false`
  - Optional Ollama variables only if using a reachable Ollama service

Render disk note: uploaded documents, rendered pages, SQLite, and Chroma are runtime data. Use persistent disk storage for anything beyond a temporary demo deployment.

### Vercel Frontend

- Root directory: `frontend`
- Build command: `npm run build`
- Install command: `npm install`
- Environment variable:

```env
NEXT_PUBLIC_API_BASE=https://your-render-service.onrender.com
```

## Video Walkthrough Checklist

Suggested 2-minute evaluator walkthrough:

- Show `samples/` contains six documents.
- Run or mention `python seed_samples.py`.
- Open `/upload` and show indexed document statuses and classification JSON.
- Open `/chat`.
- Ask an invoice or vendor agreement question.
- Point out inline citation format `[document_name, p. X]`.
- Show citation cards with thumbnails.
- Click a thumbnail to open the full page modal.
- Ask the negative CEO question and show refusal.
- Briefly mention Security Decisions from this README.

## Known Limitations

- Hashing embeddings are used by default so the project runs without model downloads; this is reliable for the included samples but less semantic than transformer embeddings.
- Offline answer synthesis is extractive. Ollama improves fluency but is optional.
- OCR quality depends on local Tesseract installation and source image quality.
- Upload processing uses FastAPI background tasks; production should use a durable worker queue.
- Runtime storage defaults to local disk and needs persistent storage in deployment.
- Browser voice input depends on Web Speech API support.
- No user authentication, tenant isolation, malware scanning, or encryption at rest is included in this assessment build.
