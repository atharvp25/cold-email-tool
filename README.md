# FirstNote

**Fact-grounded cold outreach to Indian startup founders.**

FirstNote is a full-stack web application (`FastAPI` + `React/TypeScript` + `MongoDB`) built for engineering students reaching out to early-stage Indian product startups. It parses a candidate's CV and preferences into reviewable facts, ranks founders deterministically out of `100`, generates concise `<120`-word outreach drafts strictly bounded by confirmed fact IDs, tracks replies in a pipeline, and enforces backend `DEMO_MODE` redirection so test emails never reach real founders.

Runs locally with **zero API keys required** (optional Groq / Ollama LLM support with automatic deterministic fallbacks).

---

## Key Capabilities

- **Separated Fact Extraction & Confirmation**: Parses PDF/DOCX CVs (`pypdf`, `python-docx`) into structured facts (`education`, `experience`, `projects`, `skills`, `awards`, `interests`) kept strictly separate from questionnaire answers. Every fact can be edited or removed before clicking **Confirm Profile**.
- **Curated Indian Startup Dataset**: `83` active Indian product startups (`65` Y Combinator + `18` Stellaris VP, `0` duplicate domains) collected with `robots.txt` checks and clickable `source_url` provenance. Missing fields stay blank rather than guessed or scraped from gated platforms.
- **Deterministic 100-Point Founder Ranking**: Pure-Python scoring across 6 transparent buckets (shared college `25`, past company `20`, role fit `20`, domain/skills `15`, stage/city `10`, hiring signal & data freshness `10`) with zero LLM involvement.
- **Transparent Email Discovery**: Combines published root-domain emails (`42`: `4` founder personal, `4` team personal, `34` generic inbox) with corporate pattern generation + live `dnspython` MX checks (`37` `guessed_mx_ok`, explicitly labeled as guesses) and optional local Port-25 `RCPT TO` probing (`3` `smtp_verified` on a 3-domain sample).
- **Fact-Validated Drafting**: Feeds only approved fact IDs to the LLM and validates every draft deterministically (`fact_validator.py`: valid IDs only, `<=120` words, no ungrounded colleges/years/numbers, no AI clichés, required ask in body) with 1 retry and automatic fallback to validated templates.
- **Backend-Enforced Safety (`DEMO_MODE=true`)**: All workspace `/api/*` routes require token authentication; sending requires explicit per-draft approval, respects a `20/day` UTC send cap, and unconditionally redirects both SMTP delivery and prefilled Gmail/`mailto:` links to `TEST_EMAIL`.
- **Outreach Tracker & Audit Trail**: 9-stage Kanban board, reply-rate & best-connection analytics, notes/reminders, Do-Not-Contact controls, and an immutable per-founder event log.

---

## Architecture

```mermaid
flowchart LR
    UI["React 19 + Vite + TypeScript\nTanStack Query + Tailwind v4"] <-->|"REST JSON"| API["FastAPI Thin Routers\n(/api/*)"]
    API --> SVC["Domain Services\nResume · Matcher · Email Finder\nFact Validator · Mailer · Analytics"]
    SVC <--> DB[("MongoDB / Beanie ODM\n8 Collections · 17 Indexes")]
    SVC --> LLM["llm.generate(prompt, schema)"]
    LLM --> GROQ["OpenAI-Compat\n(Groq Free Tier)"]
    LLM --> OLLAMA["Local Ollama"]
    LLM --> TMPL["Zero-Key Deterministic\nTemplate Fallback"]
    SVC -->|"DEMO_MODE=true -> TEST_EMAIL"| MAIL["Local SMTP / Mailpit (:1025)\nor Prefilled Gmail Link"]
```

---

## Quick Start

### Option 1: Local Setup (Recommended — No Docker or API Keys Required)

**Prerequisites:** MongoDB running on `127.0.0.1:27017`, Python `3.10+`, and Node `18+`.

1. **Create `.env` from the template** (from the repository root):
   ```powershell
   # Windows PowerShell
   Copy-Item .env.example .env

   # macOS / Linux
   cp .env.example .env
   ```
   Leave `LLM_API_KEY` empty for **zero-key mode**, or add a free Groq API key (`gsk_...`) for hosted LLM extraction and drafting.

2. **Start the backend, seed startups, and run email discovery** (Terminal 1):
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m scripts.import_startups --csv ..\data\startups.csv
   .\.venv\Scripts\python.exe -m scripts.find_emails --report ..\reports\email_report.md
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```
   *(On macOS/Linux, use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.)*

3. **Start the frontend** (Terminal 2):
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

4. **Open the application**:
   - **Web App**: `http://localhost:5173`
   - **API Health & OpenAPI Docs**: `http://localhost:8000/api/health` · `http://localhost:8000/docs`
   - **Default Demo Password**: `firstnote-demo` (configured via `APP_PASSWORD` in `.env`)
   - **Sample CV Included**: Upload [`data/sample_cv/sample_student_cv.pdf`](data/sample_cv/sample_student_cv.pdf) on `/profile` to try the full workflow immediately without using personal data.

### Option 2: Docker Compose

Runs MongoDB, Mailpit (local SMTP capture UI on `:8025`), FastAPI, and Vite together:

