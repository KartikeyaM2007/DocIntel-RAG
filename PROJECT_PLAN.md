# 3-Day Build Plan

## Target
Ship a working Document Intelligence + Agentic RAG web app with Python backend and Next.js TypeScript frontend.

## Day 1: Core backend
1. Set up FastAPI project, SQLite metadata store and Chroma persistent index.
2. Implement secure bulk upload with file type, size, filename and storage controls.
3. Implement parsers:
   - PDF page rendering with PyMuPDF.
   - PDF text extraction with PyMuPDF and pdfplumber.
   - Table extraction as Markdown using pdfplumber.
   - OCR fallback with pytesseract for scanned or low-text pages.
   - Text and image file support.
4. Store both page text and rendered page image for every page.
5. Add seed script and 6 sample documents.

## Day 2: Intelligence layer
1. Add structured JSON classifier.
2. Use Ollama/local LLM when enabled.
3. Provide rule-based fallback so the app still runs without paid services.
4. Chunk pages, embed chunks, index in Chroma.
5. Build retrieval with relevance verification to avoid hallucination.
6. Build answer synthesis with inline citations in `[document p. page]` format.

## Day 3: Frontend, polish and deployment
1. Build separate Bulk Upload page with per-file status polling.
2. Build Chatbot page with multi-turn conversation history.
3. Render citation thumbnails and full-page preview modal.
4. Add browser voice input bonus with live transcript.
5. Write README with setup, architecture and Security Decisions.
6. Deploy backend to Render and frontend to Vercel.
7. Record optional 2-minute walkthrough.

## Demo questions to test
- What is the total amount in the invoice?
- Which document contains medical data?
- What are the security rules for uploaded documents?
- What improved in the quarterly operations report?
- What does the vendor agreement say about confidentiality?
- What is the receipt total?
- Ask something absent: What is the CEO's name?

## Acceptance checklist
- Bulk upload accepts at least 5 sample files.
- Every document reaches `indexed` or shows a clear failure.
- Classification JSON appears in the upload table.
- Chat answers include citations.
- Cited page thumbnails are visible.
- Clicking a thumbnail opens the full page image.
- Empty/irrelevant questions get a refusal instead of hallucination.
- README explains security decisions and skipped improvements.
