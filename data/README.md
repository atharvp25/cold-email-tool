# Startup Dataset (`data/startups.csv`)

Public, source-verified dataset of Indian product startups and visible founders curated for **FirstNote**.

## Column Schema

| Column | Required | Description |
| :--- | :--- | :--- |
| `name` | Yes | Startup brand name as shown on its website/listing |
| `website` | Yes | Canonical public homepage URL (`https://...`) |
| `domain` | Yes | Normalized root domain (`example.com`, unique key for deduplication) |
| `sector` | Yes | Semicolon-separated sectors (e.g., `Developer Tools;AI`, `Fintech;B2B SaaS`) |
| `city` | Yes | Indian engineering hub (`Bengaluru`, `Mumbai`, `Gurugram`, `Chennai`, `Hyderabad`, `Pune`, `Noida`, `Delhi`) |
| `stage` | Yes | Funding/company stage (`Pre-Seed`, `Seed`, `Series A`, `Series B`, `Bootstrapped`) |
| `team_size` | No | Publicly reported team size integer; blank if unknown |
| `description` | Yes | Factual 1-sentence summary of what the product builds |
| `why_i_would_join` | Yes | Specific engineering angle relevant to a FastAPI/React/LLM student |
| `hiring_signal` | No | Public hiring note (open careers page, engineering roles, YC job listing); blank if none observed |
| `founder_name` | Yes | Publicly listed founder full name |
| `founder_role` | Yes | Publicly listed title (`Co-Founder & CEO`, `Co-Founder & CTO`, `Founder`, etc.) |
| `founder_education` | No | Semicolon-separated colleges ONLY if stated on public source; blank otherwise |
| `founder_past_companies` | No | Semicolon-separated prior companies ONLY if stated on public source; blank otherwise |
| `source_url` | Yes | Exact public URL where the startup and founder details were verified |
| `public_email` | No | Public email printed on the company's own site; blank if not publicly listed (never guessed) |
| `email_type` | No | `generic_inbox` \| `founder_personal` \| `team_personal` when `public_email` is present; blank otherwise |
| `collected_at` | Yes | ISO-8601 date (`YYYY-MM-DD`) when the row was verified |

## Collection & Verification Process

1. Candidate Indian product startups were browsed from public startup directories (whose `robots.txt` permits public access) and company websites (`/`, `/about`, `/contact`, `/careers`).
2. Every row requires a live `website`, normalized unique `domain`, and exact `source_url` (never LinkedIn).
3. Any unverified field is left empty rather than guessed.
4. Validated and imported into MongoDB via `python -m scripts.import_startups` (`make seed`).

