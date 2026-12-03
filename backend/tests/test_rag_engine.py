import os
import boto3
from moto import mock_aws

from app.rag.pdf_processor import TextChunk
from app.rag.rag_engine import RagEngine, build_rag_prompt
from app.rag.vector_store import FaissVectorStore, SearchResult
from app.services.s3_service import S3Service


class FakeEmbeddings:
    def embed_text(self, text: str) -> list[float]:
        # Query about "cost" aligns with chunk on Page 5
        if "cost" in text.lower():
            return [0.0, 1.0, 0.0, 0.0]
        return [1.0, 0.0, 0.0, 0.0]


class FakeClaude:
    def __init__(self) -> None:
        self.last_prompt: str = ""

    def generate_answer(self, system_prompt: str, user_prompt: str, **_kwargs) -> str:
        self.last_prompt = user_prompt
        return "Serverless Lambda reduced compute costs by 68% [Page 5]."


def test_build_rag_prompt_includes_page_numbers() -> None:
    hits = [SearchResult("d1#p3#c0", 3, "AWS Cognito handles JWT auth.", 0.95)]
    prompt = build_rag_prompt("How is auth handled?", hits)
    assert "(Page 3)" in prompt
    assert "AWS Cognito handles JWT auth." in prompt
    assert "How is auth handled?" in prompt


def test_rag_engine_retrieves_and_cites_correct_page() -> None:
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"

    with mock_aws():
        bucket = "test-rag-bucket"
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket=bucket)
        s3_svc = S3Service(bucket_name=bucket)

        # Build & upload a FAISS index with 2 distinct pages
        store = FaissVectorStore(dimension=4)
        store.add_chunks(
            chunks=[
                TextChunk("doc-1#p1#c0", 1, 0, "Introduction to our Q4 architecture."),
                TextChunk("doc-1#p5#c1", 5, 1, "Migrating to Lambda cut compute cost by 68%."),
            ],
            embeddings=[
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
            ],
        )
        index_bytes, meta_bytes = store.serialize()
        prefix = s3_svc.build_index_prefix("user-1", "doc-1")
        s3_svc.upload_bytes(f"{prefix}/index.faiss", index_bytes)
        s3_svc.upload_bytes(f"{prefix}/metadata.json", meta_bytes)

        fake_claude = FakeClaude()
        engine = RagEngine(s3_svc, FakeEmbeddings(), fake_claude)  # type: ignore[arg-type]

        result = engine.answer_question("user-1", "doc-1", "How much did cost drop?", top_k=1)

        assert "[Page 5]" in result.answer
        assert len(result.citations) == 1
        assert result.citations[0].page_number == 5
        assert "Page 5" in fake_claude.last_prompt