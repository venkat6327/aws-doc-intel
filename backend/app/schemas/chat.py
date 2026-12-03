from typing import Literal
from pydantic import BaseModel, Field


class Citation(BaseModel):
    page_number: int
    snippet: str


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: Literal["user", "assistant"]
    content: str
    citations: list[Citation] = []
    created_at: str


class ConversationResponse(BaseModel):
    id: str
    document_id: str
    document_name: str
    title: str
    updated_at: str


class AskQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class AskQuestionResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse