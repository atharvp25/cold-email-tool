# FirstNote — Fact-Grounded Cold Outreach to Indian Startup Founders

**Not hosted; run locally. A demo video link: [ME: paste video link]**

**FirstNote** is a full-stack FARM (`FastAPI` + `React/Vite/TypeScript` + `MongoDB/Beanie`) web app that helps an engineering student discover **83** real early-stage Indian product startups, rank founders deterministically out of `100` from confirmed CV + questionnaire facts, generate `<120`-word outreach drafts strictly grounded in approved fact IDs, and test-send safely with backend-enforced `DEMO_MODE` redirection.

---

## Run It in 5 Minutes (No Docker, No API Keys Required)

**Prerequisites:** MongoDB running locally on `127.0.0.1:27017`, Python `3.10+` (tested on Python `3.10.11` and `3.11.15`), and Node `18+` (tested on Node `22.14.0`).

### 1. Create `.env` (works with zero API keys out of the box)
```powershell
# From the repository root (PowerShell)
Copy-Item .env.example .env
# macOS / Linux: cp .env.example .env
```
Leave `LLM_API_KEY` blank to run in **zero-key mode** (heuristic CV parser + deterministic fact-grounded draft templates). Optionally add a free Groq API key (`gsk_...`) to `LLM_API_KEY` for LLM parsing and drafting.

### 2. Start the Backend & Seed the 83 Indian Startups (Terminal 1)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.import_startups --csv ..\data\startups.csv
.\.venv\Scripts\python.exe -m scripts.find_emails --report ..\reports\email_report.md
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
*(macOS / Linux: replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.)*

### 3. Start the Frontend (Terminal 2)
```powershell
cd frontend
npm install
npm run dev
```

### 4. Open the App & Try the Included Sample CV
1. Open **`http://localhost:5173`** (API docs at `http://localhost:8000/docs`, health check at `http://localhost:8000/api/health`).
2. Click **Open Workspace** and enter the default local demo password from `.env.example`: **`firstnote-demo`** (configured via `APP_PASSWORD`).
3. On `/profile`, upload the included fictional sample CV: **`data/sample_cv/sample_student_cv.pdf`** (Rohan Kulkarni — fictional CS student; safe to test without personal data).
4. Fill the 4 short questionnaire fields, click **Confirm Profile**, then explore `/people`, `/drafts`, `/tracker`, and `/settings`.

### How Zero-Key Mode Works
When `LLM_API_KEY` is empty (with default `LLM_PROVIDER=auto` or `LLM_PROVIDER=template`):
1. **CV parsing** (`resume_parser.py`) uses a deterministic section/regex parser and shows a banner explaining heuristic mode.
2. **Founder ranking** (`matching.py`) is 100% deterministic Python and never calls an LLM.
3. **Draft generation** (`draft_generator.py`) builds validated `<120`-word emails across all 5 templates × 4 tones via deterministic fact-backed templates.

---

## Alternative: Run with Docker Compose

If you have Docker Desktop running, you can start MongoDB, Mailpit (local SMTP inbox on `:8025`), FastAPI, and Vite together:

```bash
cp .env.example .env
docker compose up --build
```
Then seed the database and run email discovery in a second terminal:
```bash
make seed
make emails
```
- **Frontend**: `http://localhost:5173`
- **Backend API & Swagger Docs**: `http://localhost:8000/api/health` · `http://localhost:8000/docs`
- **Mailpit Web Inbox** (catches all local SMTP test sends): `http://localhost:8025`

---

## Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DEMO_MODE` | `true` | Hard backend guard: redirects **every** SMTP send and Gmail/`mailto:` link to `TEST_EMAIL` |
| `TEST_EMAIL` | `demo-student@localhost.test` | Safe inbox receiving redirected test sends when `DEMO_MODE=true` |
| `APP_PASSWORD` | `firstnote-demo` | Shared password for the login screen protecting all `/api/*` workspace routes |
| `SECRET_KEY` | `change-me...` | HMAC secret used to sign session tokens |
| `DAILY_SEND_CAP` | `20` | Hard per-UTC-day send limit enforced in the backend |
| `MONGODB_URL` | `mongodb://localhost:27017/firstnote` | Local MongoDB URI |
| `MONGODB_DB_NAME` | `firstnote` | Database name fallback when omitted from `MONGODB_URL` |
| `LLM_PROVIDER` | `auto` | `auto` \| `openai_compat` \| `ollama` \| `template` (works with **zero** keys) |
| `LLM_API_KEY` | *(empty)* | Optional free hosted key (e.g., Groq `gsk_...`) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | OpenAI-compatible base URL |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model ID (auto-detected for `gsk_` keys if left empty) |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `llama3.2:3b` | Optional local Ollama endpoint and model |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Local SMTP relay (Mailpit or local SMTP sink) |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed frontend origins |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend API origin consumed by React in dev |

---

## Architecture

```mermaid
flowchart LR
    UI["React + Vite + TS + TanStack Query"] <-->|"Typed REST JSON"| API["FastAPI Thin Routers (/api/*)"]
    API --> SVC["Domain Services (Resume, 100pt Matcher, Email Finder, Fact Validator, Mailer, Analytics)"]
    SVC <--> DB[("MongoDB / Beanie (8 Collections, 17 Custom Indexes)")]
    SVC --> LLM["llm.generate(prompt, schema)"]
    LLM --> GROQ["OpenAI-Compat (Groq Free)"]
    LLM --> OLLAMA["Ollama Local"]
    LLM --> TMPL["Zero-Key Template Fallback"]
    SVC -->|"DEMO_MODE=true -> TEST_EMAIL"| MAIL["Local SMTP / Mailpit (:1025) or Demo-Safe Gmail Link"]
```

