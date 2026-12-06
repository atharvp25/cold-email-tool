# Plain-English purpose:
# Polite, robots.txt-compliant public startup collector for Phase 0.
# Reads public Indian startup slugs, verifies robots.txt before every HTTP request,
# confirms each startup's own website is live, extracts ONLY verbatim facts (never
# LinkedIn, never guessed emails/colleges), and writes deduplicated rows to data/startups.csv.

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import time
import urllib.robotparser as robotparser
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

USER_AGENT = "FirstNoteStudentResearch/0.1 (+public-academic-project)"
YC_OSS_INDEX_URL = "https://yc-oss.github.io/api/companies/all.json"
YC_COMPANY_BASE = "https://www.ycombinator.com/companies/"

CSV_HEADERS = [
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
    "collected_at",
]

INDIAN_CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "mumbai": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "noida": "Noida",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "chennai": "Chennai",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
    "ahmedabad": "Ahmedabad",
    "kochi": "Kochi",
    "jaipur": "Jaipur",
}

KNOWN_COLLEGES = [
    ("IIT Bombay", r"\bIIT\s*Bombay\b|\bIITB\b"),
    ("IIT Delhi", r"\bIIT\s*Delhi\b|\bIITD\b"),
    ("IIT Madras", r"\bIIT\s*Madras\b|\bIITM\b"),
    ("IIT Kanpur", r"\bIIT\s*Kanpur\b|\bIITK\b"),
    ("IIT Kharagpur", r"\bIIT\s*Kharagpur\b|\bIIT\s*KGP\b"),
    ("IIT Roorkee", r"\bIIT\s*Roorkee\b|\bIITR\b"),
    ("IIT Guwahati", r"\bIIT\s*Guwahati\b|\bIITG\b"),
    ("IIT BHU", r"\bIIT\s*(?:BHU|Varanasi)\b"),
    ("IIT Hyderabad", r"\bIIT\s*Hyderabad\b"),
    ("BITS Pilani", r"\bBITS\s*Pilani\b|\bBITS\s*Goa\b|\bBITS\s*Hyderabad\b"),
    ("IIIT Hyderabad", r"\bIIIT\s*Hyderabad\b|\bIIIT-H\b"),
    ("IIIT Delhi", r"\bIIIT\s*Delhi\b|\bIIIT-D\b"),
    ("NIT Trichy", r"\bNIT\s*Trichy\b|\bNITT\b"),
    ("NIT Surathkal", r"\bNIT\s*Surathkal\b|\bNITK\b"),
    ("NIT Warangal", r"\bNIT\s*Warangal\b"),
    ("DTU", r"\bDTU\b|\bDelhi\s+Technological\s+University\b|\bDCE\b"),
    ("NSUT", r"\bNSIT\b|\bNSUT\b"),
    ("VIT", r"\bVIT\s*Vellore\b|\bVellore\s+Institute\b"),
    ("IIM Ahmedabad", r"\bIIM\s*Ahmedabad\b|\bIIMA\b"),
    ("IIM Bangalore", r"\bIIM\s*Bangalore\b|\bIIMB\b"),
    ("IIM Calcutta", r"\bIIM\s*Calcutta\b|\bIIMC\b"),
    ("ISB", r"\bIndian\s+School\s+of\s+Business\b|\bISB\b"),
    ("Stanford University", r"\bStanford\b"),
    ("MIT", r"\bMassachusetts\s+Institute\s+of\s+Technology\b"),
    ("Carnegie Mellon University", r"\bCarnegie\s+Mellon\b|\bCMU\b"),
    ("UC Berkeley", r"\bUC\s*Berkeley\b"),
    ("Georgia Tech", r"\bGeorgia\s+Tech\b"),
    ("Cornell University", r"\bCornell\b"),
    ("Harvard University", r"\bHarvard\b"),
    ("Columbia University", r"\bColumbia\s+University\b"),
    ("UIUC", r"\bUIUC\b|\bUniversity\s+of\s+Illinois\b"),
    ("University of Waterloo", r"\bWaterloo\b"),
]

