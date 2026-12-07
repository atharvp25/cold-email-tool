# FirstNote — Fact-Grounded Cold Outreach to Indian Startup Founders

**FirstNote** is a full-stack FARM (`FastAPI` + `React/Vite/TS` + `MongoDB/Beanie`) web app that helps an engineering student discover real early-stage Indian product startups, rank founders deterministically out of 100 from verified CV + questionnaire facts, draft concise `<120`-word outreach emails grounded strictly in approved fact IDs, and test-send safely with backend-enforced `DEMO_MODE` redirection.

---

## Quick Start

### Option A: Docker Compose (One Command)
```bash
cp .env.example .env
make dev
# or: docker compose up --build
```
- **Frontend**: `http://localhost:5173`
- **Backend API & Docs**: `http://localhost:8000/api/health` · `http://localhost:8000/docs`
- **Mailpit Web Inbox**: `http://localhost:8025` (local SMTP capture on `:1025`)
- **Seed 83 Verified Indian Startups**: `make seed`
- **Run Phase 4 Email Discovery & Report**: `make emails`

### Option B: Local Native Run (No Docker Needed)
```powershell
# 0. Create local env file (from repo root)
Copy-Item .env.example .env

# Terminal 1 — Backend (Python 3.11 + MongoDB on 127.0.0.1:27017)
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.import_startups --csv ..\data\startups.csv
.\.venv\Scripts\python.exe -m scripts.find_emails --report ..\reports\email_report.md
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```
*(On macOS/Linux, use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.)*

### How to Test With ZERO API Keys
Set `LLM_PROVIDER=template` (or simply leave `LLM_API_KEY` empty with `LLM_PROVIDER=auto`) in `.env`:
1. CV upload parses PDF/DOCX cleanly using the deterministic section/regex fallback (`resume_parser.py`) and displays an explicit banner explaining heuristic mode.
2. Founder ranking (`matching.py`) is 100% deterministic Python (never calls an LLM).
3. Draft generation (`draft_generator.py`) builds validated `<120`-word notes across all 5 templates × 4 tones via deterministic fact-backed templates.

---

## Free-Tier Single-Container Deployment (Render Free + MongoDB Atlas M0)

FirstNote ships with a root multi-stage [`Dockerfile`](Dockerfile) and [`render.yaml`](render.yaml) that build the React frontend and serve both `/api/*` and the SPA from a single FastAPI container (same origin -> **no CORS or separate frontend host needed**).

1. **Database (MongoDB Atlas M0 — Free)**:
   - Create a free M0 cluster, add a database user, allow Render/all IPv4 (`0.0.0.0/0`), and copy the `mongodb+srv://...` connection string.
   - Seed Atlas once from your laptop (`MONGODB_URL=<atlas_uri> python -m scripts.import_startups --csv ../data/startups.csv` and `python -m scripts.find_emails`).
2. **Web Service (Render Free — [`render.yaml`](render.yaml))**:
   - Connect your GitHub repo on Render -> **New Blueprint** (or **New Web Service** -> Runtime: **Docker**, Dockerfile Path: `./Dockerfile`).
   - Set env vars **only in the Render Dashboard** (never commit secrets): `MONGODB_URL`, `DEMO_MODE=true`, `TEST_EMAIL`, `APP_PASSWORD`, and optionally `LLM_API_KEY` (Groq free tier).
   - **Hosted Send Path**: Render Free blocks outbound SMTP ports (`25`/`465`/`587`), so in production FirstNote returns the prefilled **"Open in Gmail (Demo Safe)"** link (redirected strictly to `TEST_EMAIL` in `DEMO_MODE`) plus **"Mark as Sent"**.
   - **Cold Starts**: Render Free sleeps after 15 minutes of inactivity (~30s first load); the top bar displays a wakeup notice automatically.

*(Optional split-host deploy blueprints [`frontend/vercel.json`](frontend/vercel.json) and [`frontend/netlify.toml`](frontend/netlify.toml) also remain available if you ever host the frontend separately.)*

