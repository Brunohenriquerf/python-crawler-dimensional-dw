"""Resilient paginated Python crawler with exponential-backoff retries."""

from __future__ import annotations

import logging
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.models import BookRecord

logger = logging.getLogger(__name__)

BASE_URL = "https://books.toscrape.com/"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def create_retry_session(max_retries: int = 4, backoff_factor: float = 1.5) -> requests.Session:
    """Create a requests Session with exponential backoff for transient HTTP errors."""
    retry = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "BrunoDataEngineeringCrawler/1.0"})
    return session


def parse_price_gbp(raw_price: str) -> float:
    """Extract numeric float price from currency-formatted strings like '£51.77'."""
    match = re.search(r"(\d+(?:\.\d+)?)", raw_price)
    if not match:
        raise ValueError(f"Unable to parse price from: {raw_price!r}")
    return float(match.group(1))


def parse_catalog_page(html: str, page_url: str, default_category: str = "Catalog") -> tuple[list[BookRecord], str | None]:
    """Parse book cards and next-page link from a single catalog HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[BookRecord] = []

    for card in soup.select("article.product_pod"):
        anchor = card.select_one("h3 a")
        price_el = card.select_one("p.price_color")
        stock_el = card.select_one("p.instock.availability")
        rating_el = card.select_one("p.star-rating")

        if not (anchor and price_el and rating_el):
            continue

        title = anchor.get("title") or anchor.get_text(strip=True)
        href = anchor.get("href", "")
        product_url = urljoin(page_url, href)
        price_gbp = parse_price_gbp(price_el.get_text(strip=True))
        in_stock = "in stock" in (stock_el.get_text(strip=True).lower() if stock_el else "")

        rating_classes = rating_el.get("class", [])
        rating_word = next((cls for cls in rating_classes if cls in RATING_MAP), "One")
        rating = RATING_MAP[rating_word]

        records.append(
            BookRecord(
                title=title,
                category=default_category,
                price_gbp=price_gbp,
                rating=rating,
                in_stock=in_stock,
                product_url=product_url,
            )
        )

    next_anchor = soup.select_one("li.next a")
    next_url = urljoin(page_url, next_anchor["href"]) if next_anchor and next_anchor.get("href") else None
    return records, next_url


def crawl_catalog(
    max_pages: int = 3,
    delay_seconds: float = 0.5,
    timeout_seconds: int = 15,
) -> list[BookRecord]:
    """Crawl up to `max_pages` of the catalog with rate limiting and retry protection."""
    session = create_retry_session()
    current_url: str | None = urljoin(BASE_URL, "catalogue/page-1.html")
    collected: list[BookRecord] = []

    for page_num in range(1, max_pages + 1):
        if not current_url:
            break
        logger.info("Crawling page %d: %s", page_num, current_url)
        response = session.get(current_url, timeout=timeout_seconds)
        response.raise_for_status()

        page_records, next_url = parse_catalog_page(response.text, current_url)
        collected.extend(page_records)
        logger.info("Extracted %d validated records from page %d", len(page_records), page_num)

        current_url = next_url
        if current_url and page_num < max_pages and delay_seconds > 0:
            time.sleep(delay_seconds)

    logger.info("Crawl finished. Total records collected: %d", len(collected))
    return collected
