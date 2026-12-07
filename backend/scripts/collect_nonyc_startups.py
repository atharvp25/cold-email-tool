# Plain-English purpose:
# Enriches `data/startups.csv` with:
#   (1) `email_type` = "generic_inbox" | "founder_personal" | "" (blank), and
#   (2) 15-20 verified NON-YC Indian startups collected from Peak XV Partners and
#       Stellaris Venture Partners public portfolio pages + company websites,
#       strictly obeying `robots.txt` and excluding all YC domains.

from __future__ import annotations

import argparse
import csv
import json
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from scripts.collect_startups import (
    EXCLUDED_EMAIL_PREFIXES,
    INDIAN_CITY_MAP,
    KNOWN_COLLEGES,
    KNOWN_COMPANIES,
    SHARED_PLATFORM_HOSTS,
    USER_AGENT,
    YC_OSS_INDEX_URL,
    RobotsCache,
    build_why_join,
    detect_indian_city,
    extract_sectors,
    extract_verbatim_matches,
    normalize_domain,
)

CSV_HEADERS_V2 = [
    "name",
    "website",
    "domain",
    "sector",
    "city",
    "stage",
    "team_size",
    "description",
    "why_i_would_join",
    "hiring_signal",
    "founder_name",
    "founder_role",
    "founder_education",
    "founder_past_companies",
    "source_url",
    "public_email",
    "email_type",
    "collected_at",
]

GENERIC_INBOX_PREFIXES = {
    "hello",
    "hi",
    "hey",
    "founders",
    "founder",
    "cofounders",
    "team",
    "contact",
    "contactus",
    "info",
    "careers",
    "career",
    "jobs",
    "hiring",
    "talent",
    "people",
    "hr",
    "business",
    "partnerships",
    "ask",
    "humans",
    "reach",
    "kosh",
    "office",
    "enquiries",
    "inquiries",
    "connect",
    "mail",
    "welcome",
    "india",
    "engineering",
    "tech",
    "dev",
    "developer",
    "developers",
    "service",
    "services",
    "community",
    "feedback",
    "gtm",
    "hireme",
    "growth",
    "ops",
    "marketing",
    "foundersoffice",
}


def classify_email_type(public_email: str, founder_name: str = "") -> str:
    """Classify a public email into `generic_inbox`, `founder_personal`, `team_personal`, or ``."""
    addr = (public_email or "").strip().lower()
    if not addr or "@" not in addr:
        return ""
    local = addr.split("@", 1)[0].strip()
    if local in GENERIC_INBOX_PREFIXES:
        return "generic_inbox"
    base_token = re.split(r"[._+-]", local)[0]
    if base_token in GENERIC_INBOX_PREFIXES:
        return "generic_inbox"

    # Match strictly against the listed founder's name tokens to distinguish founder vs teammate
    founder_tokens = [
        re.sub(r"[^a-z]", "", part.lower())
        for part in re.split(r"[\s._-]+", (founder_name or "").strip())
        if len(re.sub(r"[^a-z]", "", part.lower())) >= 2
    ]
    local_parts = [p for p in re.split(r"[._+-]", local) if p]
    if founder_tokens:
        first = founder_tokens[0]
        last = founder_tokens[-1] if len(founder_tokens) >= 2 else ""
        founder_local_matches = {first}
        if last:
            founder_local_matches.update(
                {
                    f"{first}.{last}",
                    f"{first}{last}",
                    f"{first[0]}.{last}",
                    f"{first}.{last[0]}",
                    last,
                }
            )
        if local in founder_local_matches or any(p == first for p in local_parts):
            return "founder_personal"
    return "team_personal"


