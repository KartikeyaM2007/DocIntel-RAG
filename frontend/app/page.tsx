import Link from 'next/link';

export default function Home() {
  return (
    <main className="container">
      <section className="hero">
        <div className="card">
          <h1 className="h1">Document intelligence with page grounded RAG.</h1>
          <p className="p">
            Upload messy PDFs, scanned pages, tables, images and text files. The backend parses every page,
            renders thumbnails, classifies each document and indexes chunks for grounded answers with citations.
          </p>
          <div className="row">
            <Link className="button" href="/upload">Upload documents</Link>
            <Link className="button secondary" href="/chat">Ask questions</Link>
          </div>
        </div>
        <div className="card grid">
          <h2 className="h2">Assessment coverage</h2>
          <span className="badge good">OCR parser</span>
          <span className="badge good">Table extraction</span>
          <span className="badge good">Structured JSON classification</span>
          <span className="badge good">Agentic RAG with citations</span>
          <span className="badge good">Page thumbnails and full preview</span>
          <span className="badge good">Bulk upload status</span>
          <span className="badge good">Voice input bonus</span>
        </div>
      </section>
    </main>
  );
}
