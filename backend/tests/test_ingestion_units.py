from io import BytesIO
import os
import boto3
from moto import mock_aws
from pypdf import PdfWriter

from app.db.dynamodb_repo import DynamoDBRepository
from app.rag.vector_store import FaissVectorStore
from app.services.ingestion_service import IngestionService
from app.services.s3_service import S3Service


class FakeEmbeddingsClient:
    """Deterministic 4-dim unit-vector embedder for zero-cost local pipeline tests."""

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0, 0.0, 0.0] for _ in texts]


def test_faiss_serialize_deserialize_and_search() -> None:
    from app.rag.pdf_processor import TextChunk

    chunks = [
        TextChunk("d1#p1#c0", 1, 0, "AWS Lambda is serverless compute."),
        TextChunk("d1#p2#c1", 2, 1, "Amazon S3 stores PDFs and FAISS indexes."),
    ]
    embeddings = [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]

    store = FaissVectorStore(dimension=4)
    store.add_chunks(chunks, embeddings)

    index_bytes, meta_bytes = store.serialize()
    restored = FaissVectorStore.deserialize(index_bytes, meta_bytes)

    hits = restored.search([0.0, 1.0, 0.0, 0.0], top_k=1)
    assert len(hits) == 1
    assert hits[0].page_number == 2
    assert "Amazon S3" in hits[0].text


def test_ingestion_service_idempotency_and_failure_status() -> None:
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"

    with mock_aws():
        bucket = "test-bucket"
        table = "test-table"
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=bucket)
        boto3.client("dynamodb", region_name="us-east-1").create_table(
            TableName=table,
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        s3_svc = S3Service(bucket_name=bucket)
        db_repo = DynamoDBRepository(table_name=table)
        service = IngestionService(s3_svc, db_repo, FakeEmbeddingsClient(), embedding_dim=4)  # type: ignore[arg-type]

        # 1. Idempotency: READY document is skipped cleanly
        db_repo.put_document(
            {
                "id": "doc-ready",
                "user_id": "user-1",
                "file_name": "done.pdf",
                "file_size_bytes": 100,
                "page_count": 2,
                "status": "READY",
                "uploaded_at": "2026-12-03T12:00:00Z",
            }
        )
        assert service.process_document("user-1", "doc-ready") == 0

        # 2. Blank PDF fails cleanly and marks status = FAILED
        blank_pdf = BytesIO()
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        writer.write(blank_pdf)

        db_repo.put_document(
            {
                "id": "doc-blank",
                "user_id": "user-1",
                "file_name": "blank.pdf",
                "file_size_bytes": 100,
                "page_count": 1,
                "status": "PENDING",
                "uploaded_at": "2026-12-03T12:01:00Z",
            }
        )
        s3_svc.upload_bytes(s3_svc.build_pdf_key("user-1", "doc-blank"), blank_pdf.getvalue())

        try:
            service.process_document("user-1", "doc-blank")
            assert False, "Expected ValueError for blank PDF"
        except ValueError:
            pass

        failed_doc = db_repo.get_document("user-1", "doc-blank")
        assert failed_doc is not None
        assert failed_doc["status"] == "FAILED"