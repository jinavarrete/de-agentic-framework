"""Invented, deterministic records covering all nine Olist file layouts."""

import csv
from datetime import date
from pathlib import Path

from ingestion.sources import FILES, HEADERS


def write_day(folder: Path, day: date, price: int = 10) -> None:
    """Create one delivered order with two items and two reviews, plus a cancellation."""
    folder.mkdir(parents=True, exist_ok=True)
    stamp = f"{day} 00:15:00"
    a, b = f"{day}-a", f"{day}-b"
    data: dict[str, list[tuple[object, ...]]] = {
        "customers": [(a, a, "01234", "Example", "SP"), (b, b, "01234", "Example", "SP")],
        "geolocation": [("01234", "-1.25", "-2.25", "Example", "SP")],
        "orders": [
            (a, a, "delivered", stamp, stamp, stamp, f"{day} 10:00:00", stamp),
            (b, b, "canceled", stamp, stamp, "", "", ""),
        ],
        "order_items": [
            (a, 1, "p", "s", stamp, price, 3),
            (a, 2, "p", "s", stamp, 20, 2),
            (b, 1, "p", "s", stamp, 90, 5),
        ],
        "order_payments": [(a, 1, "credit_card", 1, price + 25)],
        "order_reviews": [
            (a + "-1", a, 3, "OK", "Example", stamp, stamp),
            (a + "-2", a, 5, "Great", "Example", stamp, stamp),
        ],
        "products": [("p", "livros", 5, 20, 1, 100, 10, 10, 10)],
        "sellers": [("s", "01234", "Example", "SP")],
        "product_category_name_translation": [("livros", "books")],
    }
    for name, records in data.items():
        with (folder / FILES[name]).open("w", encoding="utf8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADERS[name])
            writer.writerows(records)
