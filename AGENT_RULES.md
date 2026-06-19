# Agent Build Rules

Use these rules if you continue the project in Cursor, Antigravity or another coding agent.

## Non-negotiable behavior
1. Do not remove page-level citations. Every grounded answer must include document name and page number.
2. Do not expose raw local file paths in API responses.
3. Do not store uploads in the frontend public directory.
4. Do not add paid-only services as required dependencies.
5. Do not put API keys or secrets in code or README examples.
6. When changing parsing code, test with all files in `samples/`.
7. If retrieval confidence is weak, refuse to answer instead of inventing.
8. Preserve the separate `/upload` and `/chat` pages.
9. Keep classification output as valid structured JSON.
10. Keep sample documents in the repo so the app works on first run.

## Preferred implementation direction
- Backend: FastAPI, SQLite, PyMuPDF, pdfplumber, pytesseract, Chroma.
- Frontend: Next.js App Router, TypeScript, plain CSS.
- LLM: optional Ollama local model. The app must still run with fallback logic when no LLM is available.

## Testing loop
1. Run backend.
2. Run `python seed_samples.py`.
3. Open `/upload` and confirm all docs are indexed.
4. Open `/chat` and ask the demo questions from `PROJECT_PLAN.md`.
5. Check that citations and thumbnails match the cited pages.
