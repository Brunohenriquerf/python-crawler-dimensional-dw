# Python Web Crawler → Dimensional Data Warehouse (DuckDB & Snowflake-Ready)

[![CI](https://github.com/Brunohenriquerf/python-crawler-dimensional-dw/actions/workflows/ci.yml/badge.svg)](https://github.com/Brunohenriquerf/python-crawler-dimensional-dw/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-1.1-FFF000?logo=duckdb&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)

Production-structured **Python data collection & dimensional modeling pipeline** that crawls a paginated e-commerce catalog ([Books to Scrape](https://books.toscrape.com/)), validates every record with **Pydantic**, and loads an idempotent **Star Schema** in **DuckDB** (with **Snowflake-compatible SQL DDL** and BI-ready analytical views).

---

## Architecture

```mermaid
flowchart LR
    WEB["Target Catalog<br/>books.toscrape.com"] -->|"HTTP Session<br/>Exponential Backoff & Rate Limit"| CRAWL["Python Crawler<br/>BeautifulSoup4 + JSON Logs"]
    CRAWL -->|"Schema Validation<br/>Type Coercion"| VAL["Pydantic Contract<br/>BookRecord"]
    VAL -->|"Idempotent Daily<br/>Snapshot Upsert"| DW["DuckDB Star Schema<br/>dim_book, dim_category<br/>dim_date, fact_book_snapshot"]
    DW --> VIEWS["BI-Ready SQL Views<br/>Snowflake-Compatible"]
    DW -->|"Export Parquet"| BI["Power BI / Snowflake<br/>COPY INTO"]
```

---

## Key Engineering Highlights

- **Resilient Scraping:** Exponential-backoff retries (`urllib3.Retry`) for HTTP `429/5xx`, configurable polite delay, and graceful pagination handling.
- **Observability:** Structured JSON logging (`timestamp`, `level`, `logger`, `message`) ready for log aggregators (Datadog, Azure Monitor, CloudWatch).
- **Data Contracts:** `Pydantic v2` enforces schema validation (price > 0, rating in `1..5`, normalized category & deterministic `book_key`) before touching the warehouse.
- **Dimensional Modeling (Star Schema):** Separates `dim_book`, `dim_category`, `dim_date`, and `fact_book_snapshot` with idempotent snapshot reloads per `snapshot_date`.
- **BI & Cloud Ready:** Ships with analytical SQL views (`vw_category_pricing_kpis`, `vw_top_rated_value_books`) and Parquet exports ready for **Power BI** or **Snowflake `COPY INTO`**.
- **Containerized:** Includes `Dockerfile`, `docker-compose.yml`, `pytest` suite, and GitHub Actions CI.

---

## Project Structure

```text
python-crawler-dimensional-dw/
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── sql/
│   ├── ddl_star_schema.sql              # Star Schema DDL (DuckDB & Snowflake-compatible)
│   └── analytics_views.sql              # BI-ready KPI views
├── src/
│   ├── logging_utils.py                 # Structured JSON logger
│   ├── models.py                        # Pydantic BookRecord data contract
│   ├── pipeline.py                      # End-to-end CLI orchestrator
│   ├── crawler/
│   │   └── book_crawler.py              # Retry-enabled paginated HTML crawler
│   └── warehouse/
│       └── duckdb_loader.py             # Idempotent Star Schema loader & Parquet exporter
└── tests/
    └── test_crawler_and_warehouse.py    # Parsing, validation & DuckDB Star Schema tests
```

---

## Quick Start

### Local Execution
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Crawl 3 pages, load DuckDB Star Schema, and export BI Parquet files
python -m src.pipeline --max-pages 3 --export-parquet
```

### Docker Compose
```bash
docker compose up --build
```

### Run Tests
```bash
pytest -v
```
