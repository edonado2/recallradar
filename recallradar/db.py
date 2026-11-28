"""SQLite storage. One table for recalls, one for alert profiles."""

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "recalls.db"
SEED_PATH = ROOT / "data" / "seed.json"

COLS = (
    "recall_number", "event_id", "classification", "status", "product_description",
    "reason_for_recall", "recalling_firm", "state", "distribution_pattern",
    "recall_initiation_date", "report_date", "product_quantity", "allergens",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS recalls (
    recall_number TEXT PRIMARY KEY,
    event_id TEXT, classification TEXT, status TEXT,
    product_description TEXT, reason_for_recall TEXT, recalling_firm TEXT,
    state TEXT, distribution_pattern TEXT, recall_initiation_date TEXT,
    report_date TEXT, product_quantity TEXT, allergens TEXT
);
CREATE INDEX IF NOT EXISTS idx_recalls_date ON recalls(recall_initiation_date DESC);
CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, allergens TEXT NOT NULL,
    keywords TEXT NOT NULL, state TEXT NOT NULL, email TEXT NOT NULL
);
"""


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def save_recall(con: sqlite3.Connection, row: dict) -> None:
    values = tuple(str(row.get(col) or "") for col in COLS)
    placeholders = ",".join("?" for _ in COLS)
    con.execute(
        f"INSERT OR REPLACE INTO recalls ({','.join(COLS)}) VALUES ({placeholders})",
        values,
    )


def get_profile(con: sqlite3.Connection, profile_id: str = "demo") -> dict | None:
    row = con.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    if row is None:
        return None
    profile = dict(row)
    profile["allergens"] = json.loads(profile["allergens"])
    profile["keywords"] = json.loads(profile["keywords"])
    return profile


def save_profile(con: sqlite3.Connection, profile: dict) -> None:
    con.execute(
        "INSERT OR REPLACE INTO profiles (id, name, allergens, keywords, state, email)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (
            profile.get("id", "demo"),
            profile.get("name", "My profile"),
            json.dumps(profile.get("allergens", [])),
            json.dumps(profile.get("keywords", [])),
            profile.get("state", ""),
            profile.get("email", ""),
        ),
    )
    con.commit()


def seed(con: sqlite3.Connection) -> int:
    """Load a handful of real recall records so the app works offline."""
    added = 0
    if not con.execute("SELECT COUNT(*) FROM recalls").fetchone()[0]:
        rows = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        for row in rows:
            save_recall(con, row)
        added = len(rows)
    if get_profile(con, "demo") is None:
        save_profile(con, {
            "id": "demo",
            "name": "Demo profile",
            "allergens": [
                "milk", "egg", "peanut", "tree nut", "wheat", "soy", "fish", "shellfish", "sesame"
            ],
            "keywords": [],
            "state": "",
            "email": "",
        })
    con.commit()
    return added
