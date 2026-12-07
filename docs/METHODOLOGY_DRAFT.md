# Methodology Draft — FirstNote

> Note: Items marked `[ME: ...]` require your final confirmation, personal timing measurement, or deployed URL before submission.

## Approach

FirstNote was built around one core constraint: **cold outreach for an engineering student should never invent facts, inflate shared connections, or spam real founders.** Rather than building an automated email blaster or letting an LLM freely rewrite a student's resume into generic flattery, every step in the pipeline separates **deterministic verification** from **constrained language generation**:

1. **Public-sourced startup data first**: Collect real, active, early-stage Indian product startups with exact `source_url` provenance and leave unknown fields empty (`null`) rather than guessing.
2. **Human-confirmed student fact graph**: Extract structured facts from a PDF/DOCX CV and a short questionnaire, keep them in two separate editable panels (*From your CV* and *From your answers*), and refuse to compute personalized rankings until the student explicitly clicks **Confirm**.
3. **Deterministic 100-point ranking (zero LLM)**: Rank founders transparently across six auditable buckets so every single point shows a plain-English reason.
4. **Closed-world draft generation + hard validator**: Pass *only* a JSON array of approved `AllowedFact` IDs to `llm.generate(prompt, schema)`, reject any hallucinated IDs, numbers, colleges, companies, or AI clichés, retry once, and fall back to deterministic templates when zero API keys are configured.
5. **Backend-enforced demo safety**: `DEMO_MODE=true` is enforced in `backend/app/core/demo_mode.py` so both `aiosmtplib` sends and prefilled Gmail/`mailto:` compose links redirect strictly to `TEST_EMAIL`.

## Data sourcing

- **Selection criteria** (documented in `docs/data_selection.md`): live shipped software product, India-based engineering hub (`Bengaluru`, `Mumbai`, `Delhi`, `Gurugram`, `Noida`, `Chennai`, `Hyderabad`, `Pune`), early-to-growth stage (`Pre-Seed`, `Seed`, `Series A`, team size under ~150), visible founder on an allowed public page, active resolving website (`HTTP 200`), and stack relevance for a Python/FastAPI/React/LLM student.
- **Compliance & `robots.txt` discipline**:
  - LinkedIn (`linkedin.com`) and login-gated databases (`crunchbase.com`, `pitchbook.com`, `tracxn.com`) are strictly forbidden and rejected at import time by `backend/scripts/import_startups.py`.
  - Both collector scripts (`collect_startups.py` and `collect_nonyc_startups.py`) parse each target domain's `robots.txt` with `urllib.robotparser.RobotFileParser` before every HTTP request. This check caught that `ycombinator.com/robots.txt` disallows `/companies?*` query URLs while allowing canonical `/companies/<slug>` profile pages under `Allow: /`.
  - Non-YC Indian startups were collected from Stellaris Venture Partners (`stellarisvp.com/portfolio/*`), cross-checked against all YC domains to ensure zero overlap.
