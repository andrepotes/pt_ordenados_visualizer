"""Pulls posts from r/PTOrdenado via Reddit's official Data API (PRAW), read-only.

Requires REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET / REDDIT_USERNAME / REDDIT_USER_AGENT
in the environment (see .env.example). Never posts, comments, votes, or writes anything.
"""
import os
import time

import praw
from dotenv import load_dotenv

from . import storage

load_dotenv()

SUBREDDIT = "PTOrdenado"


def get_reddit() -> praw.Reddit:
    return praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent=os.environ["REDDIT_USER_AGENT"],
        read_only=True,
    )


def fetch_all(limit: int | None = None) -> int:
    """Fetch posts (newest first) and upsert them into local SQLite. Returns count fetched."""
    reddit = get_reddit()
    subreddit = reddit.subreddit(SUBREDDIT)
    storage.init_db()

    count = 0
    for submission in subreddit.new(limit=limit):
        storage.upsert_raw_post({
            "id": submission.id,
            "title": submission.title,
            "selftext": submission.selftext,
            "author": str(submission.author) if submission.author else None,
            "flair": submission.link_flair_text,
            "created_utc": submission.created_utc,
            "score": submission.score,
            "permalink": submission.permalink,
            "fetched_at": time.time(),
        })
        count += 1
    return count


def reconcile_deletions() -> int:
    """Re-check previously fetched posts; mark ones that were deleted/removed on Reddit.

    Data API terms require pruning data tied to deleted content, so this should be
    run periodically (e.g. before each parse pass) rather than treating the local
    archive as permanent.
    """
    reddit = get_reddit()
    removed_count = 0
    for post_id in storage.all_raw_post_ids():
        submission = reddit.submission(id=post_id)
        if submission.removed_by_category is not None or submission.selftext in ("[deleted]", "[removed]"):
            storage.mark_removed(post_id)
            removed_count += 1
    return removed_count


if __name__ == "__main__":
    n = fetch_all()
    print(f"Fetched/updated {n} posts from r/{SUBREDDIT}")
    removed = reconcile_deletions()
    if removed:
        print(f"Pruned {removed} deleted/removed posts")
