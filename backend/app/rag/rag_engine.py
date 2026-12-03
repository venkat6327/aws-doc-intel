from collections import OrderedDict
from dataclasses import dataclass
from app.rag.embeddings import BedrockEmbeddingsClient
from app.rag.llm import BedrockClaudeClient
from app.rag.vector_store import FaissVectorStore, SearchResult
from app.schemas.chat import Citation
from app.services.s3_service import S3Service

SYSTEM_PROMPT = """You are DocIntel AI, a precise document intelligence assistant.
Answer the user's question using ONLY the provided document excerpts below.
Rules:
1. Cite the exact page number in brackets like [Page 3] whenever you state a fact.
2. If the provided excerpts do not contain enough information to answer the question, state clearly: "I could not find the answer to that in this document."
3. Never invent facts, numbers, or page numbers that are not in the excerpts."""


@dataclass(frozen=True)
class RagAnswer:
    answer: str
    citations: list[Citation]


def build_rag_prompt(
    question: str,
    results: list[SearchResult],
    max_context_chars: int = 6000,
) -> str:
    """Formats retrieved FAISS chunks with explicit page headers while enforcing a token budget."""
    context_blocks: list[str] = []
    used_chars = 0

    for idx, hit in enumerate(results, start=1):
        block = f"--- Excerpt {idx} (Page {hit.page_number}) ---\n{hit.text}"
        if used_chars + len(block) > max_context_chars and context_blocks:
            break
        context_blocks.append(block)
        used_chars += len(block)

    context_str = "\n\n".join(context_blocks)
    return f"Document Excerpts:\n{context_str}\n\nUser Question: {question}"


class RagEngine:
    """End-to-end Retrieval-Augmented Generation engine with warm-Lambda LRU index caching."""

    def __init__(
        self,
        s3_service: S3Service,
        embeddings_client: BedrockEmbeddingsClient,
        llm_client: BedrockClaudeClient,
        cache_max_size: int = 8,
    ) -> None:
        self._s3 = s3_service
        self._embeddings = embeddings_client
        self._llm = llm_client
        self._cache_max_size = cache_max_size
        self._index_cache: OrderedDict[str, FaissVectorStore] = OrderedDict()

    def _load_vector_store(self, user_id: str, document_id: str) -> FaissVectorStore:
        cache_key = f"{user_id}:{document_id}"
        if cache_key in self._index_cache:
            self._index_cache.move_to_end(cache_key)
            return self._index_cache[cache_key]

        prefix = self._s3.build_index_prefix(user_id, document_id)
        index_bytes = self._s3.download_bytes(f"{prefix}/index.faiss")
        meta_bytes = self._s3.download_bytes(f"{prefix}/metadata.json")
        store = FaissVectorStore.deserialize(index_bytes, meta_bytes)

        self._index_cache[cache_key] = store
        if len(self._index_cache) > self._cache_max_size:
            self._index_cache.popitem(last=False)

        return store

    def answer_question(
        self,
        user_id: str,
        document_id: str,
        question: str,
        top_k: int = 5,
    ) -> RagAnswer:
        store = self._load_vector_store(user_id, document_id)
        query_vector = self._embeddings.embed_text(question)
        hits = store.search(query_vector, top_k=top_k)

        if not hits:
            return RagAnswer(
                answer="I could not find the answer to that in this document.",
                citations=[],
            )

        user_prompt = build_rag_prompt(question, hits)
        answer_text = self._llm.generate_answer(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        seen_pages: set[int] = set()
        citations: list[Citation] = []
        for hit in hits:
            if hit.page_number not in seen_pages:
                seen_pages.add(hit.page_number)
                citations.append(
                    Citation(
                        page_number=hit.page_number,
                        snippet=hit.text[:220] + ("..." if len(hit.text) > 220 else ""),
                    )
                )

        return RagAnswer(answer=answer_text, citations=citations)