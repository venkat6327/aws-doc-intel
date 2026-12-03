from app.core.logging import get_logger
from app.db.dynamodb_repo import DynamoDBRepository
from app.rag.embeddings import BedrockEmbeddingsClient
from app.rag.pdf_processor import chunk_pages, extract_pages
from app.rag.vector_store import FaissVectorStore
from app.services.s3_service import S3Service

logger = get_logger("docintel.ingestion")


class IngestionService:
    """Orchestrates end-to-end PDF extraction, chunking, embedding, and FAISS indexing."""

    def __init__(
        self,
        s3_service: S3Service,
        db_repo: DynamoDBRepository,
        embeddings_client: BedrockEmbeddingsClient,
        embedding_dim: int = 1024,
    ) -> None:
        self._s3 = s3_service
        self._db = db_repo
        self._embeddings = embeddings_client
        self._embedding_dim = embedding_dim

    def process_document(self, user_id: str, document_id: str) -> int:
        """Processes a single uploaded PDF. Returns the number of indexed chunks."""
        existing = self._db.get_document(user_id, document_id)
        if existing and existing.get("status") == "READY":
            logger.info(f"Skipping already READY document {document_id} (idempotent)")
            return 0

        self._db.update_document_status(user_id, document_id, status="PROCESSING")

        try:
            pdf_key = self._s3.build_pdf_key(user_id, document_id)
            pdf_bytes = self._s3.download_bytes(pdf_key)

            pages = extract_pages(pdf_bytes)
            if not pages:
                raise ValueError("No extractable text found in PDF.")

            chunks = chunk_pages(pages, document_id=document_id)
            vectors = self._embeddings.embed_batch([c.text for c in chunks])

            store = FaissVectorStore(dimension=self._embedding_dim)
            store.add_chunks(chunks, vectors)
            index_bytes, meta_bytes = store.serialize()

            prefix = self._s3.build_index_prefix(user_id, document_id)
            self._s3.upload_bytes(f"{prefix}/index.faiss", index_bytes)
            self._s3.upload_bytes(
                f"{prefix}/metadata.json", meta_bytes, content_type="application/json"
            )

            self._db.update_document_status(
                user_id, document_id, status="READY", page_count=len(pages)
            )
            logger.info(f"Indexed {len(chunks)} chunks across {len(pages)} pages for {document_id}")
            return len(chunks)

        except Exception as exc:
            logger.error(f"Ingestion failed for {document_id}: {exc}")
            self._db.update_document_status(user_id, document_id, status="FAILED")
            raise