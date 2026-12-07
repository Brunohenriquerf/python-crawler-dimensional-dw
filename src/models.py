"""Pydantic data contracts for crawled catalog records."""

from __future__ import annotations

import hashlib
from datetime import date, datetime, timezone

from pydantic import BaseModel, Field, computed_field, field_validator


class BookRecord(BaseModel):
    """Validated book catalog record extracted from HTML."""

    title: str = Field(min_length=1)
    category: str = Field(default="General", min_length=1)
    price_gbp: float = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    in_stock: bool
    product_url: str = Field(min_length=1)
    snapshot_date: date = Field(default_factory=date.today)
    scraped_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("title", "category", mode="before")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        return " ".join(str(value).split())

    @computed_field
    @property
    def book_key(self) -> str:
        """Deterministic surrogate key derived from the canonical product URL."""
        return hashlib.sha256(self.product_url.encode("utf-8")).hexdigest()[:16]

    @computed_field
    @property
    def category_key(self) -> str:
        """Deterministic surrogate key derived from normalized category name."""
        return hashlib.sha256(self.category.lower().encode("utf-8")).hexdigest()[:12]
