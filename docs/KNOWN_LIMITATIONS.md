# Known Limitations & Honest Trade-Offs — FirstNote

This document records the measured gaps, technical constraints, and intentional scope boundaries in **FirstNote**. Every number below was measured directly against `data/startups.csv`, MongoDB (`firstnote`), `reports/email_report.md`, and automated test runs.

---

## 1. Email Deliverability: "Usable" Is Not "Deliverable"
- **42 / 83 (50.6%)** founders have a real email published on the startup's own website, and most of those are role inboxes: `34` `generic_inbox` (`founders@`, `hello@`, `careers@`), `4` `founder_personal`, and `4` `team_personal` (a co-founder or teammate, not the listed primary founder).
- **37 / 83 (44.6%)** rely on **`guessed_mx_ok`** pattern guesses (`first@domain`, `first.last@domain`, etc.). Passing a DNS MX lookup only proves the company domain receives mail (for example on Google Workspace or Microsoft 365); it does **not** prove that a specific person's mailbox exists. The UI labels these `Pattern Guess · MX OK` and never calls them "verified".
- **3 / 83 (3.6%)** are `smtp_verified` from a small 3-domain local Port-25 `RCPT TO` sample (`smtp_check.py`, which also rejected 12 invalid variants). Running full SMTP probes across all 83 domains was not performed because residential IPs risk greylisting/rate-limiting, many Google Workspace / Microsoft 365 domains act as catch-alls or hide mailbox existence, and cloud hosts (Render, Vercel) block outbound TCP Port `25`.
- **1 / 83 (1.2%)** is `invalid` (no MX record).
- **Bottom line:** `82 / 83 (98.8%)` "usable" means *either a published address or a pattern guess on a valid-MX domain* — **not** 98.8% guaranteed inbox delivery. Real bounce rates on the 37 guessed addresses are `NOT MEASURED`.

## 2. Sparse Founder Background Data (Honest Blanks Over LinkedIn Scraping)
- `data/startups.csv` holds **83** unique active Indian startups (**65** Y Combinator Directory + **18** Stellaris VP Portfolio, `0` duplicates), collected on `2026-12-06` after checking `robots.txt`.
- Because LinkedIn and login-gated databases are never scraped and investor portfolio pages rarely publish full founder CVs:
  - **55 / 83 (66.3%)** founders have no `education` listed (only **28 / 83** do).
  - **63 / 83 (75.9%)** founders have no `past_companies` listed (only **20 / 83** do).
  - **49 / 83 (59.0%)** startups have no `hiring_signal` listed (**34 / 83** do).
  - **18 / 83 (21.7%)** startups have no `team_size` listed (**65 / 83** do).
- Consequently, the 25-point shared-college and 20-point shared-past-company buckets only trigger for founders whose public profiles actually list those facts. Missing fields stay blank (`null` / `[]`) rather than guessed.
- The CSV is a static snapshot; `matching.py` applies freshness penalties (`-3` at >180 days, `-6` at >365 days), and updating requires re-running `import_startups.py` and `find_emails.py`.

## 3. LLM Draft Validation & Fallback Rate
- FirstNote feeds only approved fact IDs to the LLM (Groq free tier `openai/gpt-oss-120b` when `LLM_API_KEY` is set) and runs strict deterministic checks (`fact_validator.py`: valid fact IDs only, `<=120` words, no ungrounded colleges/years/numbers, no AI clichés, required ask in body).
- **The LLM does not always pass validation.** Even after fixing short year ranges (`2023-27`) and auto-appending the `cta` into the body, live runs showed `2/3` drafts passing via Groq LLM (`1/3` falling back to deterministic template) on one CV, and `0/3` passing via LLM (`3/3` falling back cleanly to `template_fallback`) on our fictional sample CV test.
- When validation fails after 1 retry (or on timeout / HTTP 429 / missing API key), `draft_generator.py` falls back to a deterministic fact-grounded template so the student always gets a truthful `<120`-word draft rather than a hallucinated one — at the cost of less varied phrasing.

## 4. Local-Only Delivery & Manual Reply Tracking
- **Demo-safe by default (`DEMO_MODE=true`)**: Backend code (`demo_mode.py`, `mailer.py`) unconditionally redirects every SMTP send and prefilled Gmail/`mailto:` compose link to `TEST_EMAIL`. Real founders are never emailed during evaluation.
- **No automated reply polling**: To avoid storing Gmail OAuth tokens or IMAP app passwords, reply tracking uses a manual **Mark Replied** button on `Sent` cards in `/tracker`.
- **v0.2 IMAP Polling Design (not built yet)**:
  1. Generate and store a deterministic `Message-ID` header (`<fn-<draftId>@firstnote.local>`) on `DraftDocument` when sending via SMTP.
  2. Run a read-only periodic IMAP worker (`aioimaplib`, `IMAP IDLE` or 15-minute `SEARCH SINCE`) reading only envelope headers (`In-Reply-To`, `References`, `From`, `Subject`, `Date`).
  3. Match `In-Reply-To`/`References` to stored `draft.messageId`, ignore auto-replies (`Auto-Submitted != no`, `Precedence: bulk/auto_reply`), move the founder to `replied`, and write an immutable `EventDocument(type="reply_detected_imap")`.

## 5. Single-User Auth, Local Run & PDF Constraints
- **Single-user password gate**: Uses one shared `APP_PASSWORD` env var + HMAC token (`Depends(verify_access_token)` enforced across all 27 protected `/api/*` operations; only `/api/health` and `/api/auth/login` are public). There is no multi-tenant signup or per-user data isolation.
- **Not hosted**: Submitted for local run (optional `Dockerfile` / `render.yaml` / `vercel.json` / `netlify.toml` remain in the repo but are unused for this submission; Render free tier also blocks outbound SMTP ports `25`/`465`/`587` and sleeps after 15 minutes).
- **Digital PDFs/DOCX only**: `pypdf` and `python-docx` parse digital text and tables cleanly, but scanned image-only PDFs without an embedded text layer are rejected with a clear error message (no OCR dependency).
- **No automated browser screenshots**: Automated headless browser tools (Chrome DevTools / Playwright) were not active in this local environment, so UI verification relied on Vitest, TypeScript builds, API E2E runs, and manual browser review rather than scripted screenshots.