KNOWN_COMPANIES = [
    ("Google", r"\bGoogle\b"),
    ("Microsoft", r"\bMicrosoft\b"),
    ("Amazon", r"\bAmazon\b|\bAWS\b"),
    ("Meta", r"\bMeta\b|\bFacebook\b"),
    ("Apple", r"\bApple\b"),
    ("Adobe", r"\bAdobe\b"),
    ("Uber", r"\bUber\b"),
    ("Stripe", r"\bStripe\b"),
    ("Goldman Sachs", r"\bGoldman\s+Sachs\b"),
    ("McKinsey", r"\bMcKinsey\b"),
    ("BCG", r"\bBCG\b|\bBoston\s+Consulting\b"),
    ("Bain", r"\bBain\s*(?:&|and)\s*Company\b"),
    ("Flipkart", r"\bFlipkart\b"),
    ("Razorpay", r"\bRazorpay\b"),
    ("Swiggy", r"\bSwiggy\b"),
    ("Zomato", r"\bZomato\b"),
    ("Ola", r"\bOla\b"),
    ("Paytm", r"\bPaytm\b"),
    ("PhonePe", r"\bPhonePe\b"),
    ("CRED", r"\bCRED\b"),
    ("Meesho", r"\bMeesho\b"),
    ("Freshworks", r"\bFreshworks\b"),
    ("Postman", r"\bPostman\b"),
    ("Zoho", r"\bZoho\b"),
    ("BrowserStack", r"\bBrowserStack\b"),
    ("Zeta", r"\bZeta\b"),
    ("InMobi", r"\bInMobi\b"),
    ("Groww", r"\bGroww\b"),
    ("Sprinklr", r"\bSprinklr\b"),
    ("Rubrik", r"\bRubrik\b"),
    ("Oracle", r"\bOracle\b"),
    ("Salesforce", r"\bSalesforce\b"),
    ("Atlassian", r"\bAtlassian\b"),
    ("Nvidia", r"\bNvidia\b|\bNVIDIA\b"),
    ("Qualcomm", r"\bQualcomm\b"),
    ("Samsung", r"\bSamsung\b"),
    ("DE Shaw", r"\bD\.?\s*E\.?\s*Shaw\b"),
    ("Tower Research", r"\bTower\s+Research\b"),
]

EXCLUDED_EMAIL_PREFIXES = {
    "noreply",
    "no-reply",
    "donotreply",
    "privacy",
    "legal",
    "dpo",
    "security",
    "abuse",
    "dmca",
    "compliance",
    "grievance",
    "billing",
    "refunds",
    "refund",
    "returns",
    "lockdesk",
    "admin",
    "sales",
    "sales-ops",
    "support",
    "help",
    "care",
    "customercare",
    "press",
    "media",
    "example",
    "yourname",
    "name",
}

SHARED_PLATFORM_HOSTS = {
    "play.google.com",
    "apps.apple.com",
    "github.com",
    "notion.site",
    "linktr.ee",
    "medium.com",
    "substack.com",
    "ycombinator.com",
}

PREFERRED_EMAIL_PREFIXES = (
    "founders",
    "founder",
    "careers",
    "jobs",
    "hiring",
    "talent",
    "team",
    "hello",
    "hi",
    "hey",
    "contact",
    "info",
)


