"""Tests for HTML parsing, Pydantic validation, and idempotent DuckDB Star Schema loads."""

from pathlib import Path

import duckdb

from src.crawler.book_crawler import parse_catalog_page, parse_price_gbp
from src.warehouse.duckdb_loader import load_records_to_star_schema

SAMPLE_HTML = """
<html><body>
  <article class="product_pod">
    <p class="star-rating Four"></p>
    <h3><a href="a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
    <p class="price_color">£51.77</p>
    <p class="instock availability">In stock</p>
  </article>
  <article class="product_pod">
    <p class="star-rating Five"></p>
    <h3><a href="tipping-the-velvet_999/index.html" title="Tipping the Velvet">Tipping the Velvet</a></h3>
    <p class="price_color">£53.74</p>
    <p class="instock availability">In stock</p>
  </article>
  <li class="next"><a href="page-2.html">next</a></li>
</body></html>
"""


def test_parse_price_gbp() -> None:
    assert parse_price_gbp("£51.77") == 51.77


def test_parse_catalog_page_and_idempotent_duckdb_load(tmp_path: Path) -> None:
    records, next_url = parse_catalog_page(
        SAMPLE_HTML,
        page_url="https://books.toscrape.com/catalogue/page-1.html",
        default_category="Poetry",
    )
    assert len(records) == 2
    assert next_url == "https://books.toscrape.com/catalogue/page-2.html"
    assert records[0].rating == 4
    assert records[1].rating == 5

    db_path = tmp_path / "test_dw.duckdb"
    parquet_dir = tmp_path / "mart"

    first_counts = load_records_to_star_schema(records, db_path=db_path, export_parquet_dir=parquet_dir)
    # Re-running the same batch must be idempotent (no duplicate fact rows)
    second_counts = load_records_to_star_schema(records, db_path=db_path)

    assert first_counts == second_counts
    assert first_counts["fact_book_snapshot"] == 2
    assert first_counts["dim_book"] == 2
    assert (parquet_dir / "fact_book_snapshot.parquet").exists()

    conn = duckdb.connect(str(db_path))
    kpi_row = conn.execute("SELECT total_books, avg_rating FROM vw_category_pricing_kpis").fetchone()
    conn.close()
    assert kpi_row == (2, 4.5)
