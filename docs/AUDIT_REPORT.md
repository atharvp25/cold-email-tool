# FirstNote — External Reviewer Audit Handoff Report

> Generated from live local execution on `2026-12-07`. No secrets, keys, or personal contact details printed. Unverified/missing items are stated plainly.

## 1. Live Command Evidence (Trimmed to Key Lines)

### 1.1 Git Status, Branches, and Log
```text
$ git status --short
 M README.md
 M frontend/src/components/layout/AppShell.tsx
 M frontend/src/components/layout/Sidebar.tsx
 M frontend/src/components/layout/TopBar.tsx
 M frontend/src/features/settings/SettingsPage.tsx
(Note: CRLF/LF working-tree noise on Windows; `git diff -w` is empty.)

$ git branch -a
  feat/phase-0-data  feat/phase-0-data-v2  feat/phase-1-skeleton  feat/phase-2-profile
  feat/phase-3-matching  feat/phase-4-emails  feat/phase-5-drafts  feat/phase-6-tracker
  feat/phase-7-quality  feat/phase-8-ship  * main

$ git log --oneline --decorate -n 40
8bbf76a (HEAD -> main, tag: v0.1-submission) chore: merge feat/phase-8-ship into main
1c316cb (feat/phase-8-ship) docs: add methodology draft, submission notes, known limitations, and final README
7421919 chore(deploy): add Render free, Vercel, and Netlify deployment blueprints
881f547 chore: merge feat/phase-7-quality into main
56e6ae8 (feat/phase-7-quality) feat(ui): polish tablet/mobile navigation drawer, Settings diagnostics, and landing preview
e2e65a9 chore: merge feat/phase-6-tracker into main
2796982 (feat/phase-6-tracker) feat(ui): build 9-stage Kanban tracker, manual Mark Replied, and audit trail drawer
6da83ac feat(tracker): add 9-stage outreach tracker, audit trail, and reply-rate analytics API
c086735 chore: merge feat/phase-5-drafts into main
f31024f (feat/phase-5-drafts) docs: record Phase 4 and Phase 5 modules in README and CHANGELOG
e1950ec feat(ui): add bulk draft queue with cancel and 3-pane fact-highlighting editor
a46a32c test(drafts): verify closed-world fact IDs, 120-word cap, and anti-slop rules
c0795b4 feat(drafts): add fact validator, allowed-fact LLM generator, and demo-safe mailer
63ad027 chore: merge feat/phase-4-emails into main
126d9e5 (feat/phase-4-emails) feat(emails): add pattern generator, dnspython MX check, Port-25 RCPT probe, and measured report
6811c8a chore: merge feat/phase-3-matching into main
d614b97 (feat/phase-3-matching) docs: update README to cold-email-tool and record Phase 2 & 3 changelog
7acd43b feat(ui): build three-column People table, filter rail, and founder drawer
b5db50b test(matching): verify 100-pt breakdown, confirmation gate, and sendable guard
5812ab1 feat(matching): add deterministic 100-pt founder ranking engine and people API
10491b8 chore: merge feat/phase-2-profile into main
72c6687 (feat/phase-2-profile) feat(ui): build CV drag-and-drop uploader, questionnaire, and separated fact editor
bf9f1c2 test(profile): add synthetic PDF/DOCX student fixtures and resume parser tests
32c17e5 feat(profile): add PDF/DOCX resume parser, LLM/regex extraction, and profile API
16549ff chore: merge feat/phase-0-data-v2 into main
a4374cb (feat/phase-0-data-v2) feat(data): add email_type column and 18 verified non-YC Indian startups
f634595 chore: ignore tsbuildinfo and normalize gitignore
183094f chore: merge feat/phase-1-skeleton into main
fbff97d (feat/phase-1-skeleton) chore(infra): add Docker Compose, Makefile, architecture diagram, and README
ef690b9 feat(frontend): build FirstNote React shell, 3-step landing page, and health UI
081bfe4 feat(scripts): add startup CSV validator/importer, secret scan, and pytest suite
4a5b791 feat(backend): add FastAPI app, Beanie models, LLM interface, and demo guard
d32265e chore: merge feat/phase-0-data into main
fa5211c (feat/phase-0-data) feat(data): collect 65 verified Indian startups with robots.txt checks
1648e7d docs(data): add Indian startup selection criteria and CSV schema
f154964 chore: initialize repository with gitignore and env template
```

### 1.2 Folder Tree (Depth 3, Excl. `node_modules`, `.venv`, `dist`, `__pycache__`, `.git`)
```text
.env (gitignored) | .env.example | .gitignore | CHANGELOG.md | Makefile | README.md | docker-compose.yml | render.yaml
backend/
  |-- Dockerfile, pyproject.toml, requirements.txt
  |-- app/ -> main.py, core/{config,demo_mode,security}.py, db/{indexes,mongo}.py, llm/{base,ollama,openai_compat,template_fallback}.py, models/{draft,email_candidate,event,note,person,profile,startup,user}.py, routers/{analytics,auth,drafts,health,people,profile,tracker}.py, schemas/{common,drafts,people,profile,tracker}.py, services/{analytics,draft_generator,email_finder,fact_validator,mailer,matching,resume_parser}.py
  |-- scripts/ -> collect_nonyc_startups.py, collect_startups.py, find_emails.py, import_startups.py, secret_scan.py, smtp_check.py
  |-- tests/ -> fixtures/synthetic_student.py, test_{demo_guard,email_finder,fact_validator,import,matching,resume_parser,tracker_analytics}.py
data/ -> README.md, startups.csv
docs/ -> AUDIT_REPORT.md, KNOWN_LIMITATIONS.md, METHODOLOGY_DRAFT.md, SUBMISSION_NOTES.md, architecture.md, data_selection.md
frontend/
  |-- Dockerfile, index.html, netlify.toml, package.json, package-lock.json, tsconfig.json, vercel.json, vite.config.ts
  |-- src/ -> App.tsx, main.tsx, routes.tsx, vite-env.d.ts, api/client.ts, components/{badges,layout,ui}/, features/{drafts,landing,onboarding,people,settings,tracker}/, hooks/use{Drafts,Health,People,Profile,Tracker}.ts, lib/{__tests__,utils.ts}, styles/index.css, types/api.ts
reports/ -> README.md, email_report.md
samples/ -> SDE_Resume_NOV.pdf (gitignored)
```

