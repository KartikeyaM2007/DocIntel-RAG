import type { Metadata } from 'next';
import Link from 'next/link';
import './globals.css';

export const metadata: Metadata = {
  title: 'Document Intelligence + Agentic RAG',
  description: 'AI Engineer assessment project with OCR, classification, RAG citations and page thumbnails.'
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="header">
          <Link className="logo" href="/">DocIntel RAG</Link>
          <nav className="nav">
            <Link href="/upload">Bulk Upload</Link>
            <Link href="/chat">Chatbot</Link>
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