---

## 5-Minute Demo Script

1. **0:00 – 0:45 | Landing, Login & Health (`/`, `/settings`)**: Open `http://localhost:5173`, sign in with `firstnote-demo`, highlight the top-bar **Demo Safe -> `TEST_EMAIL`** badge, and open `/settings` to show MongoDB connected, **8 collections / 17 custom indexes**, and **83** seeded startups.
2. **0:45 – 1:45 | CV Parsing & Fact Confirmation (`/profile`)**: Upload `data/sample_cv/sample_student_cv.pdf`, save the questionnaire answers, show the two strictly separate cards (**From your CV** vs **From your answers**), edit or remove one fact, and click **Confirm Profile** (matching stays locked until confirmed).
3. **1:45 – 2:45 | Deterministic 100-pt Ranking (`/people`)**: Browse all **83** founders (`82` sendable), filter by `Sendable only`, city, or sector, click the `#1` founder to inspect the 6-part score breakdown, clickable `source_url`, and honest email status badge (`Public · Founder`, `Public · Inbox`, `SMTP Checked`, `Pattern Guess · MX OK`).
4. **2:45 – 4:15 | Fact-Validated Drafts & Demo-Safe Send (`/drafts`)**: Generate drafts for 2–3 founders, hover **Facts Used** to highlight grounded terms inside the `<120`-word email, edit one line (notice approval resets), click **Approve Draft**, then click **Test Send** (or **Open in Gmail (Demo Safe)**) proving `to=` redirects strictly to `TEST_EMAIL`.
5. **4:15 – 5:00 | Tracker, Audit Trail & Honest Trade-Offs (`/tracker`)**: Move a sent card to **Mark Replied**, watch **Reply Rate %** update live, inspect the immutable **Audit Trail**, and summarize `reports/email_report.md` (`82/83` usable at `$0.00` cash cost; see `docs/KNOWN_LIMITATIONS.md` for why "usable" is not "deliverable").

---

## What Is Real vs Demo

| Capability | Real in FirstNote | Demo / Guarded by Design |
| :--- | :--- | :--- |
| Startup & founder DB | **83** real active Indian startups (**65** YC + **18** Stellaris VP) with live domains & exact `source_url` (`0` duplicates) | Static CSV snapshot refreshed manually via `import_startups.py` |
| Email discovery | **42** published root-domain emails (`4 founder_personal`, `4 team_personal`, `34 generic_inbox`) + live `dnspython` MX checks (**82/83** usable in `12.90 s`) + `3` local Port-25 `RCPT TO` checks | **37** pattern guesses explicitly labeled `Pattern Guess · MX OK` (never "verified"); real bounce rate is `NOT MEASURED` |
| CV parsing & drafts | Real `pypdf`/`python-docx` parsing, optional Groq LLM (`openai/gpt-oss-120b`), strict `fact_validator.py`, and zero-key deterministic fallback | Fictional sample CV committed at `data/sample_cv/sample_student_cv.pdf` (real CVs stay git-ignored in `samples/`) |
| Email delivery | Real `aiosmtplib` client + Mailpit capture + prefilled Gmail/`mailto:` compose links | **`DEMO_MODE=true`** redirects 100% of sends and compose links to `TEST_EMAIL` (enforced in backend, cannot be bypassed from request body) |
| Reply tracking | Real 9-stage MongoDB pipeline, immutable `events` audit trail, and live analytics | Manual **Mark Replied** button (automated IMAP polling design documented in `docs/KNOWN_LIMITATIONS.md`) |

---

## Running Tests & Secret Scan

```powershell
# Backend unit & integration tests (33 tests)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend tests, TypeScript check, and production build (4 test files / 8 tests)
cd ..\frontend
npx vitest run
npx tsc --noEmit
npm run build

# Pre-push secret scan (blocks .env, API keys, and any non-sample PDF/DOCX)
cd ..
python backend\scripts\secret_scan.py .
```

---

## Documentation Index

| Document | Purpose |
| :--- | :--- |
| [`docs/HOW_IT_WORKS.md`](docs/HOW_IT_WORKS.md) | Plain English + Marathi beginner walkthrough, glossary, deep dives, and 20 viva Q&As |
| [`docs/METHODOLOGY_FINAL.md`](docs/METHODOLOGY_FINAL.md) | 9-section engineering methodology covering sourcing, emails, matching, AI, costs, and trade-offs |
| [`docs/FORM_ANSWERS.md`](docs/FORM_ANSWERS.md) | Concise (<150-word) submission form answers |
| [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md) | Honest limitations, email deliverability caveats, validator fallback behavior, and v0.2 IMAP design |
| [`docs/architecture.md`](docs/architecture.md) | System architecture diagram |
| [`docs/data_selection.md`](docs/data_selection.md) | 7 startup inclusion criteria, `robots.txt` rules, and zero-hallucination data rules |
| [`reports/email_report.md`](reports/email_report.md) | Measured email discovery run (`82/83` usable, `0.155 s/founder`, cost-per-1,000 table) |

---

## Optional Deployment (Not Used for This Submission)

This submission is evaluated **locally** (not hosted). The repository retains untouched optional deployment files (`Dockerfile`, `render.yaml`, `frontend/vercel.json`, `frontend/netlify.toml`) from earlier prototyping. If someone later chooses to deploy on Render Free + MongoDB Atlas M0, set `MONGODB_URL`, `DEMO_MODE=true`, `TEST_EMAIL`, `APP_PASSWORD`, and optional `LLM_API_KEY` in the Render dashboard only — never commit secrets. Note that Render Free blocks outbound SMTP (`25`/`465`/`587`) and sleeps after 15 minutes of inactivity.
