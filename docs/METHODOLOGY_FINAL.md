# FirstNote — Engineering Methodology

## Approach

Engineering students sending cold emails to startup founders usually fail in one of two ways: sending generic copy-paste blasts that get ignored, or using an unconstrained LLM that invents credentials, fake alumni ties, or exaggerated project metrics. **FirstNote** is designed around four engineering rules to avoid both failure modes:

1. **Human-confirmed facts only**: CV extraction (`fromResume`) and questionnaire answers (`fromAnswers`) are stored and displayed separately. Every fact can be edited or soft-removed, and founder matching stays locked until the student explicitly clicks **Confirm Profile**.
2. **Deterministic ranking, constrained LLM writing**: Ranking 83 founders out of 100 runs in pure Python (`matching.py`) with zero LLM calls, so every point is explainable and reproducible. An LLM is used only for structured CV extraction and drafting prose from an allow-list of confirmed fact IDs, followed by a strict deterministic validator (`fact_validator.py`) and a zero-key template fallback.
3. **Zero-cost and zero-key runnable**: The full application runs locally on free, open-source software (FastAPI, React, MongoDB, `dnspython`, `pypdf`) with zero API keys required.
4. **Hard backend safety (`DEMO_MODE=true`)**: Every outbound SMTP send and Gmail/`mailto:` compose link is rewritten in the backend to `TEST_EMAIL`, cannot be overridden by request payloads, and is gated behind manual draft approval plus a daily send cap (`20/day`).

---

## Data sourcing

FirstNote uses its own curated dataset of **83 active Indian product startups** (`data/startups.csv`, `0` duplicate domains, verified on `2026-12-06`). Each startup was included only if it met 7 explicit rules (`docs/data_selection.md`): a real shipped product at its own domain, an India-based engineering or founding team, early-to-growth stage (Seed `58`, Series A `13`, Pre-Seed `10`, Series B `2`), engineering-led culture, publicly named founders, active in the past 12 months, and technical fit for a Python/React/AI student.

- **Sources**: **65** startups from Y Combinator canonical company pages (`ycombinator.com/companies/<slug>`) and **18** non-YC startups from Stellaris Venture Partners portfolio pages (`stellarisvp.com/portfolio/<slug>`), enriched only from each startup's own public website (`/`, `/about`, `/team`, `/careers`, `/contact`).
- **Compliance & hygiene**: Both collectors (`collect_startups.py`, `collect_nonyc_startups.py`) parse `robots.txt` via `urllib.robotparser` before requesting any page and enforce polite request delays. LinkedIn and login-gated databases (Crunchbase Pro, PitchBook, Tracxn) are strictly excluded and rejected at import time (`import_startups.py`).
- **Geography**: Bengaluru (`65`), Delhi (`7`), Mumbai (`4`), Gurugram (`3`), Hyderabad (`3`), and Chennai (`1`).
- **Honest blanks**: Missing fields are left empty rather than guessed or scraped from gated sites. Every row has `city` and a clickable `source_url` (`83/83`), `65/83` (`78.3%`) list `team_size`, `34/83` (`41.0%`) list a public `hiring_signal`, `28/83` (`33.7%`) list founder `education`, and `20/83` (`24.1%`) list `past_companies`.

---

## Email-finding method

Email discovery runs in two strictly separated stages so verified public emails are never confused with pattern guesses:

1. **Public site discovery (`data/startups.csv`)**: Only addresses explicitly published on the startup's own root domain are recorded in `public_email` and classified in `email_type`:
   - `founder_personal`: **4** (`4.8%`) — matches the listed founder's name.
   - `team_personal`: **4** (`4.8%`) — personal mailbox of another teammate or co-founder on the root domain.
   - `generic_inbox`: **34** (`41.0%`) — role/team inboxes (`founders@`, `hello@`, `careers@`, `team@`).
   - `blank`: **41** (`49.4%`) — no public email found on allowed pages.
2. **Pattern generation + live DNS MX checks (`backend/scripts/find_emails.py`)**: For founders without a public email (and as secondary candidates), `email_finder.py` generates up to 5 standard corporate patterns (`first@`, `first.last@`, `flast@`, `firstl@`, `last@`) and validates domain mail routing via live `dnspython` MX queries (cached per domain). An optional local script (`smtp_check.py`) performs polite Port-25 `RCPT TO` and catch-all checks without ever sending an email body.

