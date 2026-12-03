from fastapi import APIRouter, Depends, status
from app.core.auth import get_current_user_id
from app.schemas.chat import (
    AskQuestionRequest,
    AskQuestionResponse,
    ConversationResponse,
    MessageResponse,
)
from app.services.chat_service import chat_service

router = APIRouter(prefix="/api/v1/conversations", tags=["Chat"])


@router.get("", response_model=list[ConversationResponse])
def list_conversations(user_id: str = Depends(get_current_user_id)) -> list[ConversationResponse]:
    return chat_service.list_conversations(user_id)


@router.get("/{document_id}/messages", response_model=list[MessageResponse])
def get_messages(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
) -> list[MessageResponse]:
    return chat_service.get_messages(user_id, document_id)


@router.post(
    "/{document_id}/messages",
    response_model=AskQuestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def ask_question(
    document_id: str,
    payload: AskQuestionRequest,
    user_id: str = Depends(get_current_user_id),
) -> AskQuestionResponse:
    return chat_service.ask_question(user_id, document_id, payload)