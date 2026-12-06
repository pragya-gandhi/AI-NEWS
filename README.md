# AI News Aggregator

A locally runnable prototype based on Pragya Gandhi's major project report. It collects RSS/Atom stories, normalizes their text, groups similar coverage, classifies stories into AI topics, ranks them by freshness and source trust, and presents source-linked story cards.

## Run locally

Requires Python 3.10+ and no third-party packages.

```powershell
cd ai-news-aggregator
python app.py
```

Open <http://127.0.0.1:8000>. The database is created at `data/news.db`. Use **Refresh feeds** to fetch configured sources. Feed access depends on network availability and each publisher's feed policy.

## Prototype scope

- SQLite persistence and RSS/Atom ingestion
- TF-IDF cosine similarity with an incremental threshold for story grouping (fixture-tuned default: 0.20)
- Rule-based classification across ten AI categories
- Freshness, source credibility, and coverage count ranking
- Extractive lead-sentence summary with source links
- Search and category filtering in a responsive dashboard
- Offline benchmark with fixed labeled examples (`python evaluate.py`)

The report proposes Sentence-BERT, pgvector, transformer/LLM summaries, JWT accounts, personalization, alerts, and an admin console. Those are extension points rather than claims about this first runnable prototype. TF-IDF is lexical similarity, not a semantic embedding model. The offline benchmark is deliberately small and synthetic; its measurements describe this implementation on that fixture only.

## Project files

- `app.py` — HTTP server and JSON API
- `pipeline.py` — ingestion, cleaning, clustering, classification, ranking, summary fallback
- `web/` — dashboard assets
- `evaluate.py` — reproducible metrics on fixed examples
- `data/` — local SQLite database (created on first run)

## API

- `GET /api/stories?q=&category=` — ranked stories and their source articles
- `GET /api/categories` — category list
- `GET /api/sources` — configured sources
- `POST /api/refresh` — fetch all active RSS/Atom sources

The app binds only to localhost by default. Do not expose it publicly without adding authentication and deployment hardening.