```bash
cp .env.example .env
docker compose up --build
```
In a second terminal, seed the database and run email discovery:
```bash
make seed
make emails
```

---

## Workflow Overview

1. **Authenticate (`/`)**: Sign in with `APP_PASSWORD` to obtain a signed session token for workspace routes.
2. **Profile & Fact Confirmation (`/profile`)**: Upload a PDF/DOCX resume and complete the 4-field questionnaire. Review **From your CV** and **From your answers** separately, edit or soft-remove any fact, and click **Confirm Profile**.
3. **Ranked Founders (`/people`)**: Explore all `83` founders ranked out of `100`, filter by `Sendable only`, city, or sector, and open the slide-over drawer to inspect score breakdowns, `source_url` links, email provenance badges, notes, and Do-Not-Contact toggles.
4. **Fact-Validated Drafts (`/drafts`)**: Generate drafts for one or multiple founders, hover **Facts Used** to highlight grounded terms inside the email body, edit or regenerate across 5 templates × 4 tones, approve the draft, and trigger a safe test send (`DEMO_MODE` redirects strictly to `TEST_EMAIL`).
5. **Outreach Tracker & Health (`/tracker`, `/settings`)**: Track founders across 9 pipeline stages, mark replies to update live reply-rate and hook analytics, inspect the immutable audit trail, and verify MongoDB collections/indexes in Settings.

---

## Dataset & Email Discovery Summary

| Metric | Measured Value | Notes |
| :--- | :--- | :--- |
| Startups & Founders | **83** (`65` YC + `18` Stellaris VP) | `0` duplicate domains; Bengaluru (`65`), Delhi (`7`), Mumbai (`4`), Gurugram (`3`), Hyderabad (`3`), Chennai (`1`) |
| Public Root-Domain Emails | **42 / 83** (`50.6%`) | `4` `founder_personal`, `4` `team_personal`, `34` `generic_inbox` |
| Pattern Guesses (MX Valid) | **37 / 83** (`44.6%`) | Labeled `Pattern Guess · MX OK`; confirms domain MX, not individual mailbox existence |
| Local Port-25 `RCPT TO` | **3 / 83** (`3.6%`) | Verified on a 3-domain local sample (`smtp_check.py`) |
| Invalid / No MX | **1 / 83** (`1.2%`) | Excluded from sendable founders (`82/83` usable) |
| Email Discovery Runtime & Cost | **12.90 s** (`0.155 s/founder`) · **$0.00** | Measured in [`reports/email_report.md`](reports/email_report.md) (`247` candidates evaluated) |

---

## Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `DEMO_MODE` | `true` | Redirects all SMTP sends and compose links to `TEST_EMAIL` in the backend |
| `TEST_EMAIL` | `demo-student@localhost.test` | Safe recipient inbox when `DEMO_MODE=true` |
| `APP_PASSWORD` | `firstnote-demo` | Shared password protecting workspace `/api/*` endpoints |
| `SECRET_KEY` | `change-me...` | HMAC key for signing session tokens |
| `DAILY_SEND_CAP` | `20` | Hard UTC-day outbound send cap enforced in backend |
| `MONGODB_URL` | `mongodb://localhost:27017/firstnote` | MongoDB connection string |
| `MONGODB_DB_NAME` | `firstnote` | Database name fallback if omitted from `MONGODB_URL` |
| `LLM_PROVIDER` | `auto` | `auto` \| `openai_compat` \| `ollama` \| `template` |
| `LLM_API_KEY` | *(empty)* | Optional OpenAI-compatible API key (e.g. Groq `gsk_...`) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible API base URL |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model ID (auto-selected for `gsk_` keys if unset) |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `llama3.2:3b` | Local Ollama endpoint and model |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Local SMTP relay (e.g. Mailpit) |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Allowed frontend origins in development |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend base URL for Vite dev server (relative `/api` in production builds) |

---

## Testing & Verification

```powershell
# Backend tests (33 unit & integration tests)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend tests, type-check, and production build (4 test files / 8 tests)
cd ..\frontend
npx vitest run
npx tsc --noEmit
npm run build

# Repository secret & personal-document scan
cd ..
python backend\scripts\secret_scan.py .
```

---

## Project Structure & Documentation

```text
├── backend/                 # FastAPI app, Beanie models, domain services, collectors, pytest suite
├── frontend/                # React 19 + Vite + TypeScript SPA, Vitest suite
├── data/
│   ├── startups.csv         # 83 curated Indian startups with source_url & email_type
│   └── sample_cv/           # Fictional sample student CV PDF for testing
├── reports/
│   └── email_report.md      # Measured email discovery run & cost-per-1,000 breakdown
├── docs/
│   ├── METHODOLOGY_FINAL.md # Engineering methodology (approach, sourcing, emails, matching, costs, trade-offs)
│   ├── KNOWN_LIMITATIONS.md # Deliverability caveats, validator fallback behavior, v0.2 IMAP design
│   ├── architecture.md      # System architecture diagram
│   └── data_selection.md    # 7 startup inclusion criteria & robots.txt rules
├── Dockerfile               # Optional single-container production build (FastAPI + static React SPA)
├── docker-compose.yml       # Local MongoDB + Mailpit + FastAPI + Vite stack
└── render.yaml              # Optional Render Docker web service blueprint
```
