from datetime import datetime, timezone
import uuid
from app.core.exceptions import NotFoundError, ValidationError
from app.schemas.documents import DocumentResponse, UploadUrlRequest, UploadUrlResponse


class DocumentService:
    """In-memory document store for Phase 3; replaced with DynamoDB + S3 in Phases 4 & 6."""

    def __init__(self) -> None:
        self._documents: dict[str, DocumentResponse] = {}

    def list_documents(self, user_id: str) -> list[DocumentResponse]:
        return [doc for doc in self._documents.values() if doc.user_id == user_id]

    def get_document(self, user_id: str, document_id: str) -> DocumentResponse:
        doc = self._documents.get(document_id)
        if not doc or doc.user_id != user_id:
            raise NotFoundError("Document", document_id)
        return doc

    def create_upload_request(self, user_id: str, payload: UploadUrlRequest) -> UploadUrlResponse:
        if payload.content_type != "application/pdf" or not payload.file_name.lower().endswith(".pdf"):
            raise ValidationError("Only PDF files (.pdf) are supported.")

        doc_id = f"doc-{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()

        doc = DocumentResponse(
            id=doc_id,
            user_id=user_id,
            file_name=payload.file_name,
            file_size_bytes=payload.file_size_bytes,
            page_count=1,
            status="PENDING",
            uploaded_at=now,
        )
        self._documents[doc_id] = doc

        # Mock presigned URL for local Phase 3 testing; real S3 URL generated in Phase 6
        mock_presigned_url = f"https://s3.us-east-1.amazonaws.com/mock-bucket/users/{user_id}/docs/{doc_id}.pdf?signature=local-mock"
        return UploadUrlResponse(document=doc, upload_url=mock_presigned_url)

    def delete_document(self, user_id: str, document_id: str) -> None:
        self.get_document(user_id, document_id)
        del self._documents[document_id]


document_service = DocumentService()