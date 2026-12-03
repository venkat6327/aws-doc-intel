from fastapi import APIRouter, Response, status
from app.schemas.documents import DocumentResponse, UploadUrlRequest, UploadUrlResponse
from app.services.document_service import document_service

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

# Temporary local user ID; replaced by verified Cognito JWT sub in Phase 8
LOCAL_USER_ID = "user-1"


@router.get("", response_model=list[DocumentResponse])
def list_documents() -> list[DocumentResponse]:
    return document_service.list_documents(LOCAL_USER_ID)


@router.post("/upload-url", response_model=UploadUrlResponse, status_code=status.HTTP_201_CREATED)
def request_upload_url(payload: UploadUrlRequest) -> UploadUrlResponse:
    return document_service.create_upload_request(LOCAL_USER_ID, payload)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str) -> DocumentResponse:
    return document_service.get_document(LOCAL_USER_ID, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str) -> Response:
    document_service.delete_document(LOCAL_USER_ID, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)