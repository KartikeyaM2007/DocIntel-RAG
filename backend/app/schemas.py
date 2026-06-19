from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list)


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_id: str
    page_number: int
    quote: str
    thumbnail_url: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


class DocumentSummary(BaseModel):
    id: str
    original_name: str
    mime_type: str
    size_bytes: int
    status: str
    classification: dict | None = None
    error: str | None = None
    created_at: str
    updated_at: str
