# Submission Form Answers — FirstNote

Every answer below is written in plain English, stays under **150 words**, and uses verified numbers from `data/startups.csv`, MongoDB, `reports/email_report.md`, and live test runs. Replace the `[ME: ...]` placeholders with your own details before submitting.

---

## 1. Startup database (how many, how sourced, how chosen)

FirstNote includes **83 unique active Indian product startups** (`data/startups.csv`, 0 duplicates, verified Dec 2026): **65** from Y Combinator canonical company pages and **18** non-YC startups from Stellaris Venture Partners portfolio pages, enriched from each company's own public site (`/`, `/about`, `/team`, `/careers`). Both collectors check `robots.txt` before fetching and never scrape LinkedIn or login-gated databases.

Every startup met 7 inclusion rules: live shipped product at its own domain, India-based team (Bengaluru 65, Delhi 7, Mumbai 4, Gurugram 3, Hyderabad 3, Chennai 1), early-to-growth stage (Seed 58, Series A 13, Pre-Seed 10, Series B 2), engineering-led culture, publicly named founder with clickable `source_url`, active within 12 months, and Python/React/AI stack fit. Unknown fields stay blank (`28/83` list education, `20/83` past companies) rather than guessed.

---

## 2. Founder emails (how found, how checked, cost per 1,000)

Email discovery separates published addresses from guesses. First, public emails on each startup's root domain are recorded and typed: **42 public** (`4` `founder_personal`, `4` `team_personal`, `34` `generic_inbox`), leaving `41` blank. Next, `find_emails.py` generates up to 5 standard corporate patterns (`first@`, `first.last@`, etc.) and runs live `dnspython` DNS MX lookups (cached per domain), with an optional local Port-25 `RCPT TO` probe (`smtp_check.py`).

Across **83 founders** (247 candidates in `12.90 s` / `0.155 s/founder`): **82/83 (98.8%)** are usable — `42` public, `3` `smtp_verified` (from a 3-domain local sample), `37` `guessed_mx_ok` (explicitly labeled guesses, never "verified"), and `1` invalid (no MX). Cash cost per 1,000 founders is **`$0.00` (`₹0`)** (`2.59 min` automated MX runtime; real bounce rate on guesses is `NOT MEASURED`).

---

## 3. AI tools used and how

During development, I used **Antigravity** (`[ME: list exact AI model(s) selected in Antigravity]`) to scaffold FastAPI routers, React components, tests, and docs, verifying everything with pytest, Vitest, TypeScript builds, and end-to-end runs.

Inside the app, runtime AI is optional and routed through a single `llm.generate(prompt, schema)` interface: Groq free tier (`openai/gpt-oss-120b`) or local Ollama extracts structured CV facts and drafts `<120`-word outreach emails using only an allow-list of confirmed fact IDs. Founder ranking (100-point score) uses **zero AI** (100% deterministic Python). Every LLM draft passes a deterministic `fact_validator.py` (rejecting unknown IDs, ungrounded colleges/years/numbers, clichés, or >120 words) with 1 retry and automatic fallback to validated deterministic templates—so the whole app also runs with **zero API keys**.

---

## 4. Tech stack

FirstNote is built on the **FARM stack**:
- **Backend**: Python (`3.10+`), FastAPI, Uvicorn, Pydantic v2, Motor + Beanie ODM (MongoDB, 8 collections, 17 custom indexes), `pypdf` & `python-docx` for CV extraction, `dnspython` for live MX lookups, `aiosmtplib` for local SMTP, and `httpx` for LLM/collector calls.
- **Frontend**: React 19, Vite 6, TypeScript 5, Tailwind CSS v4, TanStack Query v5, React Router, and Vitest.
- **Safety & Testing**: Shared-password HMAC token gate protecting all 27 workspace `/api/*` operations, backend-enforced `DEMO_MODE=true` redirecting 100% of sends and Gmail/`mailto:` links to `TEST_EMAIL`, daily send cap (`20/day`), immutable event audit trail, **33 backend pytest tests**, **8 frontend Vitest tests**, and a pre-push secret scanner (`0` findings).

---

## 5. Optional: Beyond the product

To evolve FirstNote beyond a single-student local tool into production:
1. **Automated reply tracking**: Persist a `Message-ID` on sent drafts and run a read-only `aioimaplib` worker matching `In-Reply-To`/`References` headers (ignoring auto-responders) to update tracker stages and analytics automatically.
2. **Scheduled dataset freshness**: Weekly `robots.txt`-compliant refreshes across public Indian accelerator portfolios and public ATS job boards (Greenhouse/Lever/Ashby) to keep hiring signals and founder bios current without scraping gated platforms.
3. **Outcome-driven ranking**: Measure reply rates per connection hook (shared college vs project vs hiring signal) to tune scoring weights empirically.
4. **Multi-tenancy & deliverability**: OAuth2 per-user accounts, per-user DB isolation, Gmail API / SPF+DKIM+DMARC sending, and optional paid verification only for top-ranked `guessed_mx_ok` targets right before sending.

---

## 6. Hours spent

`[ME: e.g., ~XX hours over Y days]`

---

## 7. Portfolio links

- **GitHub Repository**: `[ME: paste GitHub repo URL]`
- **Portfolio / GitHub Profile**: `[ME: paste portfolio / GitHub profile URL]`
- **Demo Video**: `[ME: paste demo video link]`

---

## 8. Anything else

- **Local-run setup (not hosted)**: FirstNote runs locally in under 5 minutes with **zero API keys** and no Docker required (MongoDB + Python venv + `npm run dev`), or via `docker compose up --build`. A clearly fictional sample CV (`data/sample_cv/sample_student_cv.pdf`) is committed so reviewers can test the full workflow immediately without personal data (`APP_PASSWORD` default: `firstnote-demo`).
- **Demo video**: `[ME: paste demo video link]` walks through CV upload, separated fact confirmation, 100-point ranking, fact-highlighted drafts, `DEMO_MODE` test sending, and tracker analytics.
- **Honest limitations**: `37/83` emails are `guessed_mx_ok` (not verified mailboxes; "usable" != "deliverable"), `55/83` founders lack public college data (no LinkedIn scraping), LLM drafts occasionally fall back to templates when strict fact validation rejects drift, and reply tracking is manual (`docs/KNOWN_LIMITATIONS.md`).