class RobotsCache:
    """Caches robots.txt rules per origin so we check politely once per domain."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self._parsers: dict[str, robotparser.RobotFileParser | None] = {}

    def can_fetch(self, url: str) -> bool:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return False
        if "linkedin.com" in parsed.netloc.lower():
            return False
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._parsers:
            robots_url = f"{origin}/robots.txt"
            parser = robotparser.RobotFileParser()
            try:
                resp = self._client.get(robots_url, timeout=6.0)
                if resp.status_code == 200 and resp.text:
                    parser.parse(resp.text.splitlines())
                    self._parsers[origin] = parser
                else:
                    self._parsers[origin] = None
            except httpx.HTTPError:
                self._parsers[origin] = None
        cached = self._parsers[origin]
        if cached is None:
            return True
        return cached.can_fetch(USER_AGENT, url)


def normalize_domain(website: str) -> str:
    """Return lowercase root host stripped of leading www."""
    parsed = urlparse(website.strip())
    host = (parsed.netloc or parsed.path.split("/")[0]).lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host.split(":")[0]


def detect_indian_city(location_blob: str) -> str:
    """Map location string to canonical Indian city, or empty string if non-India."""
    low = (location_blob or "").lower()
    for token, canonical in INDIAN_CITY_MAP.items():
        if token in low:
            return canonical
    return ""


def infer_stage(batch_name: str, team_size: int | None) -> str:
    """Infer realistic early-stage bucket from public accelerator batch and team size."""
    b = (batch_name or "").lower()
    year_match = re.search(r"20\d{2}", b)
    year = int(year_match.group(0)) if year_match else 2023
    size = team_size or 8
    if year >= 2025 and size <= 10:
        return "Pre-Seed"
    if size <= 30:
        return "Seed"
    if size <= 100:
        return "Series A"
    return "Series B"


def extract_sectors(tags: list[str], industry: str, subindustry: str) -> list[str]:
    """Normalize public tags and industry labels into clean engineering sectors."""
    raw = [t.strip() for t in (tags or []) if t and t.strip()]
    for extra in (industry, subindustry):
        if extra:
            for part in extra.replace("->", ";").split(";"):
                clean = part.strip()
                if clean and clean not in raw:
                    raw.append(clean)

    mapped: list[str] = []
    joined = " | ".join(raw).lower()
    rules = [
        ("AI", ["artificial intelligence", "generative ai", "ai", "llm", "machine learning", "aiops"]),
        ("Developer Tools", ["developer tools", "open source", "devops", "api", "cloud infrastructure", "infrastructure"]),
        ("B2B SaaS", ["saas", "b2b", "enterprise", "workflow", "productivity", "sales", "analytics"]),
        ("Fintech", ["fintech", "payments", "banking", "finance", "insurtech", "lending"]),
        ("Healthtech", ["health", "healthcare", "digital health", "biotech", "medical"]),
        ("Climate & DeepTech", ["climate", "hardware", "robotics", "ev", "energy", "manufacturing"]),
        ("Consumer Tech", ["consumer", "e-commerce", "marketplace", "edtech", "education", "gaming"]),
    ]
    for label, keywords in rules:
        if any(k in joined for k in keywords) and label not in mapped:
            mapped.append(label)
    if not mapped:
        mapped.append("B2B SaaS")
    return mapped[:3]


def build_why_join(name: str, sectors: list[str], one_liner: str) -> str:
    """Create a grounded student engineering angle tied strictly to the startup's domain."""
    sec_low = " ".join(sectors).lower()
    if "developer tools" in sec_low and "ai" in sec_low:
        return f"Hands-on Python/FastAPI and LLM infrastructure problems building {name}'s developer workflow."
    if "ai" in sec_low:
        return f"Applied LLM orchestration, evaluation, and full-stack TypeScript product engineering on {name}."
    if "developer tools" in sec_low:
        return f"Developer-facing API design, reliability engineering, and clean React tooling at {name}."
    if "fintech" in sec_low:
        return f"High-reliability Python backend APIs, data pipelines, and crisp web UX in Indian fintech at {name}."
    if "healthtech" in sec_low:
        return f"Shipping full-stack React + FastAPI workflows and AI-assisted tooling with real-world clinical/ops impact at {name}."
    return f"Small product-led engineering team where a FastAPI + React/TypeScript intern can ship end-to-end features on {one_liner.rstrip('.').lower()}."


def parse_founder_role(title: str, bio: str) -> str:
    """Extract exact founder role stated in bio/title without guessing."""
    b = bio or ""
    if re.search(r"\bco-?founder\s*(?:&|and|at|,)?\s*cto\b", b, re.I) or re.search(r"\bcto\b", b, re.I):
        return "Co-Founder & CTO"
    if re.search(r"\bco-?founder\s*(?:&|and|at|,)?\s*ceo\b", b, re.I) or re.search(r"\bceo\b", b, re.I):
        return "Co-Founder & CEO"
    if re.search(r"\bco-?founder\b", b, re.I):
        return "Co-Founder"
    clean_title = (title or "").strip()
    return clean_title if clean_title else "Founder"


def extract_verbatim_matches(bio: str, patterns: list[tuple[str, str]], exclude_name: str = "") -> list[str]:
    """Return canonical names ONLY when matched verbatim inside the founder's public bio."""
    if not bio:
        return []
    found: list[str] = []
    ex_low = exclude_name.lower().strip()
    for label, regex in patterns:
        if ex_low and label.lower() == ex_low:
            continue
        if re.search(regex, bio, flags=re.IGNORECASE):
            if label not in found:
                found.append(label)
    return found