**Measured results (`reports/email_report.md`, 247 candidates across 83 founders in `12.90 s` / `0.155 s/founder`):**
- `public`: **42** (`50.6%`) — `4` `founder_personal`, `4` `team_personal`, `34` `generic_inbox`
- `guessed_mx_ok`: **37** (`44.6%`) — pattern guess on a valid-MX domain (**never labeled verified**)
- `smtp_verified`: **3** (`3.6%`) — verified via a small 3-domain local Port-25 `RCPT TO` sample (which also rejected 12 invalid variants)
- `catch_all`: **0** (`0.0%`) · `invalid`: **1** (`1.2%`, no MX) · `unknown`: **0** (`0.0%`)
- **MX infrastructure**: Google Workspace (`77`), Microsoft 365 (`3`), AWS SES (`1`), Custom (`1`), No MX (`1`).

**Important caveat**: `82 / 83 (98.8%)` "usable" means *either a published address or a pattern guess on a valid-MX domain* — it is **not** a 98.8% deliverability guarantee. Confirming MX records proves the domain accepts email, not that a specific personal mailbox exists; actual bounce rates on the 37 `guessed_mx_ok` candidates are `NOT MEASURED`.

---

## Matching and personalisation

**Deterministic 100-point ranking (`matching.py`)**: Every founder is scored transparently across six buckets using only confirmed student facts and database fields:
- Shared college / university: **25 pts**
- Shared past company: **20 pts**
- Role fit (target roles vs founder role / hiring signal): **20 pts**
- Domain & technical skills overlap: **15 pts**
- Stage & city alignment: **10 pts**
- Hiring signal & data quality (minus `-3` / `-6` freshness penalties after 180 / 365 days): **10 pts**

Founders marked `doNotContact` or lacking a usable email are automatically excluded from the `Sendable` filter (`82/83` sendable).

**Fact-grounded drafting & validation (`draft_generator.py`, `fact_validator.py`)**:
1. The backend builds a closed JSON allow-list of `allowedFacts` (confirmed student facts + founder/startup DB facts, each with a unique ID).
2. The LLM receives ONLY that allow-list and must return strict JSON (`subject`, `body`, `usedFactIds`, `sharedConnectionFactId`, `cta`).
3. `fact_validator.py` checks every output deterministically: all `usedFactIds` exist in `allowedFacts`, body is `<=120` words, no ungrounded colleges/years/numbers appear, no generic AI clichés ("I hope this email finds you well", "synergy", etc.), and the CTA ask is present in the body (appended cleanly if omitted from `body`).
4. If validation fails, the generator retries once with the exact validator errors. If the retry also fails (or on API timeout / HTTP 429 / zero-key mode), it falls back to a deterministic fact-backed template (`template_fallback`).

**Honest validation performance**: The LLM does not always pass strict validation. In live tests with Groq `openai/gpt-oss-120b`, `2/3` drafts passed via LLM (`1/3` fell back to template) on one student CV, and `0/3` passed via LLM (`3/3` fell back cleanly to valid `62–69`-word templates) on the committed fictional sample CV (`data/sample_cv/sample_student_cv.pdf`).

---

## Tools and AI used

- **Development (coding assistant)**: Built with Antigravity (`[ME: list exact AI model(s) selected in Antigravity]`) for scaffolding routers, React components, tests, and documentation, with all generated code verified via pytest, Vitest, TypeScript builds, and live end-to-end runs.
- **Runtime AI (optional)**: OpenAI-compatible JSON-mode client (`openai_compat.py`) configured for Groq free tier (`openai/gpt-oss-120b`), plus a local Ollama adapter (`ollama.py`) and zero-key deterministic fallbacks (`resume_parser.py` heuristic parser + `template_fallback.py`). All LLM calls go through a single interface: `llm.generate(prompt, schema)`.
- **Open-source libraries**: `FastAPI`, `Uvicorn`, `Motor`, `Beanie`, `Pydantic v2`, `httpx`, `dnspython`, `pypdf`, `python-docx`, `aiosmtplib`, `pytest`; `React 19`, `Vite 6`, `TypeScript 5`, `Tailwind CSS v4`, `TanStack Query v5`, `Vitest`.

---

## Tech stack and architecture