def inspect_company_site_with_city(
    client: httpx.Client,
    robots: RobotsCache,
    website: str,
    domain: str,
    founder_name: str,
) -> tuple[str | None, str, str, str, list[str], list[str]]:
    """Verify live site, check `/`, `/about`, `/contact`, `/careers` for city, email, and bio."""
    candidates = [website.strip()]
    if website.startswith("http://"):
        candidates.insert(0, "https://" + website[7:])

    home_resp: httpx.Response | None = None
    final_home = ""
    for url in candidates:
        if not robots.can_fetch(url):
            continue
        try:
            r = client.get(url, timeout=8.0, follow_redirects=True)
            if 200 <= r.status_code < 400:
                home_resp = r
                final_home = str(r.url)
                break
        except httpx.HTTPError:
            continue

    if home_resp is None:
        return None, "", "", "", [], []

    pages_html = [home_resp.text]
    soup = BeautifulSoup(home_resp.text, "html.parser")
    hiring_signal = ""
    sub_urls: list[str] = []

    for a_tag in soup.find_all("a", href=True):
        href = (a_tag.get("href") or "").strip()
        text = (a_tag.get_text(" ", strip=True) or "").lower()
        full = urljoin(final_home, href)
        parsed = urlparse(full)
        host = parsed.netloc.lower()
        if host.startswith("www."):
            host = host[4:]

        if any(k in href.lower() or k in text for k in ("career", "jobs", "join-us", "hiring", "work-with-us")):
            if not hiring_signal:
                hiring_signal = f"Public careers/jobs link active on {domain}"
            if host == domain and full not in sub_urls and len(sub_urls) < 3:
                sub_urls.append(full)
        elif host == domain and any(
            k in parsed.path.lower() for k in ("/contact", "/about", "/team", "/company")
        ):
            if full not in sub_urls and len(sub_urls) < 3:
                sub_urls.append(full)

    for sub in sub_urls:
        if robots.can_fetch(sub):
            try:
                sr = client.get(sub, timeout=6.0, follow_redirects=True)
                if sr.status_code == 200:
                    pages_html.append(sr.text)
            except httpx.HTTPError:
                pass

    combined_text = " ".join(
        BeautifulSoup(h, "html.parser").get_text(" ", strip=True) for h in pages_html
    )

    # Detect Indian city strictly from word-bounded city mentions on company site
    detected_city = ""
    low_text = combined_text.lower()
    for token, canonical in INDIAN_CITY_MAP.items():
        if re.search(rf"\b{re.escape(token)}\b", low_text):
            detected_city = canonical
            break

    # Extract only emails on exact root domain
    email_re = re.compile(
        rf"(?<![A-Za-z0-9._%+-])([A-Za-z][A-Za-z0-9._+-]*@{re.escape(domain)})\b",
        flags=re.IGNORECASE,
    )
    found_emails: list[str] = []
    for raw_html in pages_html:
        cleaned = (
            raw_html.replace("\\u003e", " ")
            .replace("\\u003c", " ")
            .replace("u003e", " ")
            .replace("%20", " ")
        )
        for match in email_re.findall(cleaned):
            addr = match.lower().strip(".")
            local = addr.split("@", 1)[0]
            if local in EXCLUDED_EMAIL_PREFIXES or any(
                bad in local for bad in ("support", "customer", "refund", "grievance", "privacy", "legal")
            ):
                continue
            if any(addr.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".svg", ".webp")):
                continue
            if addr not in found_emails:
                found_emails.append(addr)

    founder_first = (founder_name.split()[0].lower() if founder_name.strip() else "")
    public_email = ""
    if found_emails:
        def rank_addr(e: str) -> tuple[int, str]:
            loc = e.split("@", 1)[0]
            if founder_first and (loc == founder_first or loc.startswith(f"{founder_first}.")):
                return (0, e)
            if classify_email_type(e, founder_name) == "founder_personal":
                return (1, e)
            if loc in ("founders", "founder", "hello", "hi", "team", "careers", "contact"):
                return (2, e)
            return (3, e)

        public_email = sorted(found_emails, key=rank_addr)[0]

    # Only extract founder college / past company if founder's name appears near it on site
    edu: list[str] = []
    past: list[str] = []
    if founder_name and founder_name.lower() in low_text:
        idx = low_text.find(founder_name.lower())
        window = combined_text[max(0, idx - 150) : idx + 500]
        edu = extract_verbatim_matches(window, KNOWN_COLLEGES)
        past = extract_verbatim_matches(window, KNOWN_COMPANIES, exclude_name=domain.split(".")[0])

    return final_home, detected_city, public_email, hiring_signal, edu, past


