# Changelog

All notable changes to **FirstNote** (Indian startup founder outreach tool for students) are documented in this file.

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