- **Final measured dataset (`data/startups.csv`)**:
  - **83 unique-domain Indian startups** (`65` from YC canonical profiles + `18` non-YC from Stellaris VP Portfolio; `0` rows rejected on final import).
  - During collection, unreachable sites (`10`), oversized/non-India listings (`7`), and app-store redirects (`play.google.com`) were dropped automatically, and HTML-escaped junk addresses (`1-hello@`, `u003erefunds@`, `customer.support@`, `service@`) were caught during manual inspection and cleaned out.
  - Every row includes an explicit `email_type` classification: **`34` `generic_inbox`**, **`4` `founder_personal`** (matching the listed founder's own name), **`4` `team_personal`** (personal mailbox of another teammate/co-founder on the company domain), and **`41` `blank`** (never guessed inside `startups.csv`).
  - `[ME: confirm your personal spot-check notes from inspecting the 10 random rows and any manual edits you made.]`

## Email-finding method

Implemented in `backend/app/services/email_finder.py`, `backend/scripts/find_emails.py`, and `backend/scripts/smtp_check.py`:

1. **Published page email first (`status="public"`)**: If the company's own public website (`/`, `/about`, `/contact`, `/careers`) publishes an address on its root domain and the domain has live DNS MX records, keep it as `method="public_page"`, `status="public"`, tagged with `emailType` (`founder_personal`, `team_personal`, or `generic_inbox`).
2. **Pattern generation (`method="pattern_guess"`)**: For the remaining founders without a published email, generate up to 5 standard patterns on the company's root domain: `first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@` (single-name founders generate only `first@` so invalid dotted addresses never occur).
3. **Syntax + live DNS MX (`dnspython`)**: Verify RFC-lite syntax and resolve live DNS `MX` records (rejecting RFC 7505 Null MX `0 .` and `NXDOMAIN`). Valid-MX guesses receive `status="guessed_mx_ok"` and are displayed in the UI as **`Pattern Guess · MX OK`** — never labeled "verified".
4. **Optional local Port-25 `RCPT TO` probe (`smtp_check.py`)**: Run separately only when outbound TCP Port 25 is open, using polite `1.5s` delays, testing a random non-existent address first to detect catch-all servers (`status="catch_all"`), and issuing `EHLO` -> `MAIL FROM:<>` -> `RCPT TO` -> `QUIT` without ever sending `DATA` or an email body. When Port 25 is blocked, the script records `smtp=None` honestly.
5. **Measured results (`reports/email_report.md`)**:
   - **83** founders processed in **12.90 seconds** (**`0.155s / founder`** on latest re-run; `8.08s` / `0.097s` on warm DNS cache).
   - **`82 / 83` (`98.8%`)** usable email candidates: **`42` `public`** (`4 founder_personal`, `4 team_personal`, `34 generic_inbox`), **`3` `smtp_verified`** (from a polite 3-domain local Port-25 sample that also rejected `12` invalid variants via `550`), **`37` `guessed_mx_ok`**, and **`1` `invalid`** (domain lacked valid MX).
   - `[ME: confirm whether you ran smtp_check.py across additional domains on your local network and update counts if re-run.]`

## Matching and personalisation

- **Deterministic 100-point matching (`backend/app/services/matching.py`, zero LLM)**:
  - **Sector interest overlap (0–25)**: Exact multi-sector match (`25`), single-sector match (`18`), or project/interest keyword overlap (`10`).
  - **Skill / tech overlap (0–25)**: Matches confirmed skills, projects, experience, and target roles across five engineering capability families (`Python/FastAPI`, `React/TypeScript`, `LLM/Applied AI`, `Developer Tools & APIs`, `Databases & Cloud Infra`) against startup description, engineering angle, and active hiring signal.
  - **Shared college or past company (0–20)**: Strict normalized matching (e.g., `IIT Delhi` == `IITD`) against verbatim founder education and prior employers — zero fuzzy guesses or false familiarity.
  - **City or remote fit (0–10)**: Target hub (`10`), hometown (`10`), or remote preference (`6`).
  - **Stage / team size fit (0–10)**: Preferred stage match (`7`) plus compact-team founder accessibility bonus (`+3` for `<= 35` people).
  - **Data quality & freshness (0–10)**: Rewards verified source URL, founder bio, hiring/team metadata, and public/usable email, minus explicit penalties for stale records (`-3` at >180 days, `-6` at >365 days) or missing size/hiring signals (`-1`).
  - **Sendable gate**: Any founder marked `doNotContact=True` or lacking a usable email status is excluded from `sendable` and blocked from bulk draft generation.
- **Fact-grounded personalisation (`draft_generator.py` + `fact_validator.py`)**:
  - Draft generation takes **only** the closed JSON list of `AllowedFact` objects (never raw resume text) and enforces a strict Pydantic `DraftLLMOutput` schema (`subject`, `body`, `usedFactIds`, `sharedConnectionFactId`, `cta`).
  - `fact_validator.py` rejects unknown fact IDs, hallucinated numbers/colleges/employers, bodies over `120` words, missing `15–20 min` low-friction asks, missing startup specificity, AI branding, flattery clichés, and false familiarity. On failure it retries once with exact validator feedback, then falls back to deterministic templates across 5 templates × 4 tones.
  - Tested live on `[ME: confirm using your own CV / samples/SDE_Resume_NOV.pdf]`: parsed cleanly via Groq LLM (`method="llm"`), ranked 83 startups (`82` sendable), and generated 3 validated drafts (`2/3` passed live Groq LLM directly at `61` and `79` words; 3rd cleanly used deterministic template fallback at `64` words).

## Tools and AI used

- **Coding & architecture assistance**: Built interactively with Antigravity AI coding assistant (using Gemini models) across Phases 0–8 for boilerplate generation, FastAPI/React component authoring, collector/validator scripts, and pytest/Vitest test writing.
- **What was hand-checked vs AI-generated**:
  - **AI-assisted**: Initial FastAPI/Beanie models, React/Tailwind UI views, regex/heuristic parsers, unit test scaffolding, and documentation drafts.
  - **Verified / hand-checked**: Live `robots.txt` rules on YC and Stellaris VP; caught and cleaned real-world HTML scraping artifacts (`play.google.com` redirect, `u003erefunds@`, `1-hello@`, `customer.support@`, `service@`, multi-line Stellaris founder names); separated non-founder personal emails into `team_personal`; queried live Groq `/models` when `llama-3.3-70b-versatile` returned `404` and updated to active `openai/gpt-oss-120b`; verified `pytest` (`31 passed`), `vitest` (`8 passed`), `tsc --noEmit`, `vite build`, `secret_scan.py`, and live CV -> draft -> wire SMTP demo-redirect flow.
  - `[ME: add any manual checks you performed in the browser UI, your own spot-check impressions, and whether you edited any generated code directly.]`
- **Runtime LLM inside the app**: Single interface `llm.generate(prompt, schema)` supporting Groq free tier (`openai/gpt-oss-120b`), local Ollama (`llama3.2:3b`), and zero-key deterministic fallback (`template_fallback`).

## Tech stack and architecture

- **FARM stack monorepo**:
  - **Backend**: FastAPI (Python `3.11`, async), Motor + Beanie ODM, strict Pydantic v2 schemas, `pypdf`, `python-docx`, `dnspython`, `aiosmtplib`, `httpx`, `beautifulsoup4`.
  - **Frontend**: React 18, Vite 6, TypeScript (strict), Tailwind CSS v4, shadcn-style UI primitives (`lucide-react`, `cva`, `tailwind-merge`), TanStack Query v5, React Router v6, Vitest.
  - **Database**: MongoDB with **8 collections** (`users`, `profiles`, `startups`, `people`, `emailCandidates`, `drafts`, `events`, `notes`) and **17 custom indexes** (including unique domain, unique `(startupId, name)`, unique `(personId, address)`, and audit-trail time indexes).
  - **Local dev & free hosting**: Docker Compose (`mongo`, `mailpit`, `backend`, `frontend`) + `Makefile` locally; Vercel/Netlify (frontend) + Render Free (backend, `render.yaml`) + MongoDB Atlas M0 (database) in production.

## Costs

Every tool and service used in FirstNote is **$0.00 (₹0)** on free/open-source tiers:

| Cost Component | Cash Cost (83 Founders) | Cash Cost (per 1,000 Founders) | Time / Operational Limit |
| :--- | :--- | :--- | :--- |
| Public startup collection (`httpx` + `robotparser`) | `$0.00` | `$0.00` | ~6 min for 83 (~60–75 min polite crawl per 1,000 + `[ME: manual spot-check minutes]`) |
| Email patterns + DNS MX (`dnspython`) | `$0.00` | `$0.00` | Measured **`0.155s/founder`** (`2.59 min` automated per 1,000; `0.097s` warm cache) |
| Optional Port-25 `RCPT TO` (`smtp_check.py`) | `$0.00` | `$0.00` | Polite `1.5s`/probe (`~25+ min`/1,000; requires unblocked Port 25) |
| LLM parsing & drafting (Groq free tier / Ollama / Template) | `$0.00` | `$0.00` | Groq free-tier RPM/RPD limits; automatic 429 retry + zero-key template fallback |
| Hosting (Vercel/Netlify + Render Free + Atlas M0) | `$0.00` | `$0.00` | Atlas M0 `512 MB` storage; Render free cold starts (~30s) & blocked outbound SMTP |
| Student review & approval time | `$0.00` | `$0.00` | `[ME: estimate your review minutes per 20-founder daily batch]` |

## Limitations and trade-offs

Full details live in `docs/KNOWN_LIMITATIONS.md`. Key trade-offs:
- **No paid email enrichment APIs (Apollo/Hunter/Clearbit)**: Pattern guesses with valid MX (`37/83`) are useful signals but cannot guarantee mailbox deliverability without SMTP verification or an actual send; catch-all domains further limit Port-25 certainty.
- **Outbound SMTP blocked on free cloud hosts (Render)**: Solved pragmatically with a first-class **"Open in Gmail (Demo Safe)"** prefilled compose link (still redirected to `TEST_EMAIL` in `DEMO_MODE=true`) plus a **"Mark as Sent"** button, while retaining `aiosmtplib` + Mailpit for local testing.
- **Manual reply tracking**: Automated inbox polling (IMAP/Gmail OAuth) is intentionally out of scope for a zero-credential 2-day build; a manual **Mark Replied** button updates tracker stages and analytics immediately, and `KNOWN_LIMITATIONS.md` outlines the `Message-ID` / `In-Reply-To` IMAP polling design.
- **Single-user shared password & static CSV refresh**: Keeps auth simple and auditable for a student assignment without OAuth/billing complexity; refreshing startup data is an explicit CLI step (`make seed && make emails`) rather than a background scraper daemon.

## Beyond the product

Ideas that extend FirstNote beyond a standard cold-email tool while staying strictly ethical and grounded:
1. **GitHub & Technical Changelog Hook Finder**: Instead of relying only on homepage one-liners, pull a startup's public GitHub repositories or engineering blog RSS feed (`robots.txt`-checked) so a student's first note can reference a real open issue, recent SDK release, or architecture post.
2. **Pre-Send Bounce & Domain Reputation Guard**: Track bounce rates per pattern (`first@` vs `first.last@`) across a student's own past replies to adapt pattern ordering per domain without calling paid databases.
3. **Interactive Warm-Intro Path Discovery**: Let students import an optional CSV of college club seniors / hackathon mentors (git-ignored) to surface 1-hop warm referral paths before cold-emailing a founder directly.
4. **Calendar-Safe Follow-Up Cadence**: Automatically suggest a single polite 7-day follow-up draft only for `Sent` founders with zero reply, capped at 1 follow-up so students never spam busy founders.
5. **Interview Prep Brief Generator**: When a founder moves to `Call booked`, compile a 1-page study sheet from the startup's public docs, founder bio, and the exact CV projects cited in the email that earned the reply.

