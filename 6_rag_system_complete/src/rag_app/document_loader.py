"""Recursive discovery and UTF-8 loading of source documents."""

import logging
import unicodedata
from pathlib import Path

from rag_app.models import Document
from rag_app.text_processing import normalize_path

LOGGER = logging.getLogger(__name__)


def list_supported_files(
        root: Path,
        extensions: tuple[str, ...] = (".txt", ".md"),
) -> list[Path]:
    """List supported files recursively in deterministic order."""
    if not root.exists():
        raise ValueError(f"data directory does not exist: {root}")
    if not root.is_dir():
        raise ValueError(f"data path is not a directory: {root}")
    normalized_extensions = tuple(extension.lower() for extension in extensions)
    return sorted(
        path for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in normalized_extensions
    )


def read_utf8(path: Path) -> str:
    """Read a UTF-8 text file and expose decoding errors clearly."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"invalid UTF-8 encoding in file: {path}") from error
    except OSError as error:
        raise ValueError(f"cannot read file: {path}") from error


def load_raw_documents(
        root: Path,
        extensions: tuple[str, ...] = (".txt", ".md"),
) -> list[tuple[str, str]]:
    """Load supported documents as relative-path and text pairs."""
    loaded: list[tuple[str, str]] = []
    for path in list_supported_files(root, extensions):
        relative_path = path.relative_to(root).as_posix()
        text = unicodedata.normalize("NFC", read_utf8(path).strip())
        if not text:
            LOGGER.warning("Skipping empty document: %s", relative_path)
            continue
        loaded.append((normalize_path(relative_path), text))
    return loaded
