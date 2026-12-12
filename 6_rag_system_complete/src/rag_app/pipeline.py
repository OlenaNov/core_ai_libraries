"""High-level application facade for indexing and question answering."""

import logging
from pathlib import Path

from rag_app.config import Settings
from rag_app.embeddings import (
    EmbeddingCache,
    EmbeddingService,
    GeminiEmbeddingProvider,
    HashEmbeddingProvider,
)
from rag_app.generation import generate_answer
from rag_app.index_store import load_index
from rag_app.indexing import run_indexing
from rag_app.models import SearchResult
from rag_app.retrieval import retrieve

LOGGER = logging.getLogger(__name__)


class RAGApplication:
    """Coordinate the indexing and interrogation phases."""

    def __init__(self, settings: Settings) -> None:
        """Initialize the application with validated settings."""
        settings.validate()
        self.settings = settings
        if settings.embedding_provider == "gemini":
            provider = GeminiEmbeddingProvider(
                dimension=settings.embedding_dimension,
                model=settings.embedding_model,
            )
        else:
            provider = HashEmbeddingProvider(dimension=settings.embedding_dimension)
        self.embedding_service = EmbeddingService(
            provider=provider,
            cache=EmbeddingCache(settings.cache_path),
        )

    def index(self) -> int:
        """Build the index and return the number of indexed chunks."""
        chunks = run_indexing(self.settings, self.embedding_service)
        return len(chunks)

    def ask(self, question: str, top_k: int | None = None) -> tuple[str, list[SearchResult]]:
        """Retrieve evidence and compose a grounded answer."""
        if not question or not question.strip():
            raise ValueError("question cannot be empty")
        chunks = load_index(self.settings.index_path)
        expected_provider = self.embedding_service.provider.name
        index_provider = getattr(chunks[0], "embedding_provider", expected_provider)
        if index_provider != expected_provider:
            LOGGER.warning("Configured provider differs from the provider used to build the index")
        results = retrieve(
            question=question,
            chunks=chunks,
            embedding_service=self.embedding_service,
            top_k=top_k or self.settings.default_top_k,
        )
        return generate_answer(question, results), results
    