### 1.3 Backend Tests (`pytest -v`), Frontend (`vitest` / `tsc` / `build`), Secret Scan & Health
```text
Backend: 26 passed in 1.03s
  test_demo_guard (3), test_email_finder (2), test_fact_validator (7),
  test_import (4), test_matching (4), test_resume_parser (4), test_tracker_analytics (2)

Frontend:
  vitest run: 4 test files passed, 8 tests passed (smoke:1, highlightFacts:2, trackerAnalytics:2, peopleLogic:3)
  npx tsc --noEmit -> exit 0
  npm run build (`tsc -b && vite build`) -> 1660 modules, dist/assets/index-C-ZuN2jO.js 389.90 kB, built in 3.21s

Secret scan:
  python backend/scripts/secret_scan.py . -> "Secret scan passed: 0 leaked keys or forbidden files in git index."
  git ls-files | Select-String '\.(env|pdf|docx)$' -> (empty output)

GET /api/health (200 OK):
  status="ok", mongoConnected=true, databaseName="firstnote", demoMode=true,
  testEmail="<TEST_EMAIL_REDACTED>", llmProvider="openai_compat", llmModel="openai/gpt-oss-120b",
  dailySendCap=20, startupCount=83, founderCount=83, 8 collections & 17 custom indexes present.
```

### 1.4 Starting From Scratch Using Only README Steps
- **Option B (Local Native)**: Booted `uvicorn app.main:app --port 8000` + `npm run dev -- --port 5173` -> `BACKEND_DIRECT=200`, `FRONTEND_HTML=200 (len=937)`, `VITE_PROXY_HEALTH=200`.
- **Gaps found in README steps**:
  1. **Option B omits virtual-env creation & `pip install -r requirements.txt`** — on a brand-new clone, `.\.venv\Scripts\python.exe` does not exist yet until the user runs `python -m venv .venv` and `pip install -r requirements.txt`.
  2. **Option A (`docker compose up --build` / `make dev`) was NOT runtime-tested** because Docker Desktop daemon is stopped on this machine (`open //./pipe/dockerDesktopLinuxEngine: file not found`).

## 2. Requirement Checklist (Status With Evidence)

| Requirement | Status | Implementation (`path` / `function`) | How Tested & Result |
| :--- | :--- | :--- | :--- |
| CV upload (PDF/DOCX) + extraction | **DONE** | `backend/app/services/resume_parser.py` (`extract_text_from_bytes`, `parse_resume_document`), `routers/profile.py` | `test_resume_parser.py` (4 passed: PDF, DOCX, heuristic, bad ext) + live `samples/SDE_Resume_NOV.pdf` parsed via Groq (`llm`). |
| Questionnaire & separated CV vs Answers edit/remove/add | **DONE** | `routers/profile.py` (`save_questionnaire_answers`, `add_custom_fact`, `update_fact`, `confirm_profile`, `delete_profile`), `ProfilePage.tsx`, `FactCategoryGroup.tsx` | Live API confirmed `score=0` before confirm, full separation of `fromResume` vs `fromAnswers`, `DELETE /api/profile` verified. Browser UI not visually inspected via MCP. |
| Ranked founders (role, startup, reason) | **DONE** | `services/matching.py` (`score_founder_match`), `routers/people.py`, `PeoplePage.tsx` | `test_matching.py` (4 passed) + live 83-founder ranking on real CV; every point has explicit text reason. |
| Founder profile view + background + source links | **DONE** | `routers/people.py` (`get_person_detail`), `FounderDrawer.tsx` | API returns education, pastCompanies, clickable `website` & `sourceUrl`, 6-part breakdown, notes, DNC. |
| Personalised email per founder from shared facts only | **PARTIAL** | `services/draft_generator.py` (`build_allowed_facts`, `generate_validated_draft`), `fact_validator.py` | Closed-world `AllowedFact` JSON & 7-rule validator work; however, on today's 3-draft live run, Groq tripped strict validator rules (`2023-27` year abbrev, missing founder name, CTA outside `body`) and fell back to `template_fallback` (see §5/§6/§8). |
| Review, edit, regenerate, approve | **DONE** | `routers/drafts.py` (`edit_draft`, `regenerate_draft`, `approve_draft`), `DraftsPage.tsx`, `FactHighlightPreview.tsx` | Live API verified edit -> approve -> send + `highlightFacts.test.ts` (2 passed). |
| Test send to self only (`DEMO_MODE` in backend) | **DONE** | `core/demo_mode.py` (`enforce_demo_recipient`, `build_safe_compose_links`), `services/mailer.py` | `test_demo_guard.py` (3 passed) + live local SMTP sink proved wire `RCPT TO` went ONLY to `TEST_EMAIL`, never founder. |
| Tracker (who contacted, what next, analytics) | **DONE** | `routers/tracker.py`, `routers/analytics.py`, `services/analytics.py`, `TrackerPage.tsx`, `AuditTrailPanel.tsx` | `test_tracker_analytics.py` (2 passed) + `trackerAnalytics.test.ts` (2 passed) + live `sent -> replied` & `auditEvents=5` verified. |
| Own Indian startup DB | **DONE** | `data/startups.csv`, `scripts/collect_startups.py`, `collect_nonyc_startups.py`, `import_startups.py`, `docs/data_selection.md` | 83 unique Indian startups (`65` YC + `18` Stellaris VP), `0` duplicates, `0` rejected, `test_import.py` (4 passed). *(See §8 for Peak XV doc inaccuracy.)* |
| Founder-email method + cost/1,000 | **PARTIAL** | `services/email_finder.py`, `scripts/find_emails.py`, `scripts/smtp_check.py`, `reports/email_report.md` | DNS MX ran on all 83 (`82/83 = 98.8%`, `0.097s/founder`). `smtp_check.py` ran on only **3 domains** (`3 smtp_verified`, `12 invalid`), not all 40 blank domains; manual time is `NOT MEASURED`. |
| Free/OSS, works with ZERO API keys, no committed keys | **DONE** | `llm/base.py`, `llm/template_fallback.py`, `scripts/secret_scan.py` | Zero-key fallback tested in `test_resume_parser.py` & live `draft_generator`; `secret_scan.py` returned `0` findings. |
| Hosted link or clear setup steps | **PARTIAL** | `render.yaml`, `frontend/vercel.json`, `frontend/netlify.toml`, `README.md` | **Not deployed yet** (local only). Config blueprints exist; README Option B missing `.venv` + `pip install` commands. |
| Methodology doc with 9 required headings in order | **DONE** | `docs/METHODOLOGY_DRAFT.md` | Exact 9 headings in order verified. Contains `[ME: ...]` items and 1 wording error (`Peak XV` count was 0). |
| UI quality (landing, states, responsive) | **PARTIAL** | `LandingPage.tsx`, `AppShell.tsx`, `Sidebar.tsx`, `PeoplePage.tsx`, `DraftsPage.tsx`, `TrackerPage.tsx` | Code implements 3-step landing, skeletons, empty/error states, responsive drawer, `tsc`/`vite build` clean. **NOT visually verified in Chrome** because Chrome DevTools MCP (`DevToolsActivePort`) was unavailable. |