---

## Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DEMO_MODE` | `true` | Hard backend guard: redirects **every** SMTP send and Gmail/`mailto:` link to `TEST_EMAIL` |
| `TEST_EMAIL` | `demo-student@localhost.test` | Safe inbox receiving redirected test sends when `DEMO_MODE=true` |
| `APP_PASSWORD` | `firstnote-demo` | Shared password gate for single-student demo access |
| `SECRET_KEY` | `change-me...` | HMAC key signing access tokens |
| `DAILY_SEND_CAP` | `20` | Hard per-UTC-day send limit enforced in backend |
| `MONGODB_URL` | `mongodb://localhost:27017/firstnote` | Local MongoDB or MongoDB Atlas M0 URI |
| `MONGODB_DB_NAME` | `firstnote` | Database name fallback when omitted from `MONGODB_URL` |
| `LLM_PROVIDER` | `auto` | `auto` \| `openai_compat` \| `ollama` \| `template` (works with **zero** keys) |
| `LLM_API_KEY` | *(empty)* | Optional free hosted key (e.g., Groq `gsk_...`) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible base URL |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model ID (auto-detected for `gsk_` keys if left empty) |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `llama3.2:3b` | Local Ollama endpoint and model |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Local Mailpit SMTP relay |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed frontend origins |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend API origin consumed by React |

---

## Architecture

```mermaid
flowchart LR
    UI["React + Vite + TS + TanStack Query"] <-->|"Typed REST JSON"| API["FastAPI Thin Routers (/api/*)"]
    API --> SVC["Domain Services (Resume, 100pt Matcher, Email Finder, Fact Validator, Mailer, Analytics)"]
    SVC <--> DB[("MongoDB / Beanie (8 Collections, 17 Indexes)")]
    SVC --> LLM["llm.generate(prompt, schema)"]
    LLM --> GROQ["OpenAI-Compat (Groq Free)"]
    LLM --> OLLAMA["Ollama Local"]
    LLM --> TMPL["Zero-Key Template Fallback"]
    SVC -->|"DEMO_MODE=true -> TEST_EMAIL"| MAIL["Mailpit (:1025) / Demo-Safe Gmail Link"]
```

---

## Final Repository Tree & Plain-English File Guide

