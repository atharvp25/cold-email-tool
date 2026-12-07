# Startup Selection Criteria (`data/startups.csv`)

This document defines the exact inclusion, exclusion, and data-hygiene rules applied while building the Indian startup dataset for **FirstNote**.

## 1. Inclusion Criteria (All 7 Must Hold)

1. **Real shipped product**
   - The company operates a live web product, developer tool, API, SaaS platform, or consumer/fintech app at its own domain (not a stealth landing page, agency, or consulting shop).
2. **India-based engineering or founding team**
   - Primary engineering hub or headquarters in an Indian startup ecosystem city (`Bengaluru`, `Mumbai`, `Delhi NCR` / `Gurugram` / `Noida`, `Hyderabad`, `Chennai`, `Pune`, or India-remote) as stated on its public directory listing or company website.
3. **Early to growth product stage**
   - Primarily `Pre-Seed`, `Seed`, or `Series A` (with a small number of developer-first `Bootstrapped` or `Series B` engineering teams under ~200 people where founders remain directly accessible).
4. **Engineering-led culture**
   - Product involves non-trivial software engineering (APIs, AI/LLM workflows, developer tooling, data infrastructure, fintech rails, healthcare/B2B SaaS workflows).
5. **Visible founders on public pages**
   - At least one founder (`CEO`, `CTO`, or `Co-Founder`) is publicly named on an allowed public page (`source_url`) without logging into gated platforms.
6. **Active in the last 12 months**
   - Live resolving website, active product changelog/blog/docs/careers page, or recent accelerator/portfolio listing within the past 12 months.
7. **Sector & stack fit for a FastAPI / React / TypeScript / LLM student**
   - Strong alignment with Python backends, React/TypeScript web products, developer tools, applied AI/LLM agents, API infrastructure, B2B SaaS, or fintech engineering.

## 2. Allowed Sources & `robots.txt` Discipline

- **Allowed**:
  - Startup's own public website (`/`, `/about`, `/team`, `/careers`, `/contact`) where `robots.txt` allows access.
  - Public startup directories and investor portfolio pages whose `robots.txt` permits public browsing: Y Combinator canonical company pages (`ycombinator.com/companies/<slug>`) and Stellaris Venture Partners (`stellarisvp.com/portfolio/<slug>`).
- **Strictly Forbidden**:
  - LinkedIn (`linkedin.com`) — never scraped, never used as `source_url`.
  - Any login-gated database (Crunchbase Pro, PitchBook, Tracxn, Wellfound gated views) or any page disallowed by `robots.txt`.

## 3. Zero-Hallucination & Missing-Value Rules

- **Unknown = blank cell (`""` in CSV -> `null` / `[]` in MongoDB)**:
  - `team_size`, `hiring_signal`, `founder_education`, `founder_past_companies`, and `public_email` are left **blank** unless explicitly stated on a public page.
- **No guessed emails in `data/startups.csv`**:
  - `public_email` is populated **only** when the company publishes an address on its own public site. Every non-empty `public_email` is classified in `email_type` as `generic_inbox` (`founders@`, `hello@`, `careers@`, `team@`), `founder_personal` (matches the listed founder's name), or `team_personal` (personal mailbox of another teammate/co-founder on the root domain); empty `public_email` rows keep `email_type` blank. Pattern generation (`first@domain`) happens strictly later in `backend/scripts/find_emails.py` and is explicitly flagged `pattern_guess`.
- **Deduplication**:
  - One canonical row per normalized `domain` (lowercase host stripped of `www.`). Duplicate domains are rejected by `backend/scripts/import_startups.py` with a structured validation report.

