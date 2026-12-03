import os
import boto3
from moto import mock_aws

from app.db.dynamodb_repo import DynamoDBRepository
from app.rag.pdf_processor import TextChunk
from app.rag.rag_engine import RagEngine, build_rag_prompt
from app.rag.vector_store import FaissVectorStore, SearchResult
from app.services.s3_service import S3Service


class CountingS3Service(S3Service):
    """Tracks S3 download_bytes calls to verify warm-Lambda LRU caching."""

    def __init__(self, bucket_name: str, region_name: str = "us-east-1") -> None:
        super().__init__(bucket_name=bucket_name, region_name=region_name)
        self.download_count = 0

    def download_bytes(self, key: str) -> bytes:
        self.download_count += 1
        return super().download_bytes(key)


class FakeEmbeddings:
    def embed_text(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0, 0.0]


class FakeClaude:
    def generate_answer(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
        return "Cached FAISS index answered this query [Page 1]."


def test_prompt_enforces_token_budget() -> None:
    hits = [
        SearchResult("d1#p1#c0", 1, "A" * 400, 0.99),
        SearchResult("d1#p2#c1", 2, "B" * 400, 0.95),
        SearchResult("d1#p3#c2", 3, "C" * 400, 0.90),
    ]
    prompt = build_rag_prompt("Summarize", hits, max_context_chars=500)
    assert "(Page 1)" in prompt
    assert "(Page 2)" not in prompt


def test_rag_engine_caches_faiss_index_across_warm_queries() -> None:
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"

    with mock_aws():
        bucket = "test-cache-bucket"
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=bucket)
        s3_svc = CountingS3Service(bucket_name=bucket)

        store = FaissVectorStore(dimension=4)
        store.add_chunks(
            chunks=[TextChunk("doc-1#p1#c0", 1, 0, "Serverless caching reduces S3 latency.")],
            embeddings=[[1.0, 0.0, 0.0, 0.0]],
        )
        index_bytes, meta_bytes = store.serialize()
        prefix = s3_svc.build_index_prefix("user-1", "doc-1")
        s3_svc.upload_bytes(f"{prefix}/index.faiss", index_bytes)
        s3_svc.upload_bytes(f"{prefix}/metadata.json", meta_bytes)

        engine = RagEngine(s3_svc, FakeEmbeddings(), FakeClaude())  # type: ignore[arg-type]

        # Query 1 -> downloads index.faiss + metadata.json (2 S3 GETs)
        ans1 = engine.answer_question("user-1", "doc-1", "What reduces latency?")
        assert "[Page 1]" in ans1.answer
        assert s3_svc.download_count == 2

        # Query 2 -> served from LRU cache (still 2 S3 GETs)
        ans2 = engine.answer_question("user-1", "doc-1", "Tell me more.")
        assert "[Page 1]" in ans2.answer
        assert s3_svc.download_count == 2