```text
cold-email-tool/
├── README.md                                  # Setup, env table, architecture, 5-min demo script
├── CHANGELOG.md                               # Phase-by-phase change history
├── docker-compose.yml                         # Local mongo, mailpit, backend, and frontend stack
├── Makefile                                   # make dev, make test, make seed, make emails, make secrets
├── render.yaml                                # Render free-tier web service blueprint for backend/
├── .env.example                               # Safe env template (zero real keys)
├── .gitignore                                 # Excludes .env, samples/, uploads/, *.pdf, *.docx, node_modules
├── samples/                                   # Git-ignored local folder to drop your real CV
├── backend/
│   ├── Dockerfile                             # Python 3.11 container for FastAPI
│   ├── pyproject.toml                         # Package metadata and pytest asyncio config
│   ├── requirements.txt                       # Pinned Python dependencies
│   ├── app/
│   │   ├── main.py                            # Creates FastAPI app, CORS middleware, Mongo lifespan, registers routers
│   │   ├── core/
│   │   │   ├── config.py                      # Loads .env safely, detects Groq keys, resolves zero-key fallbacks
│   │   │   ├── demo_mode.py                   # Hard backend guard rewriting all recipients & compose URLs to TEST_EMAIL
│   │   │   └── security.py                    # Constant-time shared password verification & HMAC token check
│   │   ├── db/
│   │   │   ├── mongo.py                       # Async Motor + Beanie init and single demo user bootstrap
│   │   │   └── indexes.py                     # Lists and audits MongoDB indexes across all 8 collections
│   │   ├── llm/
│   │   │   ├── base.py                        # Single `llm.generate(prompt, schema)` interface with fallback routing
│   │   │   ├── openai_compat.py               # OpenAI-compatible JSON-mode client (Groq free tier) with 429 retry
│   │   │   ├── ollama.py                      # Local Ollama `/api/chat` JSON-mode adapter
│   │   │   └── template_fallback.py           # Zero-key deterministic structured fallback
│   │   ├── models/                            # 8 Beanie Documents: user, profile, startup, person, email_candidate, draft, event, note
│   │   ├── schemas/                           # Strict Pydantic schemas: common, profile, people, drafts, tracker
│   │   ├── routers/                           # Thin routers: health, auth, profile, people, drafts, tracker, analytics
│   │   └── services/
│   │       ├── resume_parser.py               # Extracts PDF/DOCX text (including tables) -> LLM or regex fallback
│   │       ├── matching.py                    # Deterministic 100-pt founder ranking engine & sendable gate (zero LLM)
│   │       ├── email_finder.py                # Generates 5 corporate patterns & caches live dnspython MX lookups
│   │       ├── fact_validator.py              # Rejects unknown IDs, >120w, ungrounded numbers/colleges, AI clichés
│   │       ├── draft_generator.py             # Feeds ONLY allowed facts JSON to LLM (1 retry -> deterministic template)
│   │       ├── mailer.py                      # Enforces approval, daily cap, DEMO_MODE redirect, CV attach, aiosmtplib
│   │       └── analytics.py                   # Computes reply rate, stage counts, due reminders, best connection type
│   ├── scripts/
│   │   ├── collect_startups.py                # robots.txt-checked collector for YC canonical Indian startup pages
│   │   ├── collect_nonyc_startups.py          # robots.txt-checked collector for Stellaris VP non-YC startups + email_type
│   │   ├── import_startups.py                 # Validates CSV, deduplicates domains, rejects LinkedIn, seeds MongoDB
│   │   ├── find_emails.py                     # Runs DNS MX checks across all founders & writes reports/email_report.md
│   │   ├── smtp_check.py                      # Optional local Port-25 RCPT TO & catch-all probe (never sends body)
│   │   └── secret_scan.py                     # Blocks API keys, .env, or personal PDF/DOCX files before git push
│   └── tests/                                 # 31 pytest tests covering auth, guard, import, CV parser, matching, emails, validator, analytics
├── frontend/
│   ├── Dockerfile                             # Node 22 dev container
│   ├── vercel.json / netlify.toml             # Free-tier SPA rewrite configs
│   ├── package.json / tsconfig.json / vite.config.ts
│   └── src/
│       ├── main.tsx, App.tsx, routes.tsx      # QueryClient, Router, route tree
│       ├── api/client.ts                      # Typed REST API client
│       ├── components/                        # ui/, layout/ (responsive sidebar/topbar), badges/ (DemoMode, Connection, Email, ScoreRing)
│       ├── features/                          # landing/, onboarding/, people/, drafts/, tracker/, settings/
│       ├── hooks/                             # useHealth, useProfile, usePeople, useDrafts, useTracker
│       ├── lib/, styles/, types/              # Utility helpers, Tailwind v4 stylesheet, TS interfaces
├── data/
│   ├── startups.csv                           # 83 verified Indian startups (65 YC + 18 Non-YC) with email_type & source_url
│   └── README.md                              # Schema & collection notes
├── reports/
│   └── email_report.md                        # Measured Phase 4 run: 82/83 (98.8%) usable, 0.155s/founder, cost/1,000 table
└── docs/
    ├── architecture.md                        # Mermaid architecture diagram
    ├── data_selection.md                      # 7 inclusion rules & robots.txt discipline
    ├── METHODOLOGY_DRAFT.md                   # Complete 9-section methodology write-up
    ├── SUBMISSION_NOTES.md                    # Concise submission form answers
    └── KNOWN_LIMITATIONS.md                   # Honest engineering trade-offs & IMAP polling design
```

