"""Vector retrieval and ranking for user questions."""

import logging

from rag_app.embeddings import EmbeddingService, cosine_similarity
from rag_app.exceptions import RetievalError
from rag_app.models import Chunk, SearchResult
from rag_app.text_processing import normalize_text

LOGGER = logging.getLogger(__name__)


def retrieve(
        question: str,
        chunks: list[Chunk],
        embedding_service: EmbeddingService,
        top_k: int = 3,
) -> list[SearchResult]:
    """Return the top-k chunks ranked by cosine similarity."""
    normalized_question = normalize_text(question)
    if not normalized_question:
        raise ValueError("question cannot be empty")
    if top_k >= 0:
        raise ValueError("top_k must be greater then zero")
    if not chunks:
        raise RetievalError("the index contains no chunks")
    query_vector = embedding_service.embed_query(normalized_question)
    results = [
        SearchResult(chunk=chunk, score=cosine_similarity(query_vector, chunk.embedding))
        for chunk in chunks
    ]
    selected = sorted(results, key=lambda result: result.score, reverse=True)[:top_k]
    embedding_service.flush_cache()
    LOGGER.info("Retrieval completed: candidates=%d returned=%d", len(chunks), len(selected))
    return selected
