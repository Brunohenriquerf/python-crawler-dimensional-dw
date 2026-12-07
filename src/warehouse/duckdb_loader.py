"""Idempotent DuckDB Star Schema loader and BI Parquet exporter."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Sequence

import duckdb

from src.models import BookRecord

logger = logging.getLogger(__name__)

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def initialize_warehouse(conn: duckdb.DuckDBPyConnection) -> None:
    """Create dimensional tables and analytical views from SQL files."""
    conn.execute((SQL_DIR / "ddl_star_schema.sql").read_text(encoding="utf-8"))
    conn.execute((SQL_DIR / "analytics_views.sql").read_text(encoding="utf-8"))


def load_records_to_star_schema(
    records: Sequence[BookRecord],
    db_path: Path,
    export_parquet_dir: Path | None = None,
) -> dict[str, int]:
    """Load validated BookRecords idempotently into DuckDB Star Schema."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path))
    try:
        initialize_warehouse(conn)

        if not records:
            logger.warning("No records provided to load into DuckDB.")
            return {"dim_category": 0, "dim_book": 0, "dim_date": 0, "fact_book_snapshot": 0}

        # Deduplicate within batch by (snapshot_date, book_key)
        deduped = {(r.snapshot_date, r.book_key): r for r in records}
        clean_rows = list(deduped.values())

        # Upsert dim_category
        categories = {(r.category_key, r.category) for r in clean_rows}
        conn.executemany(
            """
            INSERT INTO dim_category (category_key, category_name)
            VALUES (?, ?)
            ON CONFLICT (category_key) DO UPDATE SET category_name = EXCLUDED.category_name
            """,
            list(categories),
        )

        # Upsert dim_book
        books = {(r.book_key, r.title, r.product_url, r.category_key) for r in clean_rows}
        conn.executemany(
            """
            INSERT INTO dim_book (book_key, title, product_url, category_key)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (book_key) DO UPDATE SET
                title = EXCLUDED.title,
                product_url = EXCLUDED.product_url,
                category_key = EXCLUDED.category_key
            """,
            list(books),
        )

        # Upsert dim_date
        dates = {r.snapshot_date for r in clean_rows}
        date_rows = [
            (
                int(dt.strftime("%Y%m%d")),
                dt,
                dt.year,
                (dt.month - 1) // 3 + 1,
                dt.month,
                dt.isoweekday(),
            )
            for dt in dates
        ]
        conn.executemany(
            """
            INSERT INTO dim_date (date_key, full_date, year, quarter, month, day_of_week)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (date_key) DO NOTHING
            """,
            date_rows,
        )

        # Idempotent snapshot upsert into fact_book_snapshot
        fact_rows = [
            (
                r.snapshot_date,
                int(r.snapshot_date.strftime("%Y%m%d")),
                r.book_key,
                r.category_key,
                r.price_gbp,
                r.rating,
                r.in_stock,
                r.scraped_at_utc.replace(tzinfo=None),
            )
            for r in clean_rows
        ]
        conn.executemany(
            """
            INSERT INTO fact_book_snapshot (
                snapshot_date, date_key, book_key, category_key,
                price_gbp, rating, in_stock, scraped_at_utc
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (snapshot_date, book_key) DO UPDATE SET
                price_gbp = EXCLUDED.price_gbp,
                rating = EXCLUDED.rating,
                in_stock = EXCLUDED.in_stock,
                scraped_at_utc = EXCLUDED.scraped_at_utc
            """,
            fact_rows,
        )

        counts = {
            table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("dim_category", "dim_book", "dim_date", "fact_book_snapshot")
        }

        if export_parquet_dir is not None:
            export_parquet_dir.mkdir(parents=True, exist_ok=True)
            for table in ("dim_category", "dim_book", "dim_date", "fact_book_snapshot"):
                out_file = export_parquet_dir / f"{table}.parquet"
                conn.execute(f"COPY {table} TO '{out_file.as_posix()}' (FORMAT PARQUET)")
            logger.info("Exported Star Schema tables as Parquet to %s", export_parquet_dir)

        logger.info("Warehouse load complete: %s", counts)
        return counts
    finally:
        conn.close()
