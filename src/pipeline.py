"""CLI orchestrator for Python Crawler -> DuckDB Dimensional Warehouse."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.crawler.book_crawler import crawl_catalog
from src.logging_utils import configure_logging
from src.warehouse.duckdb_loader import load_records_to_star_schema


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Python Crawler + DuckDB Dimensional DW pipeline")
    parser.add_argument("--max-pages", type=int, default=3, help="Number of catalog pages to crawl")
    parser.add_argument("--delay", type=float, default=0.4, help="Delay between requests in seconds")
    parser.add_argument("--db-path", type=Path, default=Path("data/warehouse.duckdb"), help="DuckDB file path")
    parser.add_argument("--export-parquet", action="store_true", help="Export Star Schema tables to Parquet")
    return parser.parse_args()


def main() -> None:
    configure_logging()
    args = parse_args()

    records = crawl_catalog(max_pages=args.max_pages, delay_seconds=args.delay)
    parquet_dir = Path("data/mart") if args.export_parquet else None
    load_records_to_star_schema(records=records, db_path=args.db_path, export_parquet_dir=parquet_dir)


if __name__ == "__main__":
    main()
