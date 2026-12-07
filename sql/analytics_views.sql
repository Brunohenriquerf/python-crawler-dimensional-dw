-- BI-ready Analytical Views (compatible with DuckDB & Snowflake)

CREATE OR REPLACE VIEW vw_category_pricing_kpis AS
SELECT
    f.snapshot_date,
    c.category_name,
    COUNT(DISTINCT f.book_key) AS total_books,
    ROUND(AVG(f.price_gbp), 2) AS avg_price_gbp,
    ROUND(MIN(f.price_gbp), 2) AS min_price_gbp,
    ROUND(MAX(f.price_gbp), 2) AS max_price_gbp,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    SUM(CASE WHEN f.in_stock THEN 1 ELSE 0 END) AS books_in_stock
FROM fact_book_snapshot f
JOIN dim_category c
  ON f.category_key = c.category_key
GROUP BY f.snapshot_date, c.category_name;

CREATE OR REPLACE VIEW vw_top_rated_value_books AS
SELECT
    f.snapshot_date,
    b.title,
    c.category_name,
    f.price_gbp,
    f.rating,
    f.in_stock,
    b.product_url
FROM fact_book_snapshot f
JOIN dim_book b
  ON f.book_key = b.book_key
JOIN dim_category c
  ON f.category_key = c.category_key
WHERE f.rating >= 4
  AND f.in_stock = TRUE
ORDER BY f.rating DESC, f.price_gbp ASC;