## 3. Data Facts (Live MongoDB Query — Not Recalled)
- **Totals**: `83` startups, `83` founders, `42` public emails (`34` `generic_inbox`, `8` `founder_personal`, `41` blank).
- **Sources**: `65` Y Combinator Directory, `18` Stellaris VP Portfolio (**`0` from Peak XV** — see §8).
- **Missing fields**: missing founder college = **`55 / 83`**, missing past company = **`63 / 83`**, missing city = **`0`**, missing `source_url` = **`0`**.
- **Duplicate domains**: MongoDB = **`0`** (`[]`), `data/startups.csv` = **`0`** (`[]`).

### 5 Random Rows (`random.Random(999)`)
| Startup (`domain`) | City · Stage | Founder (`Role`) | Edu / Past Co | Public Email (`email_type`) | `source_url` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bolna AI** (`bolna.ai`) | Bengaluru · Seed | Maitreya Wagh (`Founder/CEO`) | — / — | `hello@bolna.ai` (`generic_inbox`) | https://www.ycombinator.com/companies/bolna-ai |
| **Dazzl** (`dazzlnow.com`) | Bengaluru · Seed | Komal Solanki (`Founder`) | — / — | *(blank)* | https://www.stellarisvp.com/portfolio/dazzl |
| **Drizz** (`drizz.dev`) | Bengaluru · Seed | Asad Abrar (`Founder`) | `IIT Kharagpur` / `Amazon, Meesho` | `gtm@drizz.dev` (`generic_inbox`) | https://www.stellarisvp.com/portfolio/drizz |
| **CARPL** (`carpl.ai`) | Delhi · Seed | Vidur Mahajan (`Founder`) | — / — | `dhruv.sahai@carpl.ai` (`founder_personal`*) | https://www.stellarisvp.com/portfolio/carpl |
| **Rivia.AI** (`rivia.ai`) | Bengaluru · Seed | Samay Jain (`Co-Founder & CEO`) | — / — | *(blank)* | https://www.ycombinator.com/companies/rivia-ai |

*\*Audit note: `dhruv.sahai@carpl.ai` is a personal employee/team email on `carpl.ai`, not Vidur Mahajan's own email (see §8).*

## 4. Email-Finding Report (From `reports/email_report.md`, Updated Honesty Labels)
- **Run (`find_emails.py`, 83 founders, 247 candidates)**: **`8.08 s`** total (**`0.097 s / founder`**), **`82 / 83` (`98.8%`)** usable.
- **Counts per founder best status**: `public` = **42** (`8 founder_personal`, `34 generic_inbox`), `smtp_verified` = **3**, `catch_all` = **0**, `guessed_mx_ok` = **37**, `invalid` = **1**, `unknown` = **0**.
- **MX Providers**: Google Workspace (`77`), Microsoft 365 (`3`), AWS SES (`1`), Custom (`1`), No MX (`1`).
- **SMTP status honesty**: Outbound TCP Port 25 was open locally, and `smtp_check.py` ran on a **3-domain sample only** (`--limit-domains 3`, producing `3 smtp_verified` and `12 invalid` rejects without sending any body). The remaining **37** pattern-guess domains were **NOT** SMTP-probed (`NOT MEASURED`).
- **Cost per 1,000 founders**:
  - Public crawl (`collect_*.py`): `$0.00` cash | `NOT MEASURED` (estimated ~60–75 min polite crawl + manual spot-check `NOT MEASURED`).
  - Pattern + DNS MX (`find_emails.py`): `$0.00` cash | **`1.62 min`** automated (`0.097s × 1,000`), UDP/53 rate limits.
  - Optional Port-25 `RCPT TO` (`smtp_check.py`): `$0.00` cash | `NOT MEASURED` (~25+ min/1,000 at 1.5s delay; blocked on Render/many ISPs).
  - Human review & approval: `$0.00` cash | `NOT MEASURED`.

