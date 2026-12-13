"""Command-line interface for theRAG application."""

import argparse
import logging
import os
from pathlib import Path

from rag_app.config import Settings
from rag_app.logging_config import configure_logging
from rag_app.pipeline import RAGApplication

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(description="Educational offline RAG application")
    subparsers = parser.add_subparsers(dest="command", required=True)
    index_parser = subparsers.add_parser("index", help="Build the document index")
    index_parser.add_argument("--data-dir", type=Path, default=Path("data"))
    index_parser.add_argument("--index-path", type=Path, default=Path("storage/index.json"))
    index_parser.add_argument("--cache-path", type=Path, default=Path("storage/embedding_cache.json"))
    index_parser.add_argument("--embedding-provider", choices=("hash", "gemini"), default="hash")
    index_parser.add_argument("--embedding-dimension", type=int, default=768)

    query_parser = subparsers.add_parser("query", help="Ask a question")
    query_parser.add_argument("question", type=str)
    query_parser.add_argument("--index-path", type=Path, default=Path("storage/index.json"))
    query_parser.add_argument("--cache-path", type=Path, default=Path("storage/embedding_cache.json"))
    query_parser.add_argument("--embedding-provider", choices=("hash", "gemini"), default="hash")
    query_parser.add_argument("--embedding-dimension", type=int, default=768)
    query_parser.add_argument("--top-k", type=int, default=3)
    return parser


def main() -> int:
    """Run the requested CLI operation and return a process status code."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    configure_logging()
    arguments = build_parser().parse_args()
    settings = Settings(
        data_dir=getattr(arguments, "data_dir", Path("data")),
        index_path=arguments.index_path,
        cache_path=arguments.cache_path,
        embedding_provider=arguments.embedding_provider,
        embedding_dimension=arguments.embedding_dimension,
        default_top_k=getattr(arguments, "top_k", 3),
    )
    try:
        application = RAGApplication(settings)
        if arguments.command == "index":
            chunk_count = application.index()
            print(f"Indicizzazione completata. Chunk creati: {chunk_count}")
            print(f"Indice salvato in: {settings.index_path}")
            print(f"Chiamate embedding non servite dalla cache: {application.embedding_service.calls['embedding']}")
            return 0
        answer, results = application.ask(arguments.question, top_k=arguments.top_k)
        print("\nRISPOSTA\n")
        print(answer)
        print(f"\nFONTI RECUPERATE\n")
        for result in results:
            print(f"{result.chunk.source} | {result.chunk.chunk_id} | score={result.score:.3f}")
        print(f"\nChiamate embedding non servite dalla cache: {application.embedding_service.calls['embedding']}")
        return 0
    except (ValueError, RuntimeError) as error:
        LOGGER.error("Application error: %s", error)
        print(f"Errore: {error}")
        return 1


if __name__ == "__main":
    raise SystemExit(main())
