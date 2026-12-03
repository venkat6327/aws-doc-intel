from fastapi import APIRouter, Depends, Response, status
from app.core.auth import get_current_user_id
from app.schemas.documents import DocumentResponse, UploadUrlRequest, UploadUrlResponse
from app.services.document_service import document_service

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])


@router.get("", response_model=list[DocumentResponse])
def list_documents(user_id: str = Depends(get_current_user_id)) -> list[DocumentResponse]:
    return document_service.list_documents(user_id)


@router.post("/upload-url", response_model=UploadUrlResponse, status_code=status.HTTP_201_CREATED)
def request_upload_url(
    payload: UploadUrlRequest,
    user_id: str = Depends(get_current_user_id),
) -> UploadUrlResponse:
    return document_service.create_upload_request(user_id, payload)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
) -> DocumentResponse:
    return document_service.get_document(user_id, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
) -> Response:
    document_service.delete_document(user_id, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)