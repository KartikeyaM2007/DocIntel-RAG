'use client';

import { useEffect, useState } from 'react';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';

type Citation = {
  document_id: string;
  document_name: string;
  page_id: string;
  page_number: number;
  quote: string;
  thumbnail_url: string;
};

type Message = {
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
};

export default function ChatPage() {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceSupported, setVoiceSupported] = useState(false);
  const [modalImage, setModalImage] = useState<string | null>(null);

  useEffect(() => {
    const w = window as unknown as { SpeechRecognition?: unknown; webkitSpeechRecognition?: unknown };
    setVoiceSupported(Boolean(w.SpeechRecognition || w.webkitSpeechRecognition));
  }, []);

  async function ask() {
    const trimmed = question.trim();
    if (!trimmed) return;
    const nextMessages: Message[] = [...messages, { role: 'user', content: trimmed }];
    setMessages(nextMessages);
    setQuestion('');
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: trimmed, history: nextMessages.slice(-8).map(({ role, content }) => ({ role, content })) })
      });
      if (!res.ok) throw new Error(await res.text());
      const data: { answer: string; citations: Citation[] } = await res.json();
      setMessages([...nextMessages, { role: 'assistant', content: data.answer, citations: data.citations }]);
    } catch (err) {
      setMessages([...nextMessages, { role: 'assistant', content: err instanceof Error ? err.message : 'Chat failed' }]);
    } finally {
      setBusy(false);
    }
  }

  function startVoice() {
    const w = window as unknown as { SpeechRecognition?: any; webkitSpeechRecognition?: any };
    const SpeechRecognition = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = 'en-US';
    recognition.onstart = () => setListening(true);
    recognition.onend = () => setListening(false);
    recognition.onresult = (event: any) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      setQuestion(transcript);
    };
    recognition.start();
  }

  return (
    <main className="container grid">
      <section className="card">
        <h1 className="h2">Chatbot</h1>
        <p className="p">Ask questions against indexed documents. Every grounded answer includes document name and page number citations plus clickable page thumbnails.</p>
      </section>

      <section className="chat">
        {messages.map((message, index) => (
          <article key={index} className={`message ${message.role}`}>
            <strong>{message.role === 'user' ? 'You' : 'Assistant'}</strong>
            <div>{message.content}</div>
            {!!message.citations?.length && (
              <div className="citations">
                {message.citations.map((citation) => (
                  <button className="citation" key={`${citation.page_id}-${citation.page_number}`} onClick={() => setModalImage(citation.thumbnail_url)}>
                    <img src={citation.thumbnail_url} alt={`${citation.document_name} page ${citation.page_number}`} />
                    <strong>{citation.document_name}</strong>
                    <p className="small">Page {citation.page_number}</p>
                    <p className="small">{citation.quote}</p>
                  </button>
                ))}
              </div>
            )}
          </article>
        ))}
      </section>

      <section className="card grid">
        <textarea className="textarea" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask: What is the invoice total? Which document contains medical data?" />
        <div className="row">
          <button className="button" disabled={busy || !question.trim()} onClick={ask}>{busy ? 'Answering...' : 'Ask'}</button>
          <button className="button secondary" disabled={!voiceSupported || busy} onClick={startVoice}>{listening ? 'Listening...' : 'Voice input'}</button>
        </div>
      </section>

      {modalImage && (
        <div className="modal" onClick={() => setModalImage(null)}>
          <img src={modalImage} alt="Full cited page" />
        </div>
      )}
    </main>
  );
}
