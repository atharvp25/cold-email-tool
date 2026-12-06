# Changelog

All notable changes to **FirstNote** (Indian startup founder outreach tool for students) are documented in this file.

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

