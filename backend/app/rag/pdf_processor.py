from dataclasses import dataclass
from io import BytesIO
from pypdf import PdfReader


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    page_number: int
    chunk_index: int
    text: str


def extract_pages(pdf_bytes: bytes) -> list[tuple[int, str]]:
    """Extracts (1-indexed page_number, cleaned_text) for every page in a PDF."""
    reader = PdfReader(BytesIO(pdf_bytes))
    pages: list[tuple[int, str]] = []

    for idx, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        cleaned = " ".join(raw_text.split())
        if cleaned:
            pages.append((idx, cleaned))

    return pages


def chunk_text(text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> list[str]:
    """Splits text into overlapping windows so sentences aren't lost at boundaries."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and < chunk_size")

    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    step = chunk_size - chunk_overlap
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start += step

    return chunks


def chunk_pages(
    pages: list[tuple[int, str]],
    document_id: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[TextChunk]:
    """Converts extracted (page_number, text) tuples into indexed TextChunk objects."""
    result: list[TextChunk] = []
    global_idx = 0

    for page_number, page_text in pages:
        for piece in chunk_text(page_text, chunk_size=chunk_size, chunk_overlap=chunk_overlap):
            result.append(
                TextChunk(
                    chunk_id=f"{document_id}#p{page_number}#c{global_idx}",
                    page_number=page_number,
                    chunk_index=global_idx,
                    text=piece,
                )
            )
            global_idx += 1

    return result