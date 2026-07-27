"""Exports parsed_posts to a JSON file consumed by the local dashboard."""
import json
from pathlib import Path

from . import storage

OUT_PATH = Path(__file__).resolve().parent.parent / "dashboard" / "data.json"


def run() -> None:
    conn = storage.get_connection()
    rows = conn.execute("""
        SELECT p.*, r.title, r.author, r.created_utc, r.score, r.permalink
        FROM parsed_posts p JOIN raw_posts r ON p.id = r.id
        WHERE r.removed = 0
        ORDER BY r.created_utc DESC
    """).fetchall()
    conn.close()

    records = [dict(row) for row in rows]
    OUT_PATH.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(f"Exported {len(records)} records to {OUT_PATH}")


if __name__ == "__main__":
    run()
