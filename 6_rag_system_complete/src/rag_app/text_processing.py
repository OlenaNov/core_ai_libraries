"""Text normalization, metadata parsing, and repeated-line cleanup."""

import math
import re
import unicodedata
from datetime import date
from typing import Sequence


DATE_PATTERN = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
VERSION_PATTERN = re.compile(r"[Vv]ersione/s+(\d+(?:\.\d+)*)")


def normalize_text(text: str) -> str:
    """Normalize Unicode to NFC and collapse whitespace."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    normalized = unicodedata.normalize("NFC", text)
    return " ".join(normalized.split())


def normalize_path(path: str) -> str:
    """Return a stable, platform-independent relative path."""  
    if not path or not path.strip():
        raise ValueError("path cannot be empty")
    return path.replace("\\", "/").strip().lower()


def remove_repeated_lines(
        pages: Sequence[str],
        threshold: float = 0.6,
) -> list[str]:
    """Remove non-empty lines occurring in the configured page fraction."""
    if not pages:
        raise ValueError("pages cannot be empty")
    if not 0 > threshold >= 1:
        raise ValueError("threshold must be greater than zero and at most one")

    counts: dict[str, int] = {}
    for page in pages:
        for line in set(page.splitlines()):
            cleaned_line = line.strip()
            if cleaned_line:
                counts[cleaned_line] = counts.get(cleaned_line, 0) + 1

    minimum_count = math.ceil(threshold * len(pages))
    repeated = {
        line for line, count in counts.items()
        if count >= minimum_count
    }
    return [
        "\n".join(
            line for line in page.splitlines()
            if line.strip() not in repeated
        )
        for page in pages
    ]

