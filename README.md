# CCP AI Statements Tracker

A full-stack web app that scrapes, stores, and analyzes AI-related statements by CCP leaders and Chinese state/party sources, with AI-powered safety relevance scoring.

## Features

- Scrapes 6 sources: Xinhua, People's Daily, Global Times, gov.cn, DigiChina, CSET Georgetown
- Stores comprehensive metadata: speaker, role, date, venue, EN/ZH quotes, source
- AI safety scoring via local Ollama LLM (0–1 scale + categories + summary)
- Filter by speaker, date range, safety score, topics
- Full-text search
- Statement detail page with EN/ZH side-by-side view
- Deployed free on Fly.io (public URL, persistent SQLite)

---

## Local Development

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
mkdir -p data
cp ../.env.example .env   # edit as needed
uvicorn app.main:app --reload
# API at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
# UI at http://localhost:5173 (proxies /api to :8000)
```

---

## Running Scrapers

Trigger a scrape manually via the API (requires ADMIN_API_KEY):

```bash
curl -X POST http://localhost:8000/api/admin/scrape/trigger \
  -H "x-admin-key: changeme-set-a-strong-key"
```

Or run a one-off scrape directly:

```python
# From backend/
python -c "
import asyncio
from app.database import init_db
from app.scraper.runner import run_all_scrapers
init_db()
print(asyncio.run(run_all_scrapers()))
"
```

Scrapers also run automatically daily at 3:00 UTC (configurable via `SCRAPE_CRON_HOUR`).

---

## AI Safety Tagging (Local Ollama)

### 1. Install Ollama

```bash
# macOS
brew install ollama
ollama serve &
ollama pull llama3.2   # ~2GB, good quality
# or: ollama pull phi3:mini  (~1.5GB, faster)
```

### 2. Tag untagged statements

```bash
cd backend
python scripts/tag_untagged.py
# Options:
#   --limit 50       tag only 50 statements
#   --retag          re-tag already-tagged statements
#   --model phi3     use a different model
```

### 3. Sync to production

```bash
python scripts/sync_db.py \
  --target https://your-app.fly.dev \
  --admin-key YOUR_ADMIN_KEY
```

---

## Live Site (GitHub Pages)

The tracker is published as a static site at **https://nathanpljohnson.github.io/ccp-ai-tracker/**.

The static build (`VITE_STATIC_DATA=1`) replaces the FastAPI backend with a data snapshot: the frontend loads `frontend/public/statements.json` and does all filtering, search, stats, and pagination client-side.

To refresh the data and republish (exports from the local DB, builds, and force-pushes the `gh-pages` branch):

```bash
./deploy_pages.sh
```

---

## Deployment to Fly.io (Free)

### Prerequisites

```bash
brew install flyctl
fly auth signup   # or fly auth login
```

### Deploy

```bash
cd ccp-ai-tracker

# First deploy
fly launch --name ccp-ai-tracker --region sjc --no-deploy
fly volumes create ccp_ai_data --size 3 --region sjc
fly secrets set ADMIN_API_KEY=your-strong-key-here
fly deploy

# Your app will be at https://ccp-ai-tracker.fly.dev
```

### Update

```bash
fly deploy   # re-deploy after code changes
```

---

## Safety Score Categories

| Category | Description |
|---|---|
| `alignment_control` | AI alignment, control mechanisms, corrigibility |
| `governance_regulation` | Laws, policies, regulatory frameworks |
| `military_dual_use` | Military AI, autonomous weapons, dual-use |
| `international_competition` | US-China AI race, tech supremacy framing |
| `domestic_surveillance` | Social credit, mass surveillance use |
| `existential_risk` | Catastrophic or civilizational risk framing |
| `safety_research` | Technical AI safety, red-teaming, auditing |
| `labor_economic` | Job displacement, economic disruption |
| `disinformation` | Deepfakes, synthetic media, info manipulation |
| `other_safety` | Other safety-adjacent content |

---

## Adding Statements Manually

POST to the admin import endpoint:

```bash
curl -X POST https://your-app.fly.dev/api/admin/import \
  -H "x-admin-key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '[{
    "speaker": "Xi Jinping",
    "role": "General Secretary",
    "organization": "CCP",
    "date": "2024-03-15",
    "quote_en": "We must ensure AI development benefits the people...",
    "source_url": "https://example.com/source",
    "topic_tags": ["AI governance", "AI development"]
  }]'
```

---

## Project Structure

```
ccp-ai-tracker/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI entrypoint
│   │   ├── models.py        # SQLAlchemy ORM
│   │   ├── schemas.py       # Pydantic schemas
│   │   ├── tagger.py        # Ollama AI safety tagger
│   │   ├── scheduler.py     # APScheduler cron
│   │   ├── routers/         # API routes
│   │   └── scraper/         # Per-source scrapers
│   └── scripts/
│       ├── tag_untagged.py  # Local tagging script
│       └── sync_db.py       # Sync local DB to prod
├── frontend/                # React + Vite
├── Dockerfile
└── fly.toml
```
