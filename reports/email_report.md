# Founder Email Discovery & Verification Report

Generated at: `2026-12-06 09:07:32 UTC` by `backend/scripts/find_emails.py`

## 1. Measured Run Summary

| Metric | Measured Value |
| :--- | :--- |
| Total founders processed | **83** |
| Total candidate addresses evaluated | **247** |
| Founders with usable candidate (`public` or `guessed_mx_ok` / `smtp_verified` / `catch_all`) | **82 / 83 (98.8%)** |
| Total wall-clock runtime | **8.08 s** |
| Average runtime per founder | **0.097 s / founder** |
| Outbound TCP Port 25 open on this host | **Yes (`smtp_check.py` supported)** |

## 2. Best-Status Counts Across 83 Founders

| Founder Best Email Status | Count | Share | Provenance & Honesty Rule |
| :--- | ---: | ---: | :--- |
| `public` (total) | **42** | 50.6% | Published on company's own domain + live MX |
| ↳ `founder_personal` | 8 | 9.6% | Named personal mailbox on root domain |
| ↳ `generic_inbox` | 34 | 41.0% | Role/team mailbox (`founders@`, `hello@`, `careers@`) |
| `guessed_mx_ok` | **37** | 44.6% | Pattern guess (`first@`, `first.last@`, etc.) on valid MX domain — **never labeled verified** |
| `smtp_verified` | **3** | 3.6% | Non-catch-all `250` on `RCPT TO` via `smtp_check.py` |
| `catch_all` | **0** | 0.0% | Domain accepts random `RCPT TO` probes |
| `invalid` | **1** | 1.2% | Failed RFC syntax or domain has no valid MX |
| `unknown` | **0** | 0.0% | Unresolved check |

### MX Infrastructure Breakdown Across 83 Startup Domains
- **Google Workspace**: 77 startups
- **Microsoft 365**: 3 startups
- **AWS SES**: 1 startups
- **No MX**: 1 startups
- **Custom / Other MX**: 1 startups

## 3. Cost & Limits per 1,000 Founders

| Stage / Tool | Cash Cost (per 1,000) | Compute / Human Time (per 1,000) | Rate & Technical Limits |
| :--- | :--- | :--- | :--- |
| Public website & directory crawl (`collect_startups.py`) | **$0.00 (₹0)** | `TODO_MEASURE` (~35–45 min polite crawl + manual spot-check time: `TODO_MEASURE`) | Polite `0.2s` delay/request + `robots.txt` blocks on login-gated sites |
| Pattern generation + DNS MX (`find_emails.py` + `dnspython`) | **$0.00 (₹0)** | **1.62 min** automated (`0.097s × 1,000`) | Public UDP/53 DNS resolver rate limits (~50–100 qps); cached per domain |
| Optional SMTP `RCPT TO` (`smtp_check.py`) | **$0.00 (₹0)** | `TODO_MEASURE` (requires residential/VPS unblocked Port 25; polite `1.5s`/probe ≈ 25+ min/1,000) | Port 25 blocked on Render/cloud & most Indian ISPs; Google Workspace/M365 often catch-all or greylist |
| Manual human review of top matches before approval | **$0.00 (₹0)** | `TODO_MEASURE` (student review minutes per 1,000 / per 20 daily cap) | Enforced `DAILY_SEND_CAP` (`20/day`) + mandatory per-draft human approval |
