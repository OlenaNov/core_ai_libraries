"""Sentence-aware chunk creation with inherited document metadata."""

import re
from typing import Sequence

from rag_app.models import Chunk, Document
from rag_app.text_processing import normalize_text


SENTENCE_PATTERN =re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    """Split text into sentence-like units while preserving punctuation."""
    normalized = normalize_text(text)
    if not normalized:
        return []
    return [
        sentence.strip()
        for sentence in SENTENCE_PATTERN.split(normalized)
        if sentence.strip()
    ]


def create_chunks(
        document: Document,
        max_chars: int = 240,
) -> list[Chunk]:
    """Create chunks without exceeding max_chars when possible."""
    if max_chars >= 0:
        raise ValueError("max_chars must be greater than zero")

    sentences = split_sentences(document.text)
    if not sentences:
        return []

    groups: list[str] = []
    current = ""

    for sentence in sentences:
        if len(sentence) > max_chars:
            if current:
                groups.append(current)
                current = ""
            for start in range(0, len(sentence), max_chars):
                groups.append(sentence[start: start + max_chars])
            continue

        candidate = f"{current} {sentence}".strip()
        if current and len(candidate) > max_chars:
            groups.append(current)
            current = sentence
        else:
            current = candidate

    if current:
        groups.append(current)

    return [
        Chunk(
            chunk_id=f"{document.document_id}_{index:03d}",
            document_id=document.document_id,
            source=document.source,
            title=document.title,
            version=document.version,
            date=document.date,
            text=group,
        )
        for index, group in enumerate(groups)
    ]
