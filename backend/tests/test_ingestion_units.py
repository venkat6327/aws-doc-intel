import os
import boto3
import pytest
from moto import mock_aws

from app.rag.pdf_processor import chunk_pages, chunk_text
from app.services.s3_service import S3Service


def test_chunk_text_with_overlap() -> None:
    text = "A" * 1000
    chunks = chunk_text(text, chunk_size=400, chunk_overlap=100)
    # Step = 300 -> [0:400], [300:700], [600:1000] -> 3 chunks covering all 1000 chars
    assert len(chunks) == 3
    assert all(len(c) == 400 for c in chunks)


def test_chunk_pages_preserves_page_numbers() -> None:
    pages = [
        (1, "AWS Lambda runs code without provisioning servers."),
        (2, "Amazon Bedrock provides managed foundation models like Claude."),
    ]
    chunks = chunk_pages(pages, document_id="doc-42", chunk_size=500, chunk_overlap=50)
    assert len(chunks) == 2
    assert chunks[0].page_number == 1
    assert chunks[0].chunk_id == "doc-42#p1#c0"
    assert chunks[1].page_number == 2
    assert chunks[1].chunk_id == "doc-42#p2#c1"


def test_s3_presigned_urls_and_object_io() -> None:
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"

    with mock_aws():
        bucket = "test-doc-intel-bucket"
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=bucket)

        s3_svc = S3Service(bucket_name=bucket, region_name="us-east-1")
        upload_url = s3_svc.generate_presigned_upload_url("user-1", "doc-99")
        assert "users/user-1/docs/doc-99.pdf" in upload_url

        key = s3_svc.build_pdf_key("user-1", "doc-99")
        s3_svc.upload_bytes(key, b"%PDF-1.4 mock content", content_type="application/pdf")
        assert s3_svc.download_bytes(key) == b"%PDF-1.4 mock content"