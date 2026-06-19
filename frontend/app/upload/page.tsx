'use client';

import { useEffect, useRef, useState } from 'react';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';

type DocumentSummary = {
  id: string;
  original_name: string;
  mime_type: string;
  size_bytes: number;
  status: string;
  classification?: Record<string, unknown> | null;
  error?: string | null;
  created_at: string;
  updated_at: string;
};

function statusClass(status: string) {
  if (status === 'indexed') return 'badge good';
  if (status === 'failed') return 'badge bad';
  return 'badge';
}

export default function UploadPage() {
  const [files, setFiles] = useState<FileList | null>(null);
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const inputRef = useRef<HTMLInputElement | null>(null);

  async function loadDocs() {
    const res = await fetch(`${API_BASE}/api/documents`);
    if (res.ok) setDocs(await res.json());
  }

  useEffect(() => {
    loadDocs();
    const timer = setInterval(loadDocs, 2500);
    return () => clearInterval(timer);
  }, []);

  async function upload() {
    if (!files || files.length === 0) return;
    setBusy(true);
    setMessage('Uploading and queueing parser...');
    const form = new FormData();
    Array.from(files).forEach((file) => form.append('files', file));
    try {
      const res = await fetch(`${API_BASE}/api/upload`, { method: 'POST', body: form });
      if (!res.ok) throw new Error(await res.text());
      setMessage('Upload accepted. Status will move through parsing, classifying and indexed.');
      inputRef.current!.value = '';
      setFiles(null);
      await loadDocs();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="container grid">
      <section className="card">
        <h1 className="h2">Bulk Upload</h1>
        <p className="p">Upload multiple PDFs, images or text files. The backend stores rendered page images and extracted text for each page.</p>
        <div className="row">
          <input ref={inputRef} className="input" type="file" multiple accept=".pdf,.png,.jpg,.jpeg,.txt,.md" onChange={(e) => setFiles(e.target.files)} />
          <button className="button" disabled={busy || !files?.length} onClick={upload}>Upload</button>
        </div>
        {message && <p className="small">{message}</p>}
      </section>

      <section className="card">
        <h2 className="h2">Knowledge Base Status</h2>
        <table className="table">
          <thead>
            <tr><th>File</th><th>Status</th><th>Classification</th><th>Updated</th></tr>
          </thead>
          <tbody>
            {docs.map((doc) => (
              <tr key={doc.id}>
                <td>{doc.original_name}<br /><span className="small">{Math.round(doc.size_bytes / 1024)} KB</span></td>
                <td><span className={statusClass(doc.status)}>{doc.status}</span>{doc.error && <p className="small">{doc.error}</p>}</td>
                <td>
                  {doc.classification ? (
                    <pre className="small">{JSON.stringify(doc.classification, null, 2)}</pre>
                  ) : <span className="small">Pending</span>}
                </td>
                <td className="small">{new Date(doc.updated_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}