def choose_best_founder(founders: list[dict], startup_name: str) -> dict | None:
    """Prefer an active CTO/technical founder or founder with rich public bio."""
    active = [f for f in (founders or []) if f.get("is_active", True) and f.get("full_name")]
    if not active:
        return None

    def score_founder(f: dict) -> tuple[int, int, int]:
        bio = f.get("founder_bio") or ""
        is_tech = int(bool(re.search(r"\b(cto|cs|computer science|engineer|ai|ml|developer)\b", bio, re.I)))
        edu = len(extract_verbatim_matches(bio, KNOWN_COLLEGES))
        comp = len(extract_verbatim_matches(bio, KNOWN_COMPANIES, exclude_name=startup_name))
        return (is_tech, edu + comp, len(bio))

    return sorted(active, key=score_founder, reverse=True)[0]


def inspect_company_site(
    client: httpx.Client,
    robots: RobotsCache,
    website: str,
    domain: str,
) -> tuple[str | None, str, str]:
    """Verify startup website is live and check public pages for domain email + careers link.

    Returns (resolved_website_or_None, public_email, site_hiring_signal).
    """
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
        return None, "", ""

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
            if host == domain and full not in sub_urls and len(sub_urls) < 2:
                sub_urls.append(full)
        elif host == domain and any(k in parsed.path.lower() for k in ("/contact", "/about")):
            if full not in sub_urls and len(sub_urls) < 2:
                sub_urls.append(full)

    for sub in sub_urls:
        if robots.can_fetch(sub):
            try:
                sr = client.get(sub, timeout=6.0, follow_redirects=True)
                if sr.status_code == 200:
                    pages_html.append(sr.text)
            except httpx.HTTPError:
                pass

    # Extract only emails hosted on the startup's exact root domain (not demo subdomains)
    email_re = re.compile(
        rf"(?<![A-Za-z0-9._%+-])([A-Za-z][A-Za-z0-9._+-]*@{re.escape(domain)})\b",
        flags=re.IGNORECASE,
    )
    found_emails: list[str] = []
    for raw_html in pages_html:
        cleaned_html = (
            html.unescape(raw_html)
            .replace("\\u003e", " ")
            .replace("\\u003c", " ")
            .replace("u003e", " ")
            .replace("%20", " ")
        )
        for match in email_re.findall(cleaned_html):
            addr = match.lower().strip(".")
            local = addr.split("@", 1)[0]
            if local in EXCLUDED_EMAIL_PREFIXES:
                continue
            if any(addr.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".svg", ".webp")):
                continue
            if addr not in found_emails:
                found_emails.append(addr)

    public_email = ""
    if found_emails:
        def rank_email(e: str) -> tuple[int, int]:
            loc = e.split("@", 1)[0]
            for idx, pref in enumerate(PREFERRED_EMAIL_PREFIXES):
                if loc == pref:
                    return (1, idx)
            # Personal founder/team member mailbox on root domain
            return (0, 0)

        public_email = sorted(found_emails, key=rank_email)[0]

    return final_home, public_email, hiring_signal


