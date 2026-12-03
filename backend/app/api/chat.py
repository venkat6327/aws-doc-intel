from fastapi import APIRouter, status
from app.schemas.chat import (
    AskQuestionRequest,
    AskQuestionResponse,
    ConversationResponse,
    MessageResponse,
)
from app.services.chat_service import chat_service

router = APIRouter(prefix="/api/v1/conversations", tags=["Chat"])

LOCAL_USER_ID = "user-1"


@router.get("", response_model=list[ConversationResponse])
def list_conversations() -> list[ConversationResponse]:
    return chat_service.list_conversations(LOCAL_USER_ID)


@router.get("/{document_id}/messages", response_model=list[MessageResponse])
def get_messages(document_id: str) -> list[MessageResponse]:
    return chat_service.get_messages(LOCAL_USER_ID, document_id)


@router.post(
    "/{document_id}/messages",
    response_model=AskQuestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def ask_question(document_id: str, payload: AskQuestionRequest) -> AskQuestionResponse:
    return chat_service.ask_question(LOCAL_USER_ID, document_id, payload)