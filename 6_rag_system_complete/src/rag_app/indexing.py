"""Indexing phase: load, validate, chunk, embed, and persist documents."""

import hashlib
import logging
import uuid
from pathlib import Path

from rag_app.chunking import create_chunks
from rag_app.config import Settings
from rag_app.document_loader import load_raw_documents
from rag_app.embeddings import EmbeddingService
from rag_app.index_store import save_index
from rag_app.models import Chunk, Document
from rag_app.text_processing import (
    find_missing_metadata,
    parse_document_header,
    remove_repeated_lines
)

LOGGER = logging.getLogger(__name__)
DOCUMENT_NAMESPACE = uuid.UUID("6f1d2c9e-8b34-4a57-9c0e-2d7a41b5e6f3")


def create_document_id(relative_path: str) -> str:
    """Create a stable document identifier from its normalized path."""
    if not relative_path or not relative_path.strip():
        raise ValueError(f"relative_path cannot be empty")
    canonical_path = relative_path.replace("\\", "/").strip().lower()
    return str(uuid.uuid5(DOCUMENT_NAMESPACE, canonical_path))


def create_content_hash(text: str) -> str:
    """Return the SHA-256 fingerprint of normalized document content."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_document(
        relative_path: str,
        raw_text: str,
        required_metadata: tuple[str, ...],
) -> Document:
    """Parse and validate a source document before expensive processing."""
    title, version, document_date, body = parse_document_header(raw_text)
    metadata = {"title": title, "date": document_date}
    missing_fields = find_missing_metadata(metadata, required_metadata)
    if missing_fields:
        raise ValueError(
            f"required metadata missing in {relative_path}: {', '.join(missing_fields)}"
        )
    if not body:
        raise ValueError(f"document body is empty: {relative_path}")
    return Document(
        document_id=create_document_id(relative_path),
        source=relative_path,
        content_hash=create_content_hash(raw_text),
        title=title,
        version=version,
        date=document_date,
        text=body,
    )


def run_indexing(settings: Settings, embedding_service: EmbeddingService) -> list[Chunk]:
    """Execute the complete indexing pipeline and save its vector index."""
    settings.validate()
    raw_documents = load_raw_documents(settings.data_dir, settings.allowed_extensions)
    if not raw_documents:
        raise ValueError(f"no supported documents found in {settings.data_dir}")
    cleaned_texts = remove_repeated_lines(
        [text for _, text in raw_documents], threshold=1.0
    )
    chunks: list[Chunk] = []
    indexed_documents = 0

    for (relative_path, _), cleaned_text in zip(raw_documents, cleaned_texts):
        try:
            document = build_document(relative_path, cleaned_text, settings.required_metadata)
            document_chunks = create_chunks(document, settings.chunk_max_chars)
            batch_payload = [
                {"id": chunk.chunk_id, "source": chunk.source, "text": chunk.text}
                for chunk in document_chunks
            ]
            vectors = embedding_service.embed_batch(batch_payload) if batch_payload else []
            embedded_chunks = [
                Chunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    source=chunk.source,
                    title=chunk.title,
                    version=chunk.version,
                    date=chunk.date,
                    text=chunk.text,
                    embedding=vector
                )
                for chunk, vector in zip(document_chunks, vectors)
            ]
            chunks.extend(embedded_chunks)
            indexed_documents += 1
            LOGGER.info("Document indexed: source=%s chunks=%d", relative_path, len(embedded_chunks))
        except ValueError as error:
            LOGGER.warning("Document skipped: source=%s reason=%s", relative_path, error)

    if not chunks:
        raise ValueError("indexing completed without producing any chunks")
    embedding_service.flush_cache()
    save_index(chunks, settings.index_path)
    LOGGER.info(
        "Indexing completed: documents=%d chunks=%d embedding_calls=%d",
        indexed_documents, len(chunks), embedding_service.calls["embedding"],
    )
    return chunks
