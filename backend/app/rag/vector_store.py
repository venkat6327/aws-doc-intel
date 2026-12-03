from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
import json
import faiss
import numpy as np
from app.rag.pdf_processor import TextChunk


@dataclass(frozen=True)
class SearchResult:
    chunk_id: str
    page_number: int
    text: str
    score: float


class VectorStore(ABC):
    """Abstract interface so FAISS can be swapped for OpenSearch Serverless or S3 Vectors later."""

    @abstractmethod
    def add_chunks(self, chunks: list[TextChunk], embeddings: list[list[float]]) -> None:
        pass

    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int = 5) -> list[SearchResult]:
        pass


class FaissVectorStore(VectorStore):
    """FAISS-backed vector store using Inner Product (cosine similarity on normalized vectors)."""

    def __init__(self, dimension: int = 1024) -> None:
        self._dimension = dimension
        self._index = faiss.IndexFlatIP(dimension)
        self._metadata: list[dict] = []

    def add_chunks(self, chunks: list[TextChunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")
        if not chunks:
            return

        vectors = np.array(embeddings, dtype=np.float32)
        if vectors.shape[1] != self._dimension:
            raise ValueError(f"Expected dimension {self._dimension}, got {vectors.shape[1]}")

        self._index.add(vectors)
        self._metadata.extend(asdict(chunk) for chunk in chunks)

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[SearchResult]:
        if self._index.ntotal == 0:
            return []

        k = min(top_k, self._index.ntotal)
        query_vec = np.array([query_embedding], dtype=np.float32)
        scores, indices = self._index.search(query_vec, k)

        results: list[SearchResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            meta = self._metadata[idx]
            results.append(
                SearchResult(
                    chunk_id=meta["chunk_id"],
                    page_number=meta["page_number"],
                    text=meta["text"],
                    score=float(score),
                )
            )
        return results

    def serialize(self) -> tuple[bytes, bytes]:
        """Serializes FAISS binary index and JSON metadata for storage in Amazon S3."""
        index_bytes = faiss.serialize_index(self._index).tobytes()
        meta_bytes = json.dumps(self._metadata).encode("utf-8")
        return index_bytes, meta_bytes

    @classmethod
    def deserialize(cls, index_bytes: bytes, meta_bytes: bytes) -> "FaissVectorStore":
        index_array = np.frombuffer(index_bytes, dtype=np.uint8)
        index = faiss.deserialize_index(index_array)
        store = cls(dimension=index.d)
        store._index = index
        store._metadata = json.loads(meta_bytes.decode("utf-8"))
        return store