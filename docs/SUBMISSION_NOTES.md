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
- **Sourcing**: `65` from Y Combinator canonical company profiles (`ycombinator.com/companies/<slug>`) + `18` non-YC startups from Stellaris Venture Partners (`stellarisvp.com/portfolio/*`), cross-checked with each startup's own live website (`/`, `/about`, `/contact`, `/careers`).
- **Compliance**: Strict `urllib.robotparser` `robots.txt` check before every request (caught and avoided `ycombinator.com/companies?*` disallow rule), zero LinkedIn/Crunchbase scraping, domain deduplication, exact `source_url` stored per row, and unknown fields left blank (`null`).
- **Public Email Split in CSV**: `34` `generic_inbox`, `4` `founder_personal`, `4` `team_personal`, `41` `blank` (never guessed in the CSV).

### 3. Founder-Email Approach & Cost per 1,000
- **Method**: Two-tier honest pipeline (`backend/scripts/find_emails.py` + optional local `smtp_check.py`):
  1. Keep company-published emails as `status="public"` after checking live DNS MX (`dnspython`).
  2. For blank rows, generate 5 standard patterns (`first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@`) flagged strictly as `method="pattern_guess"`, verify syntax + DNS MX -> `status="guessed_mx_ok"` (**never labeled "verified"**).
  3. Separate polite Port-25 `RCPT TO` script checks catch-all first with a random address and never sends `DATA`/body; records `unknown` whenever Port 25 is blocked.
- **Measured Run**: **`82 / 83` (`98.8%`)** usable (`42 public` [`4 founder_personal`, `4 team_personal`, `34 generic_inbox`], `3 smtp_verified` from 3-domain sample, `37 guessed_mx_ok`, `1 invalid`) in **`12.90s`** (**`0.155s / founder`**; `0.097s` warm cache).
- **Cost per 1,000 Founders**: **`$0.00 (₹0)`** cash cost; **`~2.59 minutes`** automated DNS MX compute (`0.155s × 1,000`), ~60–75 min polite public web crawl, plus `[ME: your manual spot-check minutes]`.

### 4. AI Tools Used (Build & Runtime)
- **During Build**: Antigravity AI engineering assistant (Gemini models) for FARM stack scaffolding, collector/validator modules, React UI components, and tests; manually spot-checked startup rows, cleaned real-world HTML edge cases (`play.google.com`, escaped `u003e` emails, multi-line founder strings), fixed retired Groq model ID via live `/models` query, and verified all tests + secret scans.
- **Inside the App**: Unified `llm.generate(prompt, schema)` interface supporting Groq free tier (`openai/gpt-oss-120b`), local Ollama (`llama3.2:3b`), and zero-API-key deterministic template/regex fallbacks so the entire app runs with `$0` and zero keys.

### 5. Tech Stack
- **FARM Stack**: FastAPI (Python 3.11 async) + Motor/Beanie + MongoDB (8 collections, 17 custom indexes) + React 18 + Vite + TypeScript + Tailwind CSS v4 + TanStack Query + React Router.
- **Libraries**: Pydantic v2, `pypdf`, `python-docx`, `dnspython`, `aiosmtplib`, `httpx`, `beautifulsoup4`, `pytest`, `vitest`.
- **Infra**: Docker Compose (`mongo`, `mailpit`, `backend`, `frontend`) locally; Vercel/Netlify + Render Free + MongoDB Atlas M0 in production; backend-enforced `DEMO_MODE=true` redirecting all SMTP and Gmail links to `TEST_EMAIL`.

### 6. Beyond-Product Ideas
- Public GitHub/changelog hook extractor (reference a startup's real recent release/open issue instead of generic homepage copy).
- 1-hop warm college/club senior intro matcher (git-ignored local alumni CSV) before cold outreach.
- Auto-generated 1-page interview study brief when a founder moves to `Call booked` in the Kanban tracker.
- Single polite 7-day follow-up reminder cap so student outreach stays respectful and non-spammy.

