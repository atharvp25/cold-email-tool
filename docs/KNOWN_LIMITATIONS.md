# Known Limitations & Honest Trade-Offs — FirstNote

This document records every technical limitation, operational constraint, and intentional scope boundary in **FirstNote** (`v0.1-submission`).

---

## 1. Email Deliverability & Pattern Uncertainty
- **37 of 83 founders rely on `guessed_mx_ok` pattern guesses**: Confirming DNS MX records proves the startup's domain accepts email (e.g., via Google Workspace or Microsoft 365), *not* that a specific mailbox like `first@domain` exists. We explicitly label these **`Pattern Guess · MX OK`** in the UI and never call them "verified".
- **Catch-all & Port-25 blocks**: Many modern mail hosts (Google Workspace catch-all configurations, Microsoft 365 anti-enumeration rules, Cloudflare Email Routing) either accept any random `RCPT TO` or greylist residential IPs. Furthermore, cloud PaaS hosts (Render, Vercel, Railway) and many Indian ISPs block outbound TCP Port `25`. Our `smtp_check.py` runs locally as an optional script, detects catch-all domains first, never sends an email body, and records `unknown` rather than guessing when Port 25 is blocked.

## 2. Outbound SMTP on Free Cloud Hosting (Render)
- Render's free tier blocks outbound SMTP connections (`25`, `465`, `587`), so `aiosmtplib` direct SMTP sending works locally against **Mailpit** (`localhost:1025`) or a self-hosted SMTP relay, while the hosted deployment falls back cleanly to a prefilled **"Open in Gmail (Demo Safe)"** / `mailto:` link (still redirected strictly to `TEST_EMAIL` in `DEMO_MODE=true`) paired with a **"Mark as Sent"** button.

## 3. Manual Reply Detection (IMAP Polling Design)
- Automatic reply detection is intentionally out of scope to avoid requiring OAuth Gmail API scopes or storing IMAP app passwords. Instead, the Tracker provides a 1-click **Mark Replied** button on `Sent` cards and updates reply-rate / best-connection analytics immediately.
- **How automated IMAP polling would work in v0.2**:
  1. When sending an email via SMTP, generate and persist a deterministic `Message-ID` header (e.g., `<fn-<draftId>@firstnote.local>`) on `DraftDocument`.
  2. Run a periodic read-only IMAP worker (`aioimaplib` using `IMAP IDLE` or 15-minute `SEARCH SINCE` polling on `INBOX`) fetching only envelope headers (`In-Reply-To`, `References`, `From`, `Subject`, `Date`) — never downloading attachments.
  3. Match incoming `In-Reply-To` / `References` against stored `draft.messageId` (ignoring auto-responders where `Auto-Submitted != no` or `Precedence: bulk/auto_reply`), transition the draft & tracker stage to `replied`, set `repliedAt`, and log an immutable `EventDocument(type="reply_detected_imap")`.

## 4. Dataset Coverage & Freshness
- `data/startups.csv` currently holds **83** real Indian startups (`65` YC + `18` Stellaris VP) verified on `2026-12-06`. Because startups change domains, raise rounds, or close careers pages over time, `matching.py` applies explicit freshness penalties (`-3` at >180 days, `-6` at >365 days), and refreshing requires re-running the collector/importer (`make seed && make emails`).
- `team_size` and founder `education` / `past_companies` are frequently omitted on VC portfolio pages (e.g., Stellaris VP detail pages list founder names without full alumni bios), so `55/83` founders lack `education` and `63/83` lack `past_companies`, kept honestly empty (`null` / `[]`) rather than scraped from LinkedIn or invented.

## 5. Free-Tier Infrastructure & Auth Scope
- **Render free tier cold starts**: After 15 minutes of inactivity, the first API request can take ~25–45 seconds; the top bar shows an explicit cold-start wakeup status.
- **Single-user access**: Uses one shared `APP_PASSWORD` env variable + HMAC token rather than multi-tenant OAuth/signup, keeping the security surface small and zero-cost for an individual student workflow.
- **Scanned image-only PDFs**: `pypdf` extracts embedded text cleanly from digital PDFs (tested on `SDE_Resume_NOV.pdf` and synthetic fixtures), but image-only scanned PDFs without an OCR layer are rejected with a clear error message rather than returning gibberish.