---

## 5-Minute Interview Demo Script

1. **0:00 – 0:45 | Landing & Safety (`/`, `/settings`)**: Open `/`, highlight the top-bar **Demo Safe -> `TEST_EMAIL`** badge, visit `/settings` to show live MongoDB connectivity, all **8 collections / 17 custom indexes**, and **83** seeded Indian startups.
2. **0:45 – 1:45 | CV Parsing & Fact Confirmation (`/profile`)**: Click **Load** on your CV in `samples/` (or drag-and-drop), save questionnaire preferences, show the two strictly separate cards (**From your CV** vs **From your answers**), inline-edit or soft-remove one fact, and explain that **nothing touches matching until clicking Confirm**.
3. **1:45 – 2:45 | Deterministic 100-pt Ranking (`/people`)**: Show all 83 founders ranked out of 100, filter by `Sendable only` / `Bengaluru` / `AI`, click the #1 founder to inspect the 6-part score breakdown, clickable `source_url` provenance, honest email status badges (`Public · Founder`, `Public · Inbox`, `SMTP Checked`, `Pattern Guess · MX OK`), add a quick note + reminder, and toggle `Do Not Contact`.
4. **2:45 – 4:15 | Fact-Validated Drafts & Demo-Safe Send (`/drafts`)**: Select 2 founders in `/people` (showing bulk progress bar with Cancel) or click **Generate Draft** -> inspect the 3-pane editor, hover over **Facts Used** to watch exact grounded terms light up inside the `<120`-word email, show that sending is locked until clicking **Approve Draft** (`Alt+Enter`), then trigger **Test Send** / **Open in Gmail (Demo Safe)** proving `to=` redirects strictly to `TEST_EMAIL`.
5. **4:15 – 5:00 | Kanban Tracker, Audit Trail & Honest Trade-Offs (`/tracker`)**: Show the 9-stage pipeline, click **Mark Replied** on a sent card to watch **Reply Rate %** and **Best Connection Hook** update live, open the immutable **Audit Trail**, and summarize `reports/email_report.md` (`82/83` usable at `$0.00` cash cost).

---

## What Is Real vs Demo

| Capability | Real in FirstNote | Demo / Guarded by Design |
| :--- | :--- | :--- |
| Startup & founder DB | 83 real active Indian startups (`65` YC + `18` Stellaris VP) with live verified websites & exact `source_url` | Static CSV snapshot refreshed manually via `make seed` |
| Email discovery | Real published root-domain emails (`42`: `4 founder_personal`, `4 team_personal`, `34 generic_inbox`) + live `dnspython` MX checks (`82/83` usable) + polite local Port-25 `RCPT TO` (`3` verified on 3-domain sample) | `37` pattern guesses explicitly labeled `Pattern Guess · MX OK` (never "verified") |
| CV parsing & drafts | Real `pypdf`/`python-docx` parsing, live Groq LLM (`openai/gpt-oss-120b`) + strict `fact_validator.py` + zero-key fallback | Synthetic student PDF/DOCX fixtures used inside `pytest` (real CV kept git-ignored in `samples/`) |
| Email delivery | Real `aiosmtplib` client + Mailpit capture + prefilled Gmail/`mailto:` links | **`DEMO_MODE=true`** redirects 100% of sends & compose links to `TEST_EMAIL` so no real founder is ever emailed |
| Reply tracking | Real 9-stage MongoDB tracker, immutable `events` audit trail, and reply-rate analytics | Manual **Mark Replied** button (automated IMAP polling design documented in `docs/KNOWN_LIMITATIONS.md`) |

---

## Pre-Push Secret Scan Checklist

Run before every `git push` (verifies `0` leaked API keys, `.env` files, or personal PDF/DOCX files in Git):
```bash
python backend/scripts/secret_scan.py .
# Optional if gitleaks is installed:
gitleaks detect --source . -v
```
