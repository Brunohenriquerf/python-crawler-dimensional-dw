-- Dimensional Star Schema DDL (DuckDB & Snowflake-compatible ANSI SQL)

CREATE TABLE IF NOT EXISTS dim_category (
    category_key VARCHAR PRIMARY KEY,
    category_name VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_book (
    book_key VARCHAR PRIMARY KEY,
    title VARCHAR NOT NULL,
    product_url VARCHAR NOT NULL,
    category_key VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_book_snapshot (
    snapshot_date DATE NOT NULL,
    date_key INTEGER NOT NULL,
    book_key VARCHAR NOT NULL,
    category_key VARCHAR NOT NULL,
    price_gbp DOUBLE NOT NULL,
    rating INTEGER NOT NULL,
    in_stock BOOLEAN NOT NULL,
    scraped_at_utc TIMESTAMP NOT NULL,
    PRIMARY KEY (snapshot_date, book_key)
);
