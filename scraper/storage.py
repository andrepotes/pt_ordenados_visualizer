"""Local SQLite storage for raw and parsed r/PTOrdenado posts. Everything stays on disk, nothing leaves the machine."""
import sqlite3
from pathlib import Path

from .parser import FIELD_ALIASES

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ptordenado.db"

PARSED_COLUMNS = list(FIELD_ALIASES.keys())


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    parsed_cols_sql = ",\n            ".join(f'"{c}" TEXT' for c in PARSED_COLUMNS)
    conn.executescript(f"""
        CREATE TABLE IF NOT EXISTS raw_posts (
            id TEXT PRIMARY KEY,
            title TEXT,
            selftext TEXT,
            author TEXT,
            flair TEXT,
            created_utc REAL,
            score INTEGER,
            permalink TEXT,
            fetched_at REAL,
            removed INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS parsed_posts (
            id TEXT PRIMARY KEY REFERENCES raw_posts(id),
            job_title TEXT,
            {parsed_cols_sql},
            unmatched_lines TEXT,
            parse_method TEXT
        );
    """)
    conn.commit()
    conn.close()


def upsert_raw_post(post: dict) -> None:
    conn = get_connection()
    conn.execute(
        """INSERT INTO raw_posts (id, title, selftext, author, flair, created_utc, score, permalink, fetched_at, removed)
           VALUES (:id, :title, :selftext, :author, :flair, :created_utc, :score, :permalink, :fetched_at, 0)
           ON CONFLICT(id) DO UPDATE SET
             title=excluded.title, selftext=excluded.selftext, score=excluded.score,
             fetched_at=excluded.fetched_at, removed=0""",
        post,
    )
    conn.commit()
    conn.close()


def mark_removed(post_id: str) -> None:
    """Prune data tied to posts that were deleted/removed on Reddit, per Data API terms."""
    conn = get_connection()
    conn.execute("UPDATE raw_posts SET removed = 1, selftext = '' WHERE id = ?", (post_id,))
    conn.execute("DELETE FROM parsed_posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()


def upsert_parsed_post(post_id: str, job_title: str, record: dict, parse_method: str) -> None:
    conn = get_connection()
    cols = ["id", "job_title"] + PARSED_COLUMNS + ["unmatched_lines", "parse_method"]
    values = {
        "id": post_id,
        "job_title": job_title,
        "unmatched_lines": "\n".join(record.get("_unmatched", [])),
        "parse_method": parse_method,
    }
    for c in PARSED_COLUMNS:
        values[c] = record.get(c)
    placeholders = ", ".join(f":{c}" for c in cols)
    col_list = ", ".join(f'"{c}"' for c in cols)
    update_clause = ", ".join(f'"{c}"=excluded."{c}"' for c in cols if c != "id")
    conn.execute(
        f'INSERT INTO parsed_posts ({col_list}) VALUES ({placeholders}) '
        f'ON CONFLICT(id) DO UPDATE SET {update_clause}',
        values,
    )
    conn.commit()
    conn.close()


def all_raw_post_ids() -> set:
    conn = get_connection()
    ids = {row["id"] for row in conn.execute("SELECT id FROM raw_posts WHERE removed = 0")}
    conn.close()
    return ids