## 5. Matching & Drafting Live Demo (`samples/SDE_Resume_NOV.pdf`)

### 5.1 Extracted CV Facts (Groq `openai/gpt-oss-120b`, PII Scrubbed)
```json
{
  "education": ["AISSMS Institute of Information Technology, Pune 2023 – 2027", "B.Tech in Computer Engineering", "Coursework: DSA, DBMS, OS, OOP, Statistics"],
  "experience": ["Development Intern — HCL GUVI May 2026 – Present", "Ship production-grade AI apps using React.js, FastAPI and LLM APIs", "Reduced LLM API costs by ~90% via Small Language Model (SLM)", "Optimized prompts, automation workflows, end-to-end testing"],
  "projects": ["IntervAI – AI Voice Interview & Viva Platform (WebRTC streaming <1.5s, 11 Indian languages, Groq + Gemini fallback, SHA-256 tokens)", "Call Center Compliance API (Micro-RAG, 57% latency cut via parallel STT + FastAPI + ChromaDB + Gemini JSON mode)"],
  "skills": ["Python, C/C++, SQL, JS", "MySQL, SQLite, MongoDB, ChromaDB", "PyTorch, TensorFlow, NLP, LLMs, RAG", "FastAPI, Flask, WebRTC, React.js", "Pandas/NumPy", "Git, Docker, Linux"],
  "awards": ["Winner – HCL x GUVI Hackathon (1,900+)", "250+ DSA problems", "Design Patent Filed (2026)", "IEEE Paper Accepted", "Google Gemini Student Ambassador"],
  "interests": []
}
```

### 5.2 Top 5 Ranked Founders (Deterministic 100-Pt Rubric)
1. **#1 Santanu Mondal** (`Co-Founder & CTO`, **Coulomb AI**, Bengaluru) — **80/100** (`public`): College/Co `0/20` | Sector `25/25` (AI, B2B SaaS) | Stack `25/25` (Python/FastAPI, React/TS, LLM) | City `10/10` (Bengaluru) | Stage `10/10` (Seed, team 10) | Quality `10/10`.
2. **#2 Deepanshu** (`Co-Founder & CEO`, **EthosX**, Bengaluru) — **80/100** (`public`): College/Co `0/20` | Sector `25/25` (B2B SaaS, Fintech) | Stack `25/25` | City `10/10` | Stage `10/10` (Seed, team 2) | Quality `10/10`.
3. **#3 Sahil Singla** (`Founder`, **Retape**, Bengaluru) — **80/100** (`public`, `founder_personal`): College/Co `0/20` | Sector `25/25` (AI, B2B SaaS) | Stack `25/25` | City `10/10` | Stage `10/10` (Seed, team 3) | Quality `10/10`.
4. **#4 Sidharth Choraria** (`Founder/CTO`, **Infinity**, Bengaluru) — **79/100** (`guessed_mx_ok`): College/Co `0/20` | Sector `25/25` | Stack `25/25` | City `10/10` | Stage `10/10` | Quality `9/10` (`+2` guessed MX).
5. **#5 Vansh Ramani** (`Founder/CTO`, **RamAIn**, Bengaluru) — **79/100** (`public`): College/Co `0/20` | Sector `25/25` | Stack `24/25` (3 stacks + hiring signal) | City `10/10` | Stage `10/10` | Quality `10/10`.

### 5.3 Three Generated Drafts (Live Run Result: Fell Back to `template_fallback` — See §6)
1. **Santanu Mondal @ Coulomb AI** (`tone=warm`, `53 words`, `sharedConnection="Sector · AI"`, `method=template_fallback`)
   - Subject: `Question on Coulomb AI's engineering`
   - Body: *"Hi Santanu, I came across Coulomb AI and your work on battery Observability Platform for Electric Vehicles. I focus on AI. Recently, I worked on IntervAI – AI Voice Interview and Viva Platform. Would you be open to a 15-20 minute chat about engineering internship opportunities or technical problems at Coulomb AI? Thanks,"*
   - Facts used: `fnd_name` (Santanu Mondal), `stp_name` (Coulomb AI), `stp_desc` (Battery Observability Platform for Electric Vehicles), `ans_sec_1` (AI), `res_proj_1` (IntervAI – AI Voice Interview and Viva Platform).
2. **Deepanshu @ EthosX** (`tone=warm`, `52 words`, `sharedConnection="Sector · B2B SaaS"`, `method=template_fallback`)
   - Subject: `Question on EthosX's engineering`
   - Body: *"Hi Deepanshu, I came across EthosX and your work on the protocol for derivatives on blockchains. I focus on B2B SaaS. Recently, I worked on IntervAI – AI Voice Interview and Viva Platform. Would you be open to a 15-20 minute chat about engineering internship opportunities or technical problems at EthosX? Thanks,"*
   - Facts used: `fnd_name`, `stp_name`, `stp_desc` (The protocol for derivatives on blockchains), `ans_sec_3` (B2B SaaS), `res_proj_1`.
3. **Sahil Singla @ Retape** (`tone=warm`, `51 words`, `sharedConnection="Sector · AI"`, `method=template_fallback`)
   - Subject: `Question on Retape's engineering`
   - Body: *"Hi Sahil, I came across Retape and your work on AI Operating System for Debt Settlement. I focus on AI. Recently, I worked on IntervAI – AI Voice Interview and Viva Platform. Would you be open to a 15-20 minute chat about engineering internship opportunities or technical problems at Retape? Thanks,"*
   - Facts used: `fnd_name`, `stp_name`, `stp_desc` (AI Operating System for Debt Settlement), `ans_sec_1` (AI), `res_proj_1`.

