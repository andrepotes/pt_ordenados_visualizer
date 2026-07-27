# r/PTOrdenado Data Extractor & Salary Table

Personal, non-commercial, read-only tool that pulls posts from
[r/PTOrdenado](https://www.reddit.com/r/PTOrdenado/) via Reddit's official Data API, parses the
subreddit's fixed salary/conditions survey template out of each post, and stores the result in a
local SQLite database with a filterable/sortable dashboard. Everything runs and stays on your own
machine — nothing is published, shared, or used to train models.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET / REDDIT_USERNAME
```

`REDDIT_USER_AGENT` must follow Reddit's required format:
`<platform>:<app ID>:<version> (by /u/your_username)`.

## Usage

```bash
python3 -m scraper.fetch        # pull posts + prune deleted/removed ones (read-only, OAuth)
python3 -m scraper.run_parse    # regex-parse the template fields (LLM fallback if ANTHROPIC_API_KEY is set)
python3 -m scraper.export       # write dashboard/data.json
cd dashboard && python3 -m http.server 8000
# open http://localhost:8000
```

Re-run `fetch` + `run_parse` + `export` periodically to pick up new posts. `fetch` also checks
previously-seen posts and prunes any that were deleted or removed on Reddit, per the Data API terms.

## How it works

- **`scraper/fetch.py`** — PRAW, read-only OAuth, pulls `new` posts from the subreddit into
  `data/ptordenado.db` (raw title/selftext/author/flair/score/permalink).
- **`scraper/parser.py`** — regex-based extraction keyed on the ~30 known Portuguese field labels
  in the template (age, education, salary, city, remote days, etc.), tolerant of markdown bold,
  missing colons, and `Label? value`-style questions.
- **`scraper/llm_fallback.py`** — optional Claude-based extraction for posts the regex parser can't
  parse cleanly (only used if `ANTHROPIC_API_KEY` is set).
- **`scraper/storage.py`** — SQLite schema (`raw_posts`, `parsed_posts`).
- **`dashboard/`** — static HTML/JS table reading `data.json`, with search + column sort + sector/city
  filters. No server-side code beyond a plain static file server.

## Scope

Read-only. No posting, commenting, voting, or any write action against Reddit. Data stays local;
this repo contains no credentials (see `.env.example`) and no scraped post content.
