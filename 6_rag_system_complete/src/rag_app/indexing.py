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

# TODO