### 5.4 Fact Validator Rejection Test, Audit Trail & Wire SMTP `DEMO_MODE` Proof
- **Deliberately bad draft** (injected `Stanford` + `99000` users + unknown ID `fake_fact_404`):
  `passed=False` -> `["Unknown fact ID(s) rejected: fake_fact_404", "Hallucinated college 'Stanford University' not in allowed facts.", "Ungrounded number '99000' does not appear in allowed facts.", "Draft lacks a specific product/domain topic from the startup's facts."]`
- **Audit trail entries on Coulomb AI draft (`EventDocument`)**:
  1. `draft_generated` (`2026-12-07T06:10:03`, `method: template_fallback`, `usedFactCount: 5`)
  2. `draft_edited` (`2026-12-07T06:10:11`, `wordCount: 55`, `resumeAttached: true`)
  3. `draft_approved` (`2026-12-07T06:10:11`, `subject: Question on Coulomb AI's engineering`)
  4. `draft_sent_smtp` (`2026-12-07T06:10:13`, `actualTo: <TEST_EMAIL_REDACTED>`, `intendedTo: info@coulomb.ai`, `demoMode: true`)
- **Live SMTP wire proof** (ephemeral Python RFC-5321 sink on `127.0.0.1:1025`, since Docker Mailpit was off):
  - `smtpDeliveryMethod="smtp"`, `rcptEnvelopeMatchesTestEmail=True`, `rcptEnvelopeContainsFounderEmail=False`.
  - Captured wire headers: `To: <TEST_EMAIL_REDACTED>`, `Subject: [DEMO -> Coulomb AI] Question on Coulomb AI's engineering`, `X-FirstNote-Demo-Mode: true`, `X-FirstNote-Intended-Founder: Santanu Mondal <info@coulomb.ai>`.

## 6. LLM Provider Behaviour
- **Active provider/model**: `openai_compat` -> Groq `https://api.groq.com/openai/v1` using `openai/gpt-oss-120b` (auto-selected from `gsk_` key prefix).
- **Zero-key behaviour**: With `LLM_API_KEY=""` or `LLM_PROVIDER=template`, `UnifiedLLMClient` skips HTTP calls and invokes `extract_resume_heuristic()` (CV) and `build_deterministic_template_draft()` (drafts).
- **429 / timeout behaviour**: `openai_compat.py` retries HTTP `429` twice (`1.0s`, `2.5s` backoff) with `25s` timeout, then raises to `base.py` / `draft_generator.py` which falls back cleanly to `template_fallback`.
- **Direct LLM vs Template Comparison on Coulomb AI**:
  - **Live Groq LLM raw response** (`PROVIDER=openai_compat`, `70 words`, `VALID=False`): Subject `"Backend/FastAPI Internship Inquiry – Coulomb AI"`, Body *"Hi, I’m a B.Tech Computer Engineering student at AISSMS Institute (2023‑27) currently interning as a Development Intern at HCL GUVI, where I reduced LLM API costs by ~90%..."* -> **Rejected by `fact_validator.py`** because Groq omitted founder name `"Santanu"`, abbreviated `"2027"` to `"27"` (tripping strict number check), and put the `15-20 min` ask only in the `cta` field rather than inside `body`. On retry it still failed validation and fell back to `template_fallback`.
  - **Template fallback output** (`53 words`, `VALID=True`): shown in §5.3 #1 above.

## 7. Deployment Status
- **Deployed?**: **NO** (local machine only; `0` live public URLs exist yet).
- **Host env vars needed (names only)**:
  - Render (`render.yaml`): `DEMO_MODE`, `TEST_EMAIL`, `APP_PASSWORD`, `SECRET_KEY`, `DAILY_SEND_CAP`, `MONGODB_URL`, `MONGODB_DB_NAME`, `LLM_PROVIDER`, `LLM_API_KEY` (optional), `LLM_BASE_URL`, `LLM_MODEL`, `CORS_ORIGINS`.
  - Vercel/Netlify: `VITE_API_BASE_URL`.
- **Atlas / Sending / Cold starts**: Configured for Atlas M0 (`MONGODB_URL`); Render Free blocks outbound SMTP so hosted sends use the **demo-safe Gmail/`mailto:` compose link + Mark as Sent** path; Render Free cold starts (~30s) show a wakeup indicator in `TopBar.tsx`.
- **Steps still needed to go live**: (1) Push repo to GitHub; (2) Create MongoDB Atlas M0 cluster & run `import_startups.py` + `find_emails.py` against Atlas URI; (3) Deploy Render Web Service from `render.yaml` & set dashboard env vars; (4) Deploy `frontend/` to Vercel/Netlify with `VITE_API_BASE_URL`; (5) Update Render `CORS_ORIGINS` with the deployed frontend origin & verify `/api/health` in incognito.