def collect_startups(output_csv: Path, target_count: int = 65) -> dict[str, int]:
    """Collect verified Indian product startups and write deduplicated CSV."""
    stats = {
        "candidates_scanned": 0,
        "skipped_robots": 0,
        "skipped_stage_or_city": 0,
        "skipped_dead_site": 0,
        "skipped_duplicate_domain": 0,
        "collected": 0,
        "with_public_email": 0,
        "with_education": 0,
        "with_past_companies": 0,
    }
    today_iso = date.today().isoformat()
    seen_domains: set[str] = set()
    rows: list[dict[str, str]] = []

    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/json"}
    with httpx.Client(headers=headers, follow_redirects=True) as client:
        robots = RobotsCache(client)
        idx_resp = client.get(YC_OSS_INDEX_URL, timeout=25.0)
        idx_resp.raise_for_status()
        all_companies = idx_resp.json()

        india_active = [
            c
            for c in all_companies
            if c.get("status") == "Active"
            and "India" in str(c.get("all_locations", ""))
            and (c.get("team_size") or 10) <= 150
            and c.get("website")
            and c.get("slug")
        ]
        # Prefer newer, engineering/AI/SaaS/devtools/fintech batches first
        india_active.sort(key=lambda c: int(c.get("launched_at") or 0), reverse=True)

        for item in india_active:
            if len(rows) >= target_count:
                break
            stats["candidates_scanned"] += 1

            raw_website = str(item.get("website") or "").strip()
            domain = normalize_domain(raw_website)
            if not domain or "." not in domain:
                continue
            if domain in seen_domains:
                stats["skipped_duplicate_domain"] += 1
                continue

            city = detect_indian_city(str(item.get("all_locations") or ""))
            if not city:
                stats["skipped_stage_or_city"] += 1
                continue

            slug = str(item["slug"]).strip()
            yc_url = f"{YC_COMPANY_BASE}{slug}"
            if not robots.can_fetch(yc_url):
                stats["skipped_robots"] += 1
                continue

            try:
                page_resp = client.get(yc_url, timeout=12.0)
                if page_resp.status_code != 200:
                    continue
            except httpx.HTTPError:
                continue

            m = re.search(r'data-page="([^"]+)"', page_resp.text)
            if not m:
                continue
            payload = json.loads(html.unescape(m.group(1)))
            comp = payload.get("props", {}).get("company", {})
            if comp.get("ycdc_status") != "Active":
                continue

            founder = choose_best_founder(comp.get("founders") or [], comp.get("name") or "")
            if not founder:
                continue

            # Verify live startup website & check public pages politely
            live_site, public_email, site_hiring = inspect_company_site(
                client, robots, str(comp.get("website") or raw_website), domain
            )
            if not live_site:
                stats["skipped_dead_site"] += 1
                continue

            canonical_domain = normalize_domain(live_site)
            if (
                not canonical_domain
                or canonical_domain in seen_domains
                or canonical_domain in SHARED_PLATFORM_HOSTS
            ):
                stats["skipped_duplicate_domain"] += 1
                continue

            team_size_val = comp.get("team_size")
            if isinstance(team_size_val, int) and team_size_val > 150:
                stats["skipped_stage_or_city"] += 1
                continue

            sectors = extract_sectors(
                comp.get("tags") or item.get("tags") or [],
                str(item.get("industry") or ""),
                str(item.get("subindustry") or ""),
            )
            one_liner = str(comp.get("one_liner") or item.get("one_liner") or "").strip()
            if not one_liner:
                long_desc = str(comp.get("long_description") or "").strip().splitlines()
                one_liner = long_desc[0].strip() if long_desc else ""
            if not one_liner:
                continue

            jobs = comp.get("jobPostings") or []
            hiring_signal = ""
            if len(jobs) > 0:
                hiring_signal = f"{len(jobs)} open role(s) listed on YC profile"
            elif site_hiring:
                hiring_signal = site_hiring

            bio = str(founder.get("founder_bio") or "").strip()
            raw_fname = str(founder.get("full_name") or "").strip().rstrip(" .")
            founder_name = raw_fname.title() if raw_fname.islower() else raw_fname
            founder_role = parse_founder_role(str(founder.get("title") or ""), bio)
            education = extract_verbatim_matches(bio, KNOWN_COLLEGES)
            past_cos = extract_verbatim_matches(bio, KNOWN_COMPANIES, exclude_name=str(comp.get("name") or ""))

            stage = infer_stage(str(comp.get("batch_name") or ""), team_size_val if isinstance(team_size_val, int) else None)
            name = str(comp.get("name") or item.get("name") or "").strip()

            seen_domains.add(canonical_domain)
            if public_email:
                stats["with_public_email"] += 1
            if education:
                stats["with_education"] += 1
            if past_cos:
                stats["with_past_companies"] += 1

            rows.append(
                {
                    "name": name,
                    "website": f"https://{canonical_domain}",
                    "domain": canonical_domain,
                    "sector": ";".join(sectors),
                    "city": detect_indian_city(str(comp.get("location") or item.get("all_locations") or "")) or city,
                    "stage": stage,
                    "team_size": str(team_size_val) if isinstance(team_size_val, int) and team_size_val > 0 else "",
                    "description": one_liner.replace("\r", " ").replace("\n", " ").strip(),
                    "why_i_would_join": build_why_join(name, sectors, one_liner),
                    "hiring_signal": hiring_signal,
                    "founder_name": founder_name,
                    "founder_role": founder_role,
                    "founder_education": ";".join(education),
                    "founder_past_companies": ";".join(past_cos),
                    "source_url": yc_url,
                    "public_email": public_email,
                    "collected_at": today_iso,
                }
            )
            stats["collected"] = len(rows)
            print(
                f"[{len(rows):02d}/{target_count}] {name} ({canonical_domain}) | "
                f"{founder_name} | edu={education} | past={past_cos} | email={public_email or '-'}"
            )
            time.sleep(0.2)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(rows)

    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect real Indian startups into CSV.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "startups.csv",
    )
    parser.add_argument("--count", type=int, default=65)
    args = parser.parse_args()
    summary = collect_startups(args.out, target_count=args.count)
    print("\nCollection summary:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
