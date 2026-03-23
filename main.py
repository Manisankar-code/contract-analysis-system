#!/usr/bin/env python
"""
Contract Analysis System - CLI Entry Point
Provides command-line interface for running different components.
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.config import create_required_dirs, APIConfig
from src.utils.logger import setup_logger
from src.pipeline.contract_pipeline import create_pipeline

logger = setup_logger(__name__)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Contract Analysis System - Extract information from legal contracts"
    )
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # ── analyze ──────────────────────────────────────────────────────────────
    analyze_parser = subparsers.add_parser("analyze", help="Analyse a contract document")
    analyze_parser.add_argument("file", type=str, help="Path to contract file")
    analyze_parser.add_argument("--output", "-o", type=str, help="Output JSON file path")
    analyze_parser.add_argument("--ocr", action="store_true", help="Use OCR for PDFs")
    analyze_parser.add_argument(
        "--entity-threshold", type=float, default=0.5,
        help="Entity confidence threshold (0-1)"
    )
    analyze_parser.add_argument(
        "--clause-threshold", type=float, default=0.3,
        help="Clause confidence threshold (0-1)"
    )

    # ── api ───────────────────────────────────────────────────────────────────
    api_parser = subparsers.add_parser("api", help="Start FastAPI server")
    api_parser.add_argument("--host", type=str, default="0.0.0.0")
    api_parser.add_argument("--port", type=int, default=8000)
    api_parser.add_argument("--workers", type=int, default=4)

    # ── ui ────────────────────────────────────────────────────────────────────
    subparsers.add_parser("ui", help="Start Streamlit web interface")

    # ── example ───────────────────────────────────────────────────────────────
    subparsers.add_parser("example", help="Run example analysis on sample contracts")

    # ── setup ─────────────────────────────────────────────────────────────────
    subparsers.add_parser("setup", help="Setup project directories")

    args = parser.parse_args()

    if args.command == "analyze":
        analyze_contract(args)
    elif args.command == "api":
        run_api_server(args)
    elif args.command == "ui":
        run_ui(args)
    elif args.command == "example":
        run_examples()
    elif args.command == "setup":
        setup_project()
    else:
        parser.print_help()
        sys.exit(1)


def analyze_contract(args):
    """Analyse a single contract document."""
    import json

    file_path = Path(args.file)
    if not file_path.exists():
        logger.error(f"File not found: {file_path}")
        sys.exit(1)

    logger.info(f"Analysing contract: {file_path}")
    pipeline = create_pipeline()
    result = pipeline.analyze_document(file_path, enhance_with_ocr=args.ocr)

    print("\n" + "=" * 60)
    print("ANALYSIS RESULTS")
    print("=" * 60)
    print(f"\nDocument ID : {result.document_id}")
    print(f"Text length : {len(result.text):,} characters")

    print(f"\n ENTITIES EXTRACTED: {len(result.entities)}")
    print("-" * 60)
    for entity in result.entities:
        if entity.confidence >= args.entity_threshold:
            print(
                f"  {entity.entity_type.value:20} | "
                f"{entity.text:35} | "
                f"{entity.confidence:.2%}"
            )

    print(f"\n CLAUSES CLASSIFIED: {len(result.clauses)}")
    print("-" * 60)
    for clause in result.clauses:
        if clause.confidence >= args.clause_threshold:
            preview = clause.text[:40] + "..." if len(clause.text) > 40 else clause.text
            print(
                f"  {clause.clause_type.value:20} | "
                f"{preview:42} | "
                f"{clause.confidence:.2%}"
            )

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            json.dump(result.to_dict(), fh, indent=2, default=str)
        logger.info(f"Results saved to {output_path}")
        print(f"\nResults saved to: {args.output}")

    print("\n" + "=" * 60)


def run_api_server(args):
    """Run FastAPI server."""
    logger.info(f"Starting API server on {args.host}:{args.port}")
    from src.api.main import run_api
    run_api(APIConfig(host=args.host, port=args.port, workers=args.workers))


def run_ui(args):
    """Launch Streamlit UI."""
    import subprocess
    logger.info("Starting Streamlit UI at http://localhost:8501")
    subprocess.run(
        ["streamlit", "run", str(project_root / "app" / "streamlit_app.py")]
    )


def run_examples():
    """Run analysis on sample contracts."""
    import json
    from src.config import RAW_DATA_DIR

    logger.info("Running examples on sample contracts…")
    contract_files = list(RAW_DATA_DIR.glob("*.txt"))

    if not contract_files:
        logger.warning(f"No contracts found in {RAW_DATA_DIR}")
        return

    pipeline = create_pipeline()

    for contract_file in contract_files:
        print(f"\n{'=' * 60}")
        print(f"Analysing: {contract_file.name}")
        print("=" * 60)

        result = pipeline.analyze_document(contract_file)

        print(f"\nEntities found: {len(result.entities)}")
        for entity in result.entities[:5]:
            print(f"  - {entity.entity_type.value}: {entity.text} ({entity.confidence:.2%})")

        print(f"\nClauses found: {len(result.clauses)}")
        for clause in result.clauses[:5]:
            preview = clause.text[:50] + "..." if len(clause.text) > 50 else clause.text
            print(f"  - {clause.clause_type.value}: {preview} ({clause.confidence:.2%})")


def setup_project():
    """Setup project directories."""
    logger.info("Setting up project…")
    create_required_dirs()
    logger.info("Directories created successfully.")
    print("\nProject setup complete!")
    print("Next steps:")
    print("  1. Run UI:      python main.py ui")
    print("  2. Run API:     python main.py api")
    print("  3. Run example: python main.py example")
    print("  4. Analyse doc: python main.py analyze path/to/contract.pdf")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Shutdown requested by user.")
        sys.exit(0)
    except Exception as exc:
        logger.error(f"Fatal error: {exc}", exc_info=True)
        sys.exit(1)