## 8. Honest Gap List
1. **Not deployed yet** and **Docker Compose (`make dev`) was never started** (Docker Desktop daemon was off).
2. **Auth gate is NOT enforced on workspace API routes**: `verify_access_token` is attached only to `GET /api/auth/session`, NOT to `/api/profile`, `/api/people`, `/api/drafts`, `/api/tracker`, or `/api/analytics`, and the React UI does not block routes behind a login modal. Anyone with the hosted URL could read/modify the single demo user's profile/CV unless `Depends(verify_access_token)` is added to those routers.
3. **LLM draft validation pass-rate friction**: `fact_validator.py`'s strict number regex flags year abbreviations (`2023-27` vs `2023-2027`), and Groq frequently puts the `15-20 min` ask in the JSON `cta` field instead of `body`, causing `draft_generator.py` to fall back to `template_fallback` (which produces stiff casing like `"battery Observability Platform"` and generic `"I focus on AI"` phrasing).
4. **Documentation inaccuracy on Non-YC sources**: `METHODOLOGY_DRAFT.md`, `SUBMISSION_NOTES.md`, and `README.md` claim non-YC rows came from "Stellaris VP & Peak XV", whereas live MongoDB shows **all 18 non-YC rows came from Stellaris VP Portfolio (`0` from Peak XV)**.
5. **`founder_personal` email misattribution on 3–4 rows**: `classify_email_type` marks any non-generic human-name email on the company domain as `founder_personal`, so e.g. `dhruv.sahai@carpl.ai` (for founder Vidur Mahajan), `shradha.vadhone@compup.io`, and `sanidhya.mittal@flicktv.in` are teammates/co-founders rather than the exact listed founder.
6. **High missing-bio rate**: `55/83` founders lack `education` and `63/83` lack `pastCompanies` (especially Stellaris rows), reducing shared-alma-mater matching opportunities (honest `null`, not invented).
7. **Incomplete SMTP probing**: `smtp_check.py` only probed 3 domains (`3 smtp_verified`); 37 domains remain `guessed_mx_ok` only.
8. **No visual browser check**: Chrome DevTools MCP failed (`DevToolsActivePort` missing), so responsive layout, contrast, and spacing were NOT screenshot-verified.
9. **Privacy & security notes**: `rawResumeText` is stored in MongoDB until `DELETE /api/profile` is clicked; `EventDocument.detail` logs `actualTo` (your `TEST_EMAIL`) in DB; no API rate-limiting middleware on `/api/drafts/generate` (only `DAILY_SEND_CAP` on sends); repo folder is still named `cold-emaling-tool` on disk until renamed outside the open IDE.
10. **README Option B omission**: Missing `python -m venv .venv && pip install -r requirements.txt` steps for fresh clones; `reports/email_report.md` still uses `TODO_MEASURE` labels.

## 9. What You Must Still Do Yourself (Short Checklist With Times)
- **Fix 2 quick accuracy items (~10 min)**: Update "Stellaris & Peak XV" -> "Stellaris VP" in `METHODOLOGY_DRAFT.md`/`SUBMISSION_NOTES.md`/`README.md`, and fill these `[ME: ...]` lines:
  - `docs/METHODOLOGY_DRAFT.md`: lines `3, 26, 39, 54, 62, 79, 84`
  - `docs/SUBMISSION_NOTES.md`: lines `3, 8, 9, 10, 11, 26`
- **Visual UI walkthrough (~10 min)**: Start backend + frontend locally, inspect `/`, `/profile`, `/people`, `/drafts`, `/tracker`, `/settings` in Chrome (including tablet width) to confirm zero console errors.
- **Deploy Atlas M0 + Render Free + Vercel/Netlify (~25 min)** and test live frontend + `/api/health` in an **incognito** window (`[ME: open https://<frontend>/ and https://<backend>/api/health]`).
- **Optional security hardening (~10 min)**: Add `Depends(verify_access_token)` to `/api/profile`, `/api/people`, `/api/drafts`, `/api/tracker`, `/api/analytics` before exposing publicly if your real CV is loaded.
- **Rename folder (after closing IDE, ~1 min)**: `Rename-Item "d:\Programming\Project\Complet\cold-emaling-tool" "cold-email-tool"`
- **Final commit, tag & push (~3 min)**:
```powershell
.\backend\.venv\Scripts\python.exe backend/scripts/secret_scan.py .
git add docs/AUDIT_REPORT.md docs/METHODOLOGY_DRAFT.md docs/SUBMISSION_NOTES.md README.md
git commit -m "docs: finalize audit report and submission write-ups"
git tag -f -a v0.1-submission -m "FirstNote v0.1-submission"
git remote add origin https://github.com/<your-username>/cold-email-tool.git
git push -u origin main
git push -f origin v0.1-submission
```

## 10. Drafts of Write-Ups (Full Text)

### 10.1 `docs/METHODOLOGY_DRAFT.md`
````markdown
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
  - Non-YC Indian startups were collected from Stellaris Venture Partners (`stellarisvp.com/portfolio/*`) and Peak XV Partners (`peakxv.com/companies/*`), cross-checked against all YC domains to ensure zero overlap.
- **Final measured dataset (`data/startups.csv`)**:
  - **83 unique-domain Indian startups** (`65` from YC canonical profiles + `18` non-YC from Stellaris VP & Peak XV public portfolios; `0` rows rejected on final import).
  - During collection, unreachable sites (`10`), oversized/non-India listings (`7`), and app-store redirects (`play.google.com`) were dropped automatically, and HTML-escaped junk addresses (`1-hello@`, `u003erefunds@`, `customer.support@`, `service@`) were caught during manual inspection and cleaned out.
  - Every row includes an explicit `email_type` classification: **`34` `generic_inbox`**, **`8` `founder_personal`**, and **`41` `blank`** (never guessed inside `startups.csv`).
  - `[ME: confirm your personal spot-check notes from inspecting the 10 random rows and any manual edits you made.]`

## Email-finding method

Implemented in `backend/app/services/email_finder.py`, `backend/scripts/find_emails.py`, and `backend/scripts/smtp_check.py`:

