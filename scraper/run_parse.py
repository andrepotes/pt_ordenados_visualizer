"""Parses all fetched raw posts into structured rows. Regex first; LLM fallback for messy posts."""
import os

from . import storage
from .parser import FIELD_ALIASES, extract_title, parse_post

# If more than this fraction of fields are missing, try the LLM fallback (when available).
INCOMPLETE_THRESHOLD = 0.5
NUM_FIELDS = len(FIELD_ALIASES)


def _is_incomplete(record: dict) -> bool:
    missing = sum(1 for f in FIELD_ALIASES if not record.get(f))
    return missing / NUM_FIELDS > INCOMPLETE_THRESHOLD


def run() -> None:
    storage.init_db()
    conn = storage.get_connection()
    rows = conn.execute("SELECT id, title, selftext FROM raw_posts WHERE removed = 0").fetchall()
    conn.close()

    use_llm = bool(os.environ.get("ANTHROPIC_API_KEY"))
    llm_used = 0

    for row in rows:
        record = parse_post(row["selftext"] or "")
        method = "regex"

        if use_llm and _is_incomplete(record):
            from .llm_fallback import extract_with_llm
            try:
                llm_record = extract_with_llm(row["selftext"] or "")
                for field in FIELD_ALIASES:
                    if not record.get(field) and llm_record.get(field):
                        record[field] = llm_record[field]
                method = "regex+llm"
                llm_used += 1
            except Exception as e:
                print(f"  LLM fallback failed for {row['id']}: {e}")

        job_title = extract_title(row["title"] or "")
        storage.upsert_parsed_post(row["id"], job_title, record, method)

    print(f"Parsed {len(rows)} posts ({llm_used} used LLM fallback)")


if __name__ == "__main__":
    run()
