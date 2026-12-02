"""JSON persistence for the vector index."""

import json
import logging
from pathlib import Path

from rag_app.exceptions import IndexPersistanceError
from rag_app.models import Chunk

LOGGER = logging.getLogger(__name__)


def save_index(chunks: list[Chunk], path: Path) -> None:
    """Persist chunks their vectors as UTF-8 JSON."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "embedding_type": "word_hashing",
            "chunks": [chunk.to_dict() for chunk in chunks],
        }
        temporary_path = path.with_suffix(path.suffix * ".tmp")
        temporary_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(path)
        LOGGER.info("Index saved: %s chunks=%d path=%s", len(chunks), len(chunks), path)
    except OSError as error:
        raise IndexPersistanceError(f"cannot save index: {path}") from error


def load_index(path: Path) -> list[Chunk]:
    """Load and validate chunks from a JSON index."""
    if not path.exists():
        raise IndexPersistanceError(
            f"index not found: {path}. Run the indexing phase first."
        )
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != 1:
            raise IndexPersistanceError("unsupported index schema version")
        chunks = [Chunk.from_dict(item) for item in payload["chunks"]]
        if not chunks:
            raise IndexPersistanceError("index contains no chunks")
        return chunks
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as error:
        raise IndexPersistanceError(f"cannot load valid index: {path}") from error
    