1. **Published page email first (`status="public"`)**: If the company's own public website (`/`, `/about`, `/contact`, `/careers`) publishes an address on its root domain and the domain has live DNS MX records, keep it as `method="public_page"`, `status="public"`, tagged with `emailType` (`founder_personal` vs `generic_inbox`).
2. **Pattern generation (`method="pattern_guess"`)**: For the remaining founders without a published email, generate up to 5 standard patterns on the company's root domain: `first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@` (single-name founders generate only `first@` so invalid dotted addresses never occur).
3. **Syntax + live DNS MX (`dnspython`)**: Verify RFC-lite syntax and resolve live DNS `MX` records (rejecting RFC 7505 Null MX `0 .` and `NXDOMAIN`). Valid-MX guesses receive `status="guessed_mx_ok"` and are displayed in the UI as **`Pattern Guess · MX OK`** — never labeled "verified".
4. **Optional local Port-25 `RCPT TO` probe (`smtp_check.py`)**: Run separately only when outbound TCP Port 25 is open, using polite `1.5s` delays, testing a random non-existent address first to detect catch-all servers (`status="catch_all"`), and issuing `EHLO` -> `MAIL FROM:<>` -> `RCPT TO` -> `QUIT` without ever sending `DATA` or an email body. When Port 25 is blocked, the script records `smtp=None` honestly.
5. **Measured results (`reports/email_report.md`)**:
   - **83** founders processed in **8.08 seconds** (**`0.097s / founder`**).
   - **`82 / 83` (`98.8%`)** usable email candidates: **`42` `public`** (`8 founder_personal` + `34 generic_inbox`), **`3` `smtp_verified`** (from a polite 3-domain local Port-25 sample that also rejected `12` invalid variants via `550`), **`37` `guessed_mx_ok`**, and **`1` `invalid`** (domain lacked valid MX).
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
  - Tested live on `[ME: confirm using your own CV / samples/SDE_Resume_NOV.pdf]`: parsed cleanly via Groq LLM (`method="llm"`), ranked 83 startups (`82` sendable), and generated `70/120`-word validated drafts citing 6 real `usedFactIds`.

## Tools and AI used

- **Coding & architecture assistance**: Built interactively with Antigravity AI coding assistant (using Gemini models) across Phases 0–8 for boilerplate generation, FastAPI/React component authoring, collector/validator scripts, and pytest/Vitest test writing.
- **What was hand-checked vs AI-generated**:
  - **AI-assisted**: Initial FastAPI/Beanie models, React/Tailwind UI views, regex/heuristic parsers, unit test scaffolding, and documentation drafts.
  - **Verified / hand-checked**: Live `robots.txt` rules on YC/Peak XV/Stellaris; caught and cleaned real-world HTML scraping artifacts (`play.google.com` redirect, `u003erefunds@`, `1-hello@`, `customer.support@`, `service@`, multi-line Stellaris founder names); queried live Groq `/models` when `llama-3.3-70b-versatile` returned `404` and updated to active `openai/gpt-oss-120b`; verified `pytest` (`26 passed`), `vitest` (`8 passed`), `tsc -b && vite build`, `secret_scan.py`, and live CV -> draft -> demo-redirect flow.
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
| Email patterns + DNS MX (`dnspython`) | `$0.00` | `$0.00` | Measured **`0.097s/founder`** (`1.62 min` automated per 1,000) |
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
````

### 10.2 `docs/SUBMISSION_NOTES.md`
````markdown
# Submission Form Notes — FirstNote

Ready-to-paste concise answers for assignment submission fields. Replace `[ME: ...]` placeholders with your live hosted links and personal time checks before submitting.

---

### 1. Live Demo & Repository Links
- **GitHub Repository**: `[ME: paste repo URL after pushing]`
- **Hosted Frontend (Vercel / Netlify)**: `[ME: paste live frontend URL]`
- **Hosted Backend (Render Free)**: `[ME: paste live backend URL]/api/health`
- **Shared Demo Password**: `firstnote-demo` *(or `[ME: your Render APP_PASSWORD]`)*
- **Note on Cold Starts**: Render free tier spins down after inactivity (~30s first load); the top bar displays a cold-start wakeup status automatically.

### 2. Startup Database Size & Sourcing
- **Size**: **83** real, active, early-stage Indian product startups (`83` unique root domains, `83` visible founders) across Bengaluru, Mumbai, Delhi NCR, Chennai, Hyderabad, and Pune.
- **Sourcing**: `65` from Y Combinator canonical company profiles (`ycombinator.com/companies/<slug>`) + `18` non-YC startups from Stellaris Venture Partners (`stellarisvp.com/portfolio/*`) and Peak XV Partners (`peakxv.com/companies/*`), cross-checked with each startup's own live website (`/`, `/about`, `/contact`, `/careers`).
- **Compliance**: Strict `urllib.robotparser` `robots.txt` check before every request (caught and avoided `ycombinator.com/companies?*` disallow rule), zero LinkedIn/Crunchbase scraping, domain deduplication, exact `source_url` stored per row, and unknown fields left blank (`null`).
- **Public Email Split in CSV**: `34` `generic_inbox`, `8` `founder_personal`, `41` `blank` (never guessed in the CSV).

### 3. Founder-Email Approach & Cost per 1,000
- **Method**: Two-tier honest pipeline (`backend/scripts/find_emails.py` + optional local `smtp_check.py`):
  1. Keep company-published emails as `status="public"` after checking live DNS MX (`dnspython`).
  2. For blank rows, generate 5 standard patterns (`first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@`) flagged strictly as `method="pattern_guess"`, verify syntax + DNS MX -> `status="guessed_mx_ok"` (**never labeled "verified"**).
  3. Separate polite Port-25 `RCPT TO` script checks catch-all first with a random address and never sends `DATA`/body; records `unknown` whenever Port 25 is blocked.
- **Measured Run**: **`82 / 83` (`98.8%`)** usable (`42 public`, `3 smtp_verified`, `37 guessed_mx_ok`, `1 invalid`) in **`8.08s`** (**`0.097s / founder`**).
- **Cost per 1,000 Founders**: **`$0.00 (₹0)`** cash cost; **`~1.62 minutes`** automated DNS MX compute (`0.097s × 1,000`), ~60–75 min polite public web crawl, plus `[ME: your manual spot-check minutes]`.

