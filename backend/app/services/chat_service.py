from datetime import datetime, timezone
import uuid
from app.schemas.chat import (
    AskQuestionRequest,
    AskQuestionResponse,
    Citation,
    ConversationResponse,
    MessageResponse,
)
from app.services.document_service import document_service


class ChatService:
    """In-memory chat service for Phase 3; replaced with DynamoDB + Bedrock RAG in Phases 4 & 7."""

    def __init__(self) -> None:
        self._conversations: dict[str, ConversationResponse] = {}
        self._messages: dict[str, list[MessageResponse]] = {}

    def list_conversations(self, user_id: str) -> list[ConversationResponse]:
        user_doc_ids = {doc.id for doc in document_service.list_documents(user_id)}
        return [conv for conv in self._conversations.values() if conv.document_id in user_doc_ids]

    def get_messages(self, user_id: str, document_id: str) -> list[MessageResponse]:
        # Enforces ownership check via document_service
        document_service.get_document(user_id, document_id)
        return self._messages.get(document_id, [])

    def ask_question(
        self, user_id: str, document_id: str, payload: AskQuestionRequest
    ) -> AskQuestionResponse:
        doc = document_service.get_document(user_id, document_id)
        now = datetime.now(timezone.utc).isoformat()
        conv_id = f"conv-{document_id}"

        if document_id not in self._conversations:
            self._conversations[document_id] = ConversationResponse(
                id=conv_id,
                document_id=document_id,
                document_name=doc.file_name,
                title=payload.question[:60],
                updated_at=now,
            )
        else:
            self._conversations[document_id].updated_at = now

        user_msg = MessageResponse(
            id=f"msg-{uuid.uuid4().hex[:10]}",
            conversation_id=conv_id,
            role="user",
            content=payload.question,
            created_at=now,
        )

        assistant_msg = MessageResponse(
            id=f"msg-{uuid.uuid4().hex[:10]}",
            conversation_id=conv_id,
            role="assistant",
            content=f"[Local Mock RAG] Answer for '{payload.question}' grounded in {doc.file_name}.",
            citations=[
                Citation(
                    page_number=1,
                    snippet=f"Mock excerpt from page 1 of {doc.file_name}.",
                )
            ],
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        self._messages.setdefault(document_id, []).extend([user_msg, assistant_msg])
        return AskQuestionResponse(user_message=user_msg, assistant_message=assistant_msg)


chat_service = ChatService()