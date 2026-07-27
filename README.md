# r/PTOrdenado Data Extractor & Salary Table

Personal, non-commercial, read-only tool that pulls posts from
[r/PTOrdenado](https://www.reddit.com/r/PTOrdenado/) via Reddit's official Data API, parses the
subreddit's fixed salary/conditions survey template out of each post, and stores the result in a
local SQLite database with a filterable/sortable dashboard. Everything runs and stays on your own
machine, nothing is published, shared, or used to train models.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET / REDDIT_USER_AGENT
```

`REDDIT_USER_AGENT` must follow Reddit's required format:
`<platform>:<app ID>:<version> (by /u/your_username)`.

## Usage

```bash
python3 -m extractor.fetch        # pull posts + prune deleted/removed ones (read-only, OAuth)
python3 -m extractor.run_parse    # regex-parse the template fields (LLM fallback if ANTHROPIC_API_KEY is set)
python3 -m extractor.export       # write dashboard/data.json
cd dashboard && python3 -m http.server 8000
# open http://localhost:8000
```

Re-run `fetch` + `run_parse` + `export` periodically to pick up new posts. `fetch` also checks
previously-seen posts and prunes any that were deleted or removed on Reddit, per the Data API terms.

## How it works

- **`extractor/fetch.py`** — PRAW, read-only OAuth, pulls `new` posts from the subreddit into
  `data/ptordenado.db` (raw title/selftext/author/flair/score/permalink).
- **`extractor/parser.py`** — regex-based extraction keyed on the ~30 known Portuguese field labels
  in the template (age, education, salary, city, remote days, etc.), tolerant of markdown bold,
  missing colons, and `Label? value`-style questions.
- **`extractor/llm_fallback.py`** — optional Claude-based extraction for posts the regex parser can't
  parse cleanly (only used if `ANTHROPIC_API_KEY` is set).
- **`extractor/storage.py`** — SQLite schema (`raw_posts`, `parsed_posts`).
- **`dashboard/`** — static HTML/JS table reading `data.json`, with search + column sort + sector/city
  filters. No server-side code beyond a plain static file server.

## Scope

Read-only. No posting, commenting, voting, or any write action against Reddit. Data stays local;
this repo contains no credentials (see `.env.example`) and no collected post content.

## Reddit Developer Terms compliance

- **Attribution (§5.2)** — every stored/parsed post keeps its `permalink` and `author` (Reddit
  username), and the dashboard always renders both as clickable links (`u/<author>` → Reddit
  profile, "ver post" → the original post) wherever a row is displayed.
- **Deletion (§7.3 / Data API Terms)** — `extractor.fetch.reconcile_deletions()` re-checks every
  previously stored post on each run and calls `storage.delete_post()`, which removes the row from
  *both* `raw_posts` and `parsed_posts` entirely (not a soft-delete) for any post that was removed,
  deleted, or whose author account no longer exists. Run `fetch` regularly rather than treating
  `data/ptordenado.db` as a static, one-time archive.
- **LLM fallback (§4.2)** — the Claude fallback in `extractor/llm_fallback.py` is used purely as a
  per-post, inference-time extraction tool (post text in → structured JSON fields out). No model
  training or fine-tuning happens, and no Reddit data is sent anywhere for training purposes.
