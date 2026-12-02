"""Vector retrieval and ranking for user questions."""

import logging

from rag_app.embeddings import EmbeddingService, cosine_similarity
from rag_app.exceptions import RetievalError
from rag_app.models import Chunk, SearchResult
from rag_app.text_procesing import normalize_text

LOGGER = logging.getLogger(__name__)

# TODO