FirstNote uses the **FARM stack** (`FastAPI` + `React/Vite/TypeScript` + `MongoDB/Beanie`):
- **Frontend (`frontend/`)**: Responsive SPA with Landing, Password Login Gate, Profile (CV upload + separated CV/Answer fact review), Ranked People table + slide-over Founder Drawer, 3-pane Drafts editor with live fact-hover highlighting, 9-stage Kanban Tracker + Audit Trail, and Settings health view.
- **Backend (`backend/`)**: Thin FastAPI routers (`/api/*`) calling focused service modules. All **27** protected `/api/*` operations enforce `Depends(verify_access_token)` (only `GET /api/health` and `POST /api/auth/login` are public), verified by automated OpenAPI-wide tests (`33` pytest tests, `8` Vitest tests, `0` secret scan findings).
- **Database (`MongoDB` via `Motor` + `Beanie`)**: 8 collections (`users`, `profiles`, `startups`, `people`, `emailCandidates`, `drafts`, `events`, `notes`) with **17 custom indexes**. MongoDB fits semi-structured resume facts, nested score breakdowns, draft revision histories, and immutable event logs without rigid multi-table joins.
- **Safety & mail**: `demo_mode.py` + `mailer.py` enforce approval, daily send cap (`20/day`), and unconditional `DEMO_MODE=true` redirection to `TEST_EMAIL` for both `aiosmtplib` and prefilled Gmail/`mailto:` links.

---

## Costs

Every component in FirstNote runs at **`$0.00` (`₹0`) cash cost**:

| Stage / Component | Cash Cost (per 1,000 founders) | Time / Compute (per 1,000 founders) | Key Limits |
| :--- | :--- | :--- | :--- |
| Public startup collection (`collect_startups.py`) | **$0.00 (₹0)** | `NOT MEASURED` (~60–75 min polite crawl + manual spot-check) | `robots.txt` rules + `0.2 s` polite delay |
| Pattern gen + DNS MX (`find_emails.py`) | **$0.00 (₹0)** | **2.59 min** (`0.155 s × 1,000` measured) | Public DNS resolver qps; cached per domain |
| Optional Port-25 `RCPT TO` (`smtp_check.py`) | **$0.00 (₹0)** | `NOT MEASURED` (3-domain local sample; full 1,000 ≈ 25+ min) | Port 25 blocked on cloud hosts & many ISPs; catch-alls/greylisting |
| Runtime LLM (Groq free tier or zero-key fallback) | **$0.00 (₹0)** | ~3–5 s per draft (Groq) / `<10 ms` (template) | Groq free-tier rate limits (automatic retry + template fallback) |
| Local hosting & DB (MongoDB + Vite + Uvicorn) | **$0.00 (₹0)** | Local laptop resources | Submitted for local run (not cloud-hosted) |

---

## Limitations and trade-offs

1. **Email verification gap**: `37/83` founders rely on `guessed_mx_ok` patterns whose real bounce rate is `NOT MEASURED`; `34/83` public emails are generic role inboxes (`founders@`, `hello@`) rather than direct personal founder addresses.
2. **Sparse public founder bios**: Because LinkedIn is never scraped, `55/83` founders lack `education` and `63/83` lack `past_companies`, limiting shared-alumni and shared-company matches to founders with rich public listings.
3. **Strict validator vs LLM fluency**: Rejecting any ungrounded year, college, or cliché keeps drafts truthful, but causes frequent fallbacks to simpler deterministic templates when the LLM drifts.
4. **Manual reply tracking & single-user auth**: Replies are logged manually via **Mark Replied** rather than Gmail OAuth/IMAP polling (design documented in `docs/KNOWN_LIMITATIONS.md`), and auth uses one shared password (`APP_PASSWORD`) rather than multi-tenant accounts.
5. **Digital CVs only & local run**: Scanned image-only PDFs are rejected (no OCR), and the app is evaluated locally rather than on a hosted server.

---

## Beyond the product

If extended past a single-student local prototype into a real multi-student product, four upgrades would deliver the highest leverage:

1. **Automated reply detection via read-only IMAP**: Persist a deterministic `Message-ID` on each sent draft and run an `aioimaplib` worker matching `In-Reply-To`/`References` headers (filtering auto-responders) to update tracker stages and reply-rate analytics automatically.
2. **Scheduled dataset freshness & multi-source enrichment**: Run weekly `robots.txt`-compliant checks across Indian accelerators (Antler India, Surge public directories, company `/careers` RSS/ATS feeds like Greenhouse/Lever/Ashby public boards) to keep hiring signals and founder bios fresh without touching gated platforms.
3. **Feedback-driven template & hook learning**: Track which connection hooks (shared college vs engineering project vs hiring signal) and email structures earn real replies across anonymized cohorts, feeding those priors into ranking weights.
4. **Production multi-tenancy & deliverability**: Replace shared-password auth with OAuth2/JWT per-user tenants, isolate per-user profiles/drafts by `userId`, use transactional SMTP/Gmail API send-as with SPF/DKIM/DMARC alignment, and add optional paid email-verification APIs only for top-ranked `guessed_mx_ok` targets right before sending.
