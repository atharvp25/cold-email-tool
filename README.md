# FirstNote — Fact-Grounded Cold Outreach to Indian Startup Founders

**FirstNote** helps an engineering student discover early-stage Indian product startups, rank founders deterministically (out of 100) from verified CV + preference facts, draft concise <120-word emails citing only approved fact IDs, and test-send safely with backend `DEMO_MODE` redirection.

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
- **Mailpit Web Inbox**: `http://localhost:8025` (SMTP on `:1025`)
- **Seed 83 Verified Indian Startups (65 YC + 18 Non-YC)**: `make seed`

### Option B: Local Native Run (Zero Keys Required)
```bash
# 1. Backend (Python 3.11 + local MongoDB on :27017)
cd backend
python -m scripts.import_startups --csv ../data/startups.csv
uvicorn app.main:app --reload --port 8000

# 2. Frontend
cd frontend
npm install
npm run dev
```

---

## Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DEMO_MODE` | `true` | Hard backend guard: redirects **every** email & prefilled compose link to `TEST_EMAIL` |
| `TEST_EMAIL` | `demo-student@localhost.test` | Safe inbox receiving redirected test emails when `DEMO_MODE=true` |
| `APP_PASSWORD` | `firstnote-demo` | Shared password gate for the single demo student user |
| `SECRET_KEY` | `change-me...` | HMAC key used to sign session tokens |
| `DAILY_SEND_CAP` | `20` | Maximum outbound emails allowed per UTC day |
| `MONGODB_URL` | `mongodb://localhost:27017/firstnote` | Local MongoDB or MongoDB Atlas M0 connection string |
| `MONGODB_DB_NAME` | `firstnote` | Fallback database name if omitted from `MONGODB_URL` |
| `LLM_PROVIDER` | `auto` | `auto` \| `openai_compat` \| `ollama` \| `template` (works with **zero** keys) |
| `LLM_API_KEY` | *(empty)* | Optional free hosted key (e.g., Groq `gsk_...` free tier) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible API base URL |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model name for OpenAI-compatible provider |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama endpoint |
| `OLLAMA_MODEL` | `llama3.2:3b` | Local Ollama model |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Local Mailpit or SMTP relay |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed frontend origins |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend origin used by the React client |

---

## Architecture

```mermaid
flowchart LR
    UI["React + Vite + TS + TanStack Query"] <-->|"Typed REST JSON"| API["FastAPI Thin Routers"]
    API --> SVC["Domain Services (Matching, Fact Validator, Demo Guard)"]
    SVC <--> DB[("MongoDB / Beanie (8 Indexed Collections)")]
    SVC --> LLM["llm.generate(prompt, schema)"]
    LLM --> GROQ["OpenAI-Compat (Groq Free)"]
    LLM --> OLLAMA["Ollama Local"]
    LLM --> TMPL["Deterministic Template Fallback"]
    SVC -->|"DEMO_MODE -> TEST_EMAIL"| MAIL["Mailpit (:1025) / Safe Gmail Link"]
```

---

## Repository Structure & Plain-English File Guide

```text
cold-email-tool/
├── README.md
├── CHANGELOG.md
├── docker-compose.yml         # Runs mongo, mailpit, backend, and frontend together
├── Makefile                   # Shortcuts: make dev, make test, make seed, make emails, make secrets
├── .env.example               # Safe template with zero real keys
├── samples/                   # Git-ignored local drop folder for your real PDF/DOCX CV
├── backend/
│   ├── app/
│   │   ├── main.py            # Creates FastAPI app, configures CORS, connects MongoDB on startup
│   │   ├── core/
│   │   │   ├── config.py      # Reads .env safely and resolves zero-key LLM fallbacks
│   │   │   ├── demo_mode.py   # Hard backend safety guard redirecting all sends to TEST_EMAIL
│   │   │   └── security.py    # Shared-password HMAC token check for single-user access
│   │   ├── db/
│   │   │   ├── mongo.py       # Async Motor + Beanie initialization and demo user bootstrap
│   │   │   └── indexes.py     # Inspects and verifies MongoDB indexes across all 8 collections
│   │   ├── models/            # Beanie Document classes (users, profiles, startups, people, emailCandidates, drafts, events, notes)
│   │   ├── schemas/           # Strict Pydantic schemas (common.py, profile.py, people.py, drafts.py)
│   │   ├── routers/           # Thin HTTP route handlers (health.py, auth.py, profile.py, people.py, drafts.py)
│   │   ├── services/
│   │   │   ├── resume_parser.py   # PDF/DOCX text extractor + LLM structured parser + regex fallback
│   │   │   ├── matching.py        # Deterministic 100-pt founder ranking engine (zero LLM)
│   │   │   ├── email_finder.py    # Pattern generator + cached dnspython MX lookup
│   │   │   ├── fact_validator.py  # Rejects unknown IDs, >120w, ungrounded numbers/colleges, AI slop
│   │   │   ├── draft_generator.py # Allowed-fact-only LLM generator (1 retry -> template fallback)
│   │   │   └── mailer.py          # Approval gate + daily cap + DEMO_MODE redirect + aiosmtplib
│   │   └── llm/               # Unified llm.generate(prompt, schema) across Groq, Ollama, and templates
│   ├── scripts/
│   │   ├── collect_startups.py       # Polite robots.txt-checking collector for YC Indian startups
│   │   ├── collect_nonyc_startups.py # Polite collector for Peak XV & Stellaris non-YC Indian startups + email_type
│   │   ├── import_startups.py        # Validates CSV, deduplicates domains, rejects LinkedIn, seeds MongoDB
│   │   ├── find_emails.py            # Phase 4 DNS MX email discovery + measured reports/email_report.md
│   │   ├── smtp_check.py             # Optional polite Port-25 RCPT TO & catch-all probe (never sends body)
│   │   └── secret_scan.py            # Blocks leaked keys, .env files, or personal CVs before git push
│   └── tests/                 # Pytest suite (demo guard, CSV validation, resume parser, 100-pt matching)
├── frontend/
│   └── src/                   # React + TypeScript + Tailwind UI (Onboarding fact editor, 3-col People table & drawer)
├── data/
│   ├── startups.csv           # 83 verified Indian startups (65 YC + 18 Non-YC) with email_type
│   └── README.md              # Column definitions and sourcing hygiene
├── reports/                   # Measured email discovery reports
└── docs/
    ├── data_selection.md      # 7 inclusion rules and robots.txt discipline
    └── architecture.md        # System Mermaid diagram
```

---

## Pre-Push Secret Scan Checklist

Before every `git push`, verify zero secrets, `.env` files, or personal CVs exist in Git:
```bash
python backend/scripts/secret_scan.py .
# Optional if gitleaks is installed:
gitleaks detect --source . -v
```

