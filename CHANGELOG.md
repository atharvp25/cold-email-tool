# Changelog

All notable changes to **FirstNote** (Indian startup founder outreach tool for students) are documented in this file.

## [0.1.0-submission] — 2026-12-07

### Added (Phase 6 — 9-Stage Tracker, Audit Trail & Analytics-Lite)
- Added `/api/tracker` (`GET`, `PATCH /{person_id}/stage`, `GET /{person_id}/events`) and `/api/analytics` (`sent`, `replied`, `replyRatePct`, due reminders, and `bestConnectionType` breakdown).
- Built `TrackerPage.tsx` with 9 Kanban columns (`New`, `Drafted`, `Approved`, `Sent`, `Replied`, `Call booked`, `Chat done`, `Not interested`, `Archived`), manual `Mark Replied` button, and `AuditTrailPanel.tsx`.
- Added unit tests in `backend/tests/test_tracker_analytics.py` and `frontend/src/features/tracker/__tests__/trackerAnalytics.test.ts`.

### Added (Phase 7 — UI Quality, Responsiveness & Diagnostics)
- Added tablet/mobile slide-over navigation drawer in `AppShell`, `Sidebar`, and `TopBar`.
- Upgraded `SettingsPage.tsx` with shared `APP_PASSWORD` verification and live MongoDB index coverage table across all 8 collections; upgraded `LandingPage.tsx` preview with real grounded fact highlights.

### Added (Phase 8 — Deployment Blueprints & Submission Write-Up)
- Added free-tier deployment configs: `render.yaml` (Render Free), `frontend/vercel.json`, and `frontend/netlify.toml`.
- Authored `docs/METHODOLOGY_DRAFT.md` (all 9 required sections in exact order with real measured numbers), `docs/SUBMISSION_NOTES.md`, `docs/KNOWN_LIMITATIONS.md`, and final `README.md` with 5-minute demo script and What-is-Real-vs-Demo table.

## [0.3.0-phase5] — 2026-12-06

### Added (Phase 4 — Founder Email Discovery & Measured Report)
- Built `email_finder.py` and `scripts/find_emails.py` preserving published domain emails (`public`), generating 5 pattern candidates (`first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@`) flagged `pattern_guess`, checking RFC syntax + live DNS MX (`dnspython`), and writing `reports/email_report.md` (`82/83 = 98.8%` usable, `0.097s/founder`).
- Built `scripts/smtp_check.py` for optional local Port-25 `RCPT TO` + catch-all probing without ever sending a message body (`3` real `smtp_verified` addresses confirmed; records `unknown` honestly whenever Port 25 is blocked).

### Added (Phase 5 — Fact-Grounded Drafts, Validator & Demo-Safe Mailer)
- Built `fact_validator.py` enforcing closed-world `usedFactIds`, `<= 120` words, grounded numbers/colleges/companies, single shared connection, 15-20 min chat ask, startup specificity, and zero AI/flattery clichés.
- Built `draft_generator.py` passing ONLY allowed facts JSON to `llm.generate`, retrying once on validator failure, and falling back deterministically across 5 templates × 4 tones.
- Built `mailer.py` + `/api/drafts` enforcing explicit human approval, `DAILY_SEND_CAP`, `DEMO_MODE=true` redirection to `TEST_EMAIL`, CV attachment reference, `aiosmtplib` delivery, and safe Gmail/`mailto:` compose + `Mark as Sent` fallback.
- Built bulk founder selection with cancellable progress bar in `PeoplePage.tsx` and the 3-pane `DraftsPage.tsx` with `FactHighlightPreview.tsx` and keyboard shortcuts (`Alt+↑/↓`, `Alt+Enter`).

## [0.2.0-phase3] — 2026-12-06

### Added (Dataset v2 — `email_type` & Non-YC Indian Startups)
- Added `email_type` (`generic_inbox` | `founder_personal` | blank) to `data/startups.csv` and `EmailCandidateDocument`.
- Collected 18 verified non-YC Indian startups from Stellaris Venture Partners and Peak XV Partners public portfolios (`robots.txt`-checked, zero YC overlap), bringing `data/startups.csv` to **83 startups** (`34 generic_inbox`, `8 founder_personal`, `41 blank`).

### Added (Phase 2 — User Background & Fact Confirmation Gate)
- Built `resume_parser.py` (`pypdf` + `python-docx` including tables) with `llm.generate(prompt, schema)` structured extraction and transparent regex/section fallback.
- Added `/api/profile` routes (`POST /resume`, `POST /samples/{name}` for gitignored `/samples/`, `POST /answers`, `POST /facts`, `PATCH /facts/{id}`, `POST /confirm`, `DELETE /profile`) and synthetic in-memory PDF/DOCX student fixtures for `pytest`.
- Built `ProfilePage.tsx` with drag-and-drop CV upload, `/samples/` loader, engineering questionnaire, and strictly separated `"From your CV"` vs `"From your answers"` inline fact editors.

### Added (Phase 3 — Deterministic 100-Point Founder Matching & Drawer)
- Built `matching.py` scoring founders deterministically out of 100 (Sector 25, Skill/Tech 25, Shared College/Employer 20, City/Remote 10, Stage/Size 10, Data Quality & Freshness 10 with stale-data penalties) and excluding `doNotContact` or email-less founders from `sendable`.
- Built `/api/people` endpoints and the desktop three-column `PeoplePage.tsx` (filter rail, sortable sticky-header table with score rings & connection badges, and `FounderDrawer.tsx` with 6-part breakdown, notes, reminders, tracker quick-add, and `doNotContact` toggle).

## [0.1.0-phase1] — 2026-12-06

### Added (Phase 0 — Verified Indian Startup Database)
- Authored startup selection rules and `robots.txt` compliance policy in `docs/data_selection.md` and `data/README.md`.
- Built `backend/scripts/collect_startups.py` with `urllib.robotparser` verification, live homepage/careers checks, and verbatim founder background extraction (65 active Indian startups collected into `data/startups.csv`, deduplicated by root domain, zero LinkedIn URLs, zero guessed emails).
- Built `backend/scripts/import_startups.py` with strict row validation, domain deduplication, LinkedIn/shared-platform rejection, and MongoDB seeding (`startups`, `people`, and `public` `emailCandidates`).

### Added (Phase 1 — FARM Stack Skeleton & Safety Guards)
- Added `docker-compose.yml` (`mongo`, `mailpit`, `backend`, `frontend`), `Makefile`, and backend/frontend `Dockerfile`s.
- Implemented `backend/app/core/config.py`, `security.py`, and `demo_mode.py` enforcing `DEMO_MODE=true` recipient redirection to `TEST_EMAIL` for both SMTP sends and compose URLs.
- Defined all 8 MongoDB Beanie collections (`users`, `profiles`, `startups`, `people`, `emailCandidates`, `drafts`, `events`, `notes`) with 17 custom indexes and `/api/health` + `/api/auth/*` endpoints.
- Implemented unified `llm.generate(prompt, schema)` interface (`openai_compat` / Groq, `ollama`, and zero-key `template_fallback`).
- Built React + Vite + TypeScript + Tailwind + TanStack Query frontend shell (`FirstNote` brand, 3-step landing page, sidebar navigation, top bar search, and live `DEMO MODE` badge).
- Added backend `pytest` suite (`test_demo_guard.py`, `test_import.py`), frontend `vitest` smoke test, and `backend/scripts/secret_scan.py`.

