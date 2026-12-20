"""Create a credential-free Olist-shaped source with hand-checkable totals."""

import csv
from datetime import date, timedelta
from pathlib import Path

from ingestion.sources import FILES, HEADERS


def write_fixture(source: Path, start: date, days: int) -> None:
    """Write ten delivered orders per day, each with BRL 10 in merchandise."""
    source.mkdir(parents=True, exist_ok=False)
    tables: dict[str, list[tuple[object, ...]]] = {
        "geolocation": [("01234", "-1.25", "-2.25", "Example", "SP")],
        "products": [("p", "livros", 5, 20, 1, 100, 10, 10, 10)],
        "sellers": [("s", "01234", "Example", "SP")],
        "product_category_name_translation": [("livros", "books")],
        "customers": [],
        "orders": [],
        "order_items": [],
        "order_payments": [],
        "order_reviews": [],
    }
    for offset in range(days):
        day = start + timedelta(days=offset)
        stamp = f"{day} 00:15:00"
        for i in range(10):
            key = f"{day}-{i}"
            tables["customers"].append((key, key, "01234", "Example", "SP"))
            tables["orders"].append(
                (key, key, "delivered", stamp, stamp, stamp, f"{day} 10:00:00", f"{day} 12:00:00")
            )
            tables["order_items"].append((key, 1, "p", "s", stamp, "10.00", "3.00"))
            tables["order_payments"].append((key, 1, "credit_card", 1, "13.00"))
            tables["order_reviews"].append((key, key, 4, "OK", "Example", stamp, stamp))
    for table, rows in tables.items():
        with (source / FILES[table]).open("w", encoding="utf8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADERS[table])
            writer.writerows(rows)
