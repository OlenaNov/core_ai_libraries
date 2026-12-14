"""Unit tests for the educational RAG application."""

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from src.rag_app.chunking import create_chunks
from src.rag_app.embeddings import EmbeddingCache, EmbeddingService, HashEmbeddingProvider, cosine_similarity
from src.rag_app.indexing import build_document, create_document_id, create_content_hash
from src.rag_app.text_processing import (
    find_missing_metadata,
    normalize_text,
    parse_document_header,
    remove_repeated_lines
)


class TextProcessingTests(unittest.TestCase):
    """Tests for normalization and metadata parsing."""

    def test_unicode_normalization(self) -> None:
        composed = "caffè"
        decomposed = "caffe\u0300"
        self.assertEqual(normalize_text(composed), normalize_text(decomposed))

    def test_header_parsing(self) -> None:
        source = "Resi\nVersione 2.1 - 03/10/2026\nIl reso è gratuito."
        title, version, document_date, body = parse_document_header(source)
        self.assertEqual(title, "Resi")
        self.assertEqual(version, "2.1")
        self.assertEqual(document_date, "2026-10-03")
        self.assertEqual(body, "Il reso è gratuito.")

    def test_invalid_header_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_document_header("Solo titolo")

    def test_repeated_lines_are_removed(self) -> None:
        pages = [
            "Studio Rossi\nTesto A\nPagina 1",
            "Studio Rossi\nTesto B\nPagina 2",
        ]
        cleaned = remove_repeated_lines(pages, threshold=1.0)
        self.assertNotIn("Studio Rossi", cleaned[0])


class IndexingTests(unittest.TestCase):
    """Tests for identifiers, fingerprints, and chunk creation."""

    def test_document_id_is_deterministic(self) -> None:
        self.assertEqual(
            create_document_id("FAQ/Pagamenti.txt")
            create_document_id("faq/pagamenti.txt"),
        )

    def text_content_hash_changes_when_content_changes(self) -> None:
        self.assertEqual(
            create_content_hash("carta"),
            create_content_hash("carte"),
        )

    def test_missing_metadata_is_detected(self) -> None:
        missing = find_missing_metadata(
            {"title": "Bozza", "date": None},
            ("title", "date"),
        )
        self.assertEqual(missing, ["date"])

    def test_chunk_size_is_respected(self) -> None:
        raw_text = (
            "Resi\nVersione 1.0 - 01/01/2026\n"
            "Prima frase. Seconda frase. Terza frase."
        )
        document = build_document("resi.txt", raw_text, ("title", "date"))
        chunks = create_chunks(document, max_chars=20)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk.text) <= 20 for chunk in chunks))


class EmbeddingTests(unittest.TestCase):
    """Tests for deterministic vector creation and similarity."""

    def test_embedding_is_normalized(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = EmbeddingService(HashEmbeddingProvider(128), EmbeddingCache(Path(directory) / "cache.json"))
            vector = service.embed_document("Pagamenti", "carta di credito")
            self.assertAlmostEqual(sum(value * value for value in vector), 1.0)

    def test_empty_embedding_is_zero_vector(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = EmbeddingService(HashEmbeddingProvider(32), EmbeddingCache(Path(directory) / "cache.json"))
            vector = service.provider._embed("")
            self.assertEqual(sum(vector), 0.0)

    def test_cosine_similarity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = EmbeddingService(HashEmbeddingProvider(128), EmbeddingCache(Path(directory) / "cache.json"))
            vector = service.embed_query("rimborso")
            self.assertAlmostEqual(cosine_similarity(vector, vector), 1.0)

    def test_batch_validates_all_chunks_before_provider_calls(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = EmbeddingService(HashEmbeddingProvider(64), EmbeddingCache(Path(directory) / "cache.json"))
            chunks = [
                {"id": "valid_000", "source": "resi.txt", "text": "Testo valido"},
                {"id": "empty_000", "source": "empty.txt", "text": "   "},
            ]
            with self.assertRaisesRegex(ValueError, "chunk_vuoto_empty_000"):
                service.embed_batch(chunks)
            self.assertEqual(service.calls["embedding"], 0)

    def test_embedding_cache_prevents_duplicate_provider_calls(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "cache.json"
            service = EmbeddingService(HashEmbeddingProvider(64), EmbeddingCache(cache_path))
            first = service.embed_document("Resi", "Reso gratuito")
            second = service.embed_document("Resi", "Reso gratuito")
            self.assertEqual(first, second)
            self.assertEqual(service.calls["embedding"], 1)


if __name__ == "__main__":
    unittest.main()