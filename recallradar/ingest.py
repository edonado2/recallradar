"""Paginate the openFDA food enforcement API into SQLite."""

import argparse
import time
from pathlib import Path

import httpx

from .allergens import detect
from .db import save_recall

API = "https://api.fda.gov/food/enforcement.json"
PAGE_SIZE = 1000
FIELDS = (
    "recall_number", "event_id", "classification", "status", "product_description",
    "reason_for_recall", "recalling_firm", "state", "distribution_pattern",
    "recall_initiation_date", "report_date", "product_quantity",
)


def fetch(skip: int, client: httpx.Client | None = None, limit: int = PAGE_SIZE) -> list[dict]:
    client = client or httpx.Client(timeout=60)
    response = client.get(API, params={"limit": limit, "skip": skip})
    response.raise_for_status()
    return response.json().get("results", [])


def normalize(item: dict) -> dict:
    row = {key: str(item.get(key) or "") for key in FIELDS}
    row["allergens"] = ",".join(detect(row["reason_for_recall"] + " " + row["product_description"]))
    return row


def ingest(pages: int = 1, path: Path | None = None) -> tuple[int, int]:
    from .db import connect

    con = connect(path) if path else connect()
    fetched = 0
    try:
        with httpx.Client(timeout=60) as client:
            for page in range(pages):
                items = fetch(page * PAGE_SIZE, client)
                if not items:
                    break
                for item in items:
                    save_recall(con, normalize(item))
                con.commit()
                fetched += len(items)
                if page + 1 < pages:
                    time.sleep(0.5)
        total = con.execute("SELECT COUNT(*) FROM recalls").fetchone()[0]
    finally:
        con.close()
    return fetched, total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest openFDA food recalls")
    parser.add_argument("--pages", type=int, default=1, help="pages of 1000 records")
    args = parser.parse_args()
    added, total = ingest(args.pages)
    print(f"Fetched {added} records; database now holds {total}")
