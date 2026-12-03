from typing import Literal
from pydantic import BaseModel, Field

DocumentStatus = Literal["PENDING", "PROCESSING", "READY", "FAILED"]


class UploadUrlRequest(BaseModel):
    file_name: str = Field(..., min_length=1, max_length=255)
    file_size_bytes: int = Field(..., gt=0, le=25 * 1024 * 1024)  # Max 25 MB
    content_type: str = Field(default="application/pdf")


class DocumentResponse(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_size_bytes: int
    page_count: int = 1
    status: DocumentStatus
    uploaded_at: str


class UploadUrlResponse(BaseModel):
    document: DocumentResponse
    upload_url: str
    expires_in_seconds: int = 300