def parse_stellaris_detail(html_text: str, page_url: str) -> dict | None:
    """Extract startup metadata from a Stellaris Venture Partners portfolio detail page."""
    soup = BeautifulSoup(html_text, "html.parser")
    tokens = [t.strip() for t in soup.stripped_strings if t.strip()]
    if "back to portfolio page" not in [t.lower() for t in tokens]:
        return None

    lower_tokens = [t.lower() for t in tokens]
    start_idx = lower_tokens.index("back to portfolio page") + 1
    body = tokens[start_idx:]

    if len(body) < 6:
        return None
    name = body[0]

    # Find website URL in anchor tags
    ext_site = ""
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"].strip()
        if href.startswith("http") and not any(
            skip in href.lower()
            for skip in (
                "stellarisvp.com",
                "lnkd.in",
                "linkedin.com",
                "twitter.com",
                "x.com",
                "youtube.com",
                "forbes.com",
                "techcrunch.com",
                "economictimes",
                "inc42.com",
                "yourstory.com",
                "moneycontrol.com",
                "instagram.com",
                "facebook.com",
            )
        ):
            ext_site = href
            break
    if not ext_site:
        return None

    founder_name = ""
    founder_role = "Founder"
    stage = "Seed"
    partnered_year = 2023
    sectors_raw: list[str] = []
    description = ""

    for idx, tok in enumerate(body[1:25], start=1):
        low = tok.lower()
        if tok.startswith("http"):
            # Sectors sit between name and website
            sectors_raw = [x for x in body[1:idx] if len(x) < 35]
            # Description sits shortly after "No items found." or website
            for cand in body[idx + 1 : idx + 5]:
                if len(cand) > 35 and "no items found" not in cand.lower():
                    description = cand
                    break
        if low in ("founder", "founders") and idx + 1 < len(body):
            raw_founders = [
                part.strip()
                for part in re.split(r"[\r\n,|/]+", body[idx + 1])
                if part.strip()
            ]
            if raw_founders and len(raw_founders[0].split()) <= 4 and raw_founders[0].lower() not in ("partnered", "entry stage"):
                founder_name = raw_founders[0]
                if len(raw_founders) > 1:
                    founder_role = "Co-Founder"
        if low == "partnered" and idx + 1 < len(body) and body[idx + 1].isdigit():
            partnered_year = int(body[idx + 1])
        if low == "entry stage" and idx + 1 < len(body):
            raw_st = body[idx + 1]
            if "seed" in raw_st.lower():
                stage = "Seed"
            elif "series a" in raw_st.lower():
                stage = "Series A"
            elif "pre-seed" in raw_st.lower():
                stage = "Pre-Seed"

    if partnered_year < 2019 or not founder_name or not description:
        return None

    return {
        "name": name,
        "website": ext_site,
        "sectors_raw": sectors_raw,
        "description": description,
        "founder_name": founder_name,
        "founder_role": founder_role,
        "stage": stage,
        "source_url": page_url,
    }


def parse_peakxv_detail(html_text: str, page_url: str) -> dict | None:
    """Extract startup metadata from a Peak XV Partners public company page."""
    soup = BeautifulSoup(html_text, "html.parser")
    tokens = [t.strip() for t in soup.stripped_strings if t.strip()]
    low_tokens = [t.lower() for t in tokens]
    if "← back" not in low_tokens:
        return None

    idx0 = low_tokens.index("← back") + 1
    body = tokens[idx0:]
    low_body = [t.lower() for t in body]
    if len(body) < 8:
        return None

    name = body[0]
    description = body[1] if len(body[1]) > 25 else ""
    website = ""
    region = ""
    founded = 2022
    sectors_raw: list[str] = []
    founders: list[str] = []
    stage = "Seed"

    for i, tok in enumerate(low_body):
        if tok == "website" and i + 1 < len(body) and body[i + 1].startswith("http"):
            website = body[i + 1]
        elif tok == "sector":
            j = i + 1
            while j < len(body) and low_body[j] not in ("founded", "partnered", "current stage", "region"):
                if body[j] != ";":
                    sectors_raw.append(body[j])
                j += 1
        elif tok == "founded" and i + 1 < len(body) and body[i + 1].isdigit():
            founded = int(body[i + 1])
        elif tok == "investment stage":
            j = i + 1
            stage_vals: list[str] = []
            while j < len(body) and low_body[j] not in ("region", "founders", "founder"):
                if body[j] != ";":
                    stage_vals.append(body[j].lower())
                j += 1
            joined_st = " ".join(stage_vals)
            if "seed" in joined_st or "surge" in joined_st:
                stage = "Seed"
            elif "venture" in joined_st:
                stage = "Series A"
            else:
                return None  # Skip late/growth/IPO companies
        elif tok == "region" and i + 1 < len(body):
            region = body[i + 1]
        elif tok in ("founders", "founder"):
            j = i + 1
            while j < len(body) and not low_body[j].startswith("for media") and low_body[j] not in ("offices", "navigation"):
                cand = body[j]
                if 1 < len(cand.split()) <= 4 and "@" not in cand:
                    founders.append(cand)
                j += 1
            break

    if "india" not in region.lower() or founded < 2019 or not website or not description or not founders:
        return None

    return {
        "name": name,
        "website": website,
        "sectors_raw": sectors_raw,
        "description": description,
        "founder_name": founders[0],
        "founder_role": "Co-Founder" if len(founders) > 1 else "Founder",
        "stage": stage,
        "source_url": page_url,
    }


def enrich_and_collect_nonyc(csv_path: Path, target_nonyc: int = 18) -> dict:
    """Upgrade existing CSV with `email_type` and append 15-20 verified non-YC Indian startups."""
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        existing_rows = list(csv.DictReader(f))

    # Keep only previously collected YC rows on re-run so script is idempotent
    base_rows = [r for r in existing_rows if "ycombinator.com" in (r.get("source_url") or "")]
    seen_domains: set[str] = set()
    for row in base_rows:
        row["email_type"] = classify_email_type(row.get("public_email") or "", row.get("founder_name") or "")
        seen_domains.add(normalize_domain(row["domain"]))

    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/json"}
    nonyc_rows: list[dict[str, str]] = []
    today_iso = date.today().isoformat()

    with httpx.Client(headers=headers, follow_redirects=True) as client:
        robots = RobotsCache(client)

        # Build complete YC domain exclusion set so 0 YC startups sneak into non-YC batch
        yc_data = client.get(YC_OSS_INDEX_URL, timeout=25.0).json()
        yc_domains = {
            normalize_domain(str(c.get("website") or ""))
            for c in yc_data
            if c.get("website")
        }

        candidate_pages: list[tuple[str, str]] = []

        # 1. Stellaris Venture Partners (India early-stage tech portfolio)
        stellaris_index = "https://www.stellarisvp.com/portfolio/"
        if robots.can_fetch(stellaris_index):
            sr = client.get(stellaris_index, timeout=15.0)
            if sr.status_code == 200:
                ssoup = BeautifulSoup(sr.text, "html.parser")
                for a_tag in ssoup.find_all("a", href=True):
                    href = a_tag["href"].strip()
                    full = urljoin(stellaris_index, href)
                    if "/portfolio/" in full and full.rstrip("/") != stellaris_index.rstrip("/"):
                        if ("stellaris", full) not in candidate_pages:
                            candidate_pages.append(("stellaris", full))

        # 2. Peak XV Partners (India Seed/Surge/Series A tech companies)
        peak_index = "https://www.peakxv.com/our-companies/"
        if robots.can_fetch(peak_index):
            pr = client.get(peak_index, timeout=20.0)
            if pr.status_code == 200:
                psoup = BeautifulSoup(pr.text, "html.parser")
                for a_tag in psoup.find_all("a", href=True):
                    href = a_tag["href"].strip()
                    if href.startswith("/companies/"):
                        full = f"https://www.peakxv.com{href}"
                        if ("peakxv", full) not in candidate_pages:
                            candidate_pages.append(("peakxv", full))

        print(f"Discovered {len(candidate_pages)} non-YC portfolio candidate pages...")

        # Interleave Peak XV and Stellaris so both non-YC public directories are represented
        stellaris_pages = [p for p in candidate_pages if p[0] == "stellaris"]
        peakxv_pages = [p for p in candidate_pages if p[0] == "peakxv"]
        interleaved: list[tuple[str, str]] = []
        for idx_p in range(max(len(stellaris_pages), len(peakxv_pages))):
            if idx_p < len(peakxv_pages):
                interleaved.append(peakxv_pages[idx_p])
            if idx_p < len(stellaris_pages):
                interleaved.append(stellaris_pages[idx_p])

        for kind, page_url in interleaved:
            if len(nonyc_rows) >= target_nonyc:
                break
            if not robots.can_fetch(page_url):
                continue
            try:
                resp = client.get(page_url, timeout=10.0)
                if resp.status_code != 200:
                    continue
            except httpx.HTTPError:
                continue

            parsed = (
                parse_stellaris_detail(resp.text, page_url)
                if kind == "stellaris"
                else parse_peakxv_detail(resp.text, page_url)
            )
            if not parsed:
                continue

            raw_dom = normalize_domain(parsed["website"])
            if (
                not raw_dom
                or "." not in raw_dom
                or raw_dom in yc_domains
                or raw_dom in seen_domains
                or raw_dom in SHARED_PLATFORM_HOSTS
            ):
                continue

            # Prefer software / AI / SaaS / devtools / fintech / healthtech
            sectors = extract_sectors(parsed["sectors_raw"], "", "")
            live_site, site_city, pub_email, hiring_sig, edu, past = inspect_company_site_with_city(
                client,
                robots,
                parsed["website"],
                raw_dom,
                parsed["founder_name"],
            )
            if not live_site:
                continue

            canon_dom = normalize_domain(live_site)
            if (
                not canon_dom
                or canon_dom in yc_domains
                or canon_dom in seen_domains
                or canon_dom in SHARED_PLATFORM_HOSTS
            ):
                continue

            # Require a verified Indian city from either portfolio text or company website
            page_city = detect_indian_city(resp.text)
            city = site_city or page_city
            if not city:
                continue

            email_type = classify_email_type(pub_email, parsed["founder_name"])
            seen_domains.add(canon_dom)
            row = {
                "name": parsed["name"],
                "website": f"https://{canon_dom}",
                "domain": canon_dom,
                "sector": ";".join(sectors),
                "city": city,
                "stage": parsed["stage"],
                "team_size": "",
                "description": parsed["description"].replace("\r", " ").replace("\n", " ").strip(),
                "why_i_would_join": build_why_join(parsed["name"], sectors, parsed["description"]),
                "hiring_signal": hiring_sig,
                "founder_name": parsed["founder_name"],
                "founder_role": parsed["founder_role"],
                "founder_education": ";".join(edu),
                "founder_past_companies": ";".join(past),
                "source_url": parsed["source_url"],
                "public_email": pub_email,
                "email_type": email_type,
                "collected_at": today_iso,
            }
            nonyc_rows.append(row)
            print(
                f"[Non-YC {len(nonyc_rows):02d}/{target_nonyc}] {row['name']} ({canon_dom}) | "
                f"{row['city']} | {row['founder_name']} | email={pub_email or '-'} ({email_type or 'blank'})"
            )
            time.sleep(0.15)

    all_rows = base_rows + nonyc_rows
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS_V2)
        writer.writeheader()
        writer.writerows(all_rows)

    counts = {
        "total_rows": len(all_rows),
        "yc_rows": len(base_rows),
        "non_yc_rows": len(nonyc_rows),
        "email_type_counts": {
            "generic_inbox": sum(1 for r in all_rows if r["email_type"] == "generic_inbox"),
            "founder_personal": sum(1 for r in all_rows if r["email_type"] == "founder_personal"),
            "blank": sum(1 for r in all_rows if r["email_type"] == ""),
        },
    }
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "startups.csv",
    )
    parser.add_argument("--target-nonyc", type=int, default=18)
    args = parser.parse_args()
    summary = enrich_and_collect_nonyc(args.csv, target_nonyc=args.target_nonyc)
    print("\nDataset v2 summary:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