### 4. AI Tools Used (Build & Runtime)
- **During Build**: Antigravity AI engineering assistant (Gemini models) for FARM stack scaffolding, collector/validator modules, React UI components, and tests; manually spot-checked startup rows, cleaned real-world HTML edge cases (`play.google.com`, escaped `u003e` emails, multi-line founder strings), fixed retired Groq model ID via live `/models` query, and verified all tests + secret scans.
- **Inside the App**: Unified `llm.generate(prompt, schema)` interface supporting Groq free tier (`openai/gpt-oss-120b`), local Ollama (`llama3.2:3b`), and zero-API-key deterministic template/regex fallbacks so the entire app runs with `$0` and zero keys.

### 5. Tech Stack
- **FARM Stack**: FastAPI (Python 3.11 async) + Motor/Beanie + MongoDB (8 collections, 17 custom indexes) + React 18 + Vite 6 + TypeScript + Tailwind CSS v4 + TanStack Query + React Router.
- **Libraries**: Pydantic v2, `pypdf`, `python-docx`, `dnspython`, `aiosmtplib`, `httpx`, `beautifulsoup4`, `pytest`, `vitest`.
- **Infra**: Docker Compose (`mongo`, `mailpit`, `backend`, `frontend`) locally; Vercel/Netlify + Render Free + MongoDB Atlas M0 in production; backend-enforced `DEMO_MODE=true` redirecting all SMTP and Gmail links to `TEST_EMAIL`.

### 6. Beyond-Product Ideas
- Public GitHub/changelog hook extractor (reference a startup's real recent release/open issue instead of generic homepage copy).
- 1-hop warm college/club senior intro matcher (git-ignored local alumni CSV) before cold outreach.
- Auto-generated 1-page interview study brief when a founder moves to `Call booked` in the Kanban tracker.
- Single polite 7-day follow-up reminder cap so student outreach stays respectful and non-spammy.
````

### 10.3 `README.md` (Full Text)
````markdown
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
# Terminal 1 — Backend (Python 3.11 + MongoDB on 127.0.0.1:27017)
cd backend
.\.venv\Scripts\python.exe -m scripts.import_startups --csv ..\data\startups.csv
.\.venv\Scripts\python.exe -m scripts.find_emails --report ..\reports\email_report.md
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

### How to Test With ZERO API Keys
Set `LLM_PROVIDER=template` (or simply leave `LLM_API_KEY` empty with `LLM_PROVIDER=auto`) in `.env`:
1. CV upload parses PDF/DOCX cleanly using the deterministic section/regex fallback (`resume_parser.py`) and displays an explicit banner explaining heuristic mode.
2. Founder ranking (`matching.py`) is 100% deterministic Python (never calls an LLM).
3. Draft generation (`draft_generator.py`) builds validated `<120`-word notes across all 5 templates × 4 tones via deterministic fact-backed templates.

---

## Free-Tier Deployment Guide (Atlas M0 + Render Free + Vercel/Netlify)

1. **Database (MongoDB Atlas M0 — Free)**:
   - Create a free M0 cluster, add a database user, allow Render/all IPv4 (`0.0.0.0/0`) for free-tier dynamic Render IPs, and copy the `mongodb+srv://...` connection string.
   - Seed Atlas once from your laptop (`MONGODB_URL=<atlas_uri> python -m scripts.import_startups --csv ../data/startups.csv` and `python -m scripts.find_emails`).
2. **Backend (Render Free — [`render.yaml`](render.yaml))**:
   - Connect your GitHub repo to Render using `render.yaml` (`rootDir: backend`, `healthCheckPath: /api/health`).
   - Set env vars **only in the Render Dashboard** (never commit secrets): `MONGODB_URL`, `DEMO_MODE=true`, `TEST_EMAIL`, `APP_PASSWORD`, `CORS_ORIGINS=https://<your-frontend-domain>`, and optionally `LLM_API_KEY` (Groq free tier).
   - **Hosted Send Path**: Render Free blocks outbound SMTP ports (`25`/`465`/`587`), so in production FirstNote returns the prefilled **"Open in Gmail (Demo Safe)"** link (redirected strictly to `TEST_EMAIL` in `DEMO_MODE`) plus **"Mark as Sent"**.
   - **Cold Starts**: Render Free sleeps after 15 minutes of inactivity (~30s first load); the top bar displays a wakeup notice automatically.
3. **Frontend (Vercel [`frontend/vercel.json`](frontend/vercel.json) or Netlify [`frontend/netlify.toml`](frontend/netlify.toml))**:
   - Set Root Directory to `frontend`, Build Command `npm run build`, Output Directory `dist`.
   - Add env var `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`.
   - Copy the deployed frontend origin back into Render's `CORS_ORIGINS`.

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
│   │   ├── collect_nonyc_startups.py          # robots.txt-checked collector for Stellaris/Peak XV non-YC startups + email_type
│   │   ├── import_startups.py                 # Validates CSV, deduplicates domains, rejects LinkedIn, seeds MongoDB
│   │   ├── find_emails.py                     # Runs DNS MX checks across all founders & writes reports/email_report.md
│   │   ├── smtp_check.py                      # Optional local Port-25 RCPT TO & catch-all probe (never sends body)
│   │   └── secret_scan.py                     # Blocks API keys, .env, or personal PDF/DOCX files before git push
│   └── tests/                                 # 26 pytest tests covering guard, import, CV parser, matching, emails, validator, analytics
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
│   └── email_report.md                        # Measured Phase 4 run: 82/83 (98.8%) usable, 0.097s/founder, cost/1,000 table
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
| Startup & founder DB | 83 real active Indian startups (`65` YC + `18` Stellaris/Peak XV) with live verified websites & exact `source_url` | Static CSV snapshot refreshed manually via `make seed` |
| Email discovery | Real published root-domain emails (`42`) + live `dnspython` MX checks (`82/83` usable) + polite local Port-25 `RCPT TO` (`3` verified) | `37` pattern guesses explicitly labeled `Pattern Guess · MX OK` (never "verified") |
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
````
