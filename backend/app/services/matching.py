# Plain-English purpose:
# Deterministic 100-point founder-matching engine (ZERO LLM calls).
# Scores every founder across 6 transparent buckets using ONLY confirmed, non-removed
# student facts, explains every single point, and excludes `doNotContact` or email-less
# founders from the `sendable` pool.

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

from app.models.email_candidate import EmailCandidateDocument
from app.models.person import PersonDocument
from app.models.profile import FactItem, ProfileDocument
from app.models.startup import StartupDocument
from app.schemas.people import (
    ConnectionBadgeItem,
    EmailBadgeSummary,
    ScoreBreakdownItem,
)

USABLE_EMAIL_STATUSES = {"public", "smtp_verified", "catch_all", "guessed_mx_ok"}

EMAIL_STATUS_PRIORITY = {
    "public": 0,
    "smtp_verified": 1,
    "guessed_mx_ok": 2,
    "catch_all": 3,
    "unknown": 4,
    "invalid": 5,
}

COLLEGE_ALIASES: list[tuple[str, re.Pattern[str]]] = [
    ("IIT Bombay", re.compile(r"\b(?:IIT\s*Bombay|IITB|Indian Institute of Technology[, ]*Bombay)\b", re.I)),
    ("IIT Delhi", re.compile(r"\b(?:IIT\s*Delhi|IITD|Indian Institute of Technology[, ]*Delhi)\b", re.I)),
    ("IIT Madras", re.compile(r"\b(?:IIT\s*Madras|IITM|Indian Institute of Technology[, ]*Madras)\b", re.I)),
    ("IIT Kanpur", re.compile(r"\b(?:IIT\s*Kanpur|IITK|Indian Institute of Technology[, ]*Kanpur)\b", re.I)),
    ("IIT Kharagpur", re.compile(r"\b(?:IIT\s*Kharagpur|IIT\s*KGP|Indian Institute of Technology[, ]*Kharagpur)\b", re.I)),
    ("IIT Roorkee", re.compile(r"\b(?:IIT\s*Roorkee|IITR|Indian Institute of Technology[, ]*Roorkee)\b", re.I)),
    ("IIT Guwahati", re.compile(r"\b(?:IIT\s*Guwahati|IITG|Indian Institute of Technology[, ]*Guwahati)\b", re.I)),
    ("IIT BHU", re.compile(r"\b(?:IIT\s*BHU|IIT\s*Varanasi)\b", re.I)),
    ("BITS Pilani", re.compile(r"\b(?:BITS\s*Pilani|BITS\s*Goa|BITS\s*Hyderabad|Birla Institute of Technology)\b", re.I)),
    ("IIIT Hyderabad", re.compile(r"\b(?:IIIT\s*Hyderabad|IIIT-H)\b", re.I)),
    ("IIIT Delhi", re.compile(r"\b(?:IIIT\s*Delhi|IIIT-D)\b", re.I)),
    ("NIT Trichy", re.compile(r"\b(?:NIT\s*Trichy|NITT)\b", re.I)),
    ("NIT Surathkal", re.compile(r"\b(?:NIT\s*Surathkal|NITK)\b", re.I)),
    ("DTU", re.compile(r"\b(?:DTU|Delhi Technological University|DCE)\b", re.I)),
    ("NSUT", re.compile(r"\b(?:NSUT|NSIT)\b", re.I)),
    ("VIT", re.compile(r"\b(?:VIT\s*Vellore|Vellore Institute of Technology)\b", re.I)),
    ("ISB", re.compile(r"\b(?:ISB|Indian School of Business)\b", re.I)),
    ("IIM Ahmedabad", re.compile(r"\b(?:IIM\s*Ahmedabad|IIMA)\b", re.I)),
    ("IIM Bangalore", re.compile(r"\b(?:IIM\s*Bangalore|IIMB)\b", re.I)),
    ("IIM Calcutta", re.compile(r"\b(?:IIM\s*Calcutta|IIMC)\b", re.I)),
    ("Stanford University", re.compile(r"\bStanford\b", re.I)),
    ("Carnegie Mellon University", re.compile(r"\b(?:Carnegie Mellon|CMU)\b", re.I)),
    ("Harvard University", re.compile(r"\bHarvard\b", re.I)),
    ("Columbia University", re.compile(r"\bColumbia University\b", re.I)),
    ("University of Waterloo", re.compile(r"\bWaterloo\b", re.I)),
]

COMPANY_ALIASES: list[tuple[str, re.Pattern[str]]] = [
    ("Google", re.compile(r"\bGoogle\b", re.I)),
    ("Microsoft", re.compile(r"\bMicrosoft\b", re.I)),
    ("Amazon", re.compile(r"\b(?:Amazon|AWS)\b", re.I)),
    ("Meta", re.compile(r"\b(?:Meta|Facebook)\b", re.I)),
    ("Apple", re.compile(r"\bApple\b", re.I)),
    ("Adobe", re.compile(r"\bAdobe\b", re.I)),
    ("Stripe", re.compile(r"\bStripe\b", re.I)),
    ("Uber", re.compile(r"\bUber\b", re.I)),
    ("Goldman Sachs", re.compile(r"\bGoldman Sachs\b", re.I)),
    ("McKinsey", re.compile(r"\bMcKinsey\b", re.I)),
    ("BCG", re.compile(r"\b(?:BCG|Boston Consulting)\b", re.I)),
    ("Flipkart", re.compile(r"\bFlipkart\b", re.I)),
    ("Razorpay", re.compile(r"\bRazorpay\b", re.I)),
    ("Swiggy", re.compile(r"\bSwiggy\b", re.I)),
    ("Zomato", re.compile(r"\bZomato\b", re.I)),
    ("Ola", re.compile(r"\bOla\b", re.I)),
    ("Paytm", re.compile(r"\bPaytm\b", re.I)),
    ("PhonePe", re.compile(r"\bPhonePe\b", re.I)),
    ("CRED", re.compile(r"\bCRED\b", re.I)),
    ("Freshworks", re.compile(r"\bFreshworks\b", re.I)),
    ("Postman", re.compile(r"\bPostman\b", re.I)),
    ("BrowserStack", re.compile(r"\bBrowserStack\b", re.I)),
]

TECH_CAPABILITY_RULES: list[tuple[str, re.Pattern[str], re.Pattern[str]]] = [
    (
        "Python / FastAPI",
        re.compile(r"\b(?:python|fastapi|django|flask|asyncio)\b", re.I),
        re.compile(r"\b(?:python|fastapi|api|backend|data|ai|ml|infrastructure|automation|saas)\b", re.I),
    ),
    (
        "React / TypeScript",
        re.compile(r"\b(?:react|typescript|javascript|next\.?js|tailwind|frontend)\b", re.I),
        re.compile(r"\b(?:react|typescript|web|saas|platform|ui|frontend|product|workflow|dashboard)\b", re.I),
    ),
    (
        "LLM / Applied AI",
        re.compile(r"\b(?:llm|rag|langchain|openai|agents?|genai|machine learning|pytorch|ai)\b", re.I),
        re.compile(r"\b(?:ai|llm|agent|agentic|voice|copilot|model|inference|automation|ml)\b", re.I),
    ),
    (
        "Developer Tools & APIs",
        re.compile(r"\b(?:api|rest|graphql|sdk|cli|open[- ]source|developer|devtools|websocket)\b", re.I),
        re.compile(r"\b(?:developer|open[- ]source|api|sdk|testing|observability|devops|reliability|code)\b", re.I),
    ),
    (
        "Databases & Cloud Infra",
        re.compile(r"\b(?:mongodb|postgres|postgresql|sql|redis|docker|kubernetes|aws|gcp)\b", re.I),
        re.compile(r"\b(?:cloud|data|infrastructure|scale|pipeline|platform|enterprise|payments|fintech)\b", re.I),
    ),
]


@dataclass
class MatchComputation:
    """Complete deterministic scoring output for a single founder."""

    score: int
    reason: str
    sendable: bool
    email_summary: EmailBadgeSummary
    connections: list[ConnectionBadgeItem]
    breakdown: list[ScoreBreakdownItem]


def select_best_email(candidates: list[EmailCandidateDocument]) -> EmailBadgeSummary:
    """Choose the highest-confidence email candidate for a founder."""
    if not candidates:
        return EmailBadgeSummary(status="missing", usable=False)

    ordered = sorted(
        candidates,
        key=lambda c: (
            EMAIL_STATUS_PRIORITY.get(c.status, 99),
            0 if c.emailType == "founder_personal" else 1,
        ),
    )
    best = ordered[0]
    usable = best.status in USABLE_EMAIL_STATUSES
    return EmailBadgeSummary(
        address=best.address,
        status=best.status,
        method=best.method,
        emailType=best.emailType,
        usable=usable,
    )


def _active_facts(items: list[FactItem]) -> list[FactItem]:
    return [f for f in items if not f.removed and f.text.strip()]


def _extract_canonical_entities(
    facts: list[FactItem],
    rules: list[tuple[str, re.Pattern[str]]],
) -> dict[str, str]:
    """Map canonical entity name -> student fact.id where it appeared."""
    found: dict[str, str] = {}
    for fact in facts:
        for canonical, pattern in rules:
            if canonical not in found and pattern.search(fact.text):
                found[canonical] = fact.id
    return found


def score_founder_match(
    profile: ProfileDocument | None,
    startup: StartupDocument,
    person: PersonDocument,
    email_candidates: list[EmailCandidateDocument],
    now: datetime | None = None,
) -> MatchComputation:
    """Deterministically score a founder out of 100 with full reason breakdown."""
    ref_now = now or datetime.now(timezone.utc)
    email_summary = select_best_email(email_candidates)
    sendable = (not person.doNotContact) and email_summary.usable

    # Enforce hard Phase 2 rule: NOTHING is used for matching until profile.confirmed == True
    if profile is None or not profile.confirmed:
        return MatchComputation(
            score=0,
            reason="Confirm your background facts in Profile to compute personalized scores.",
            sendable=sendable,
            email_summary=email_summary,
            connections=[],
            breakdown=[],
        )

    connections: list[ConnectionBadgeItem] = []
    breakdown: list[ScoreBreakdownItem] = []

    edu_facts = _active_facts(profile.fromResume.education)
    exp_facts = _active_facts(profile.fromResume.experience)
    proj_facts = _active_facts(profile.fromResume.projects)
    skill_facts = _active_facts(profile.fromResume.skills)
    int_facts = _active_facts(profile.fromResume.interests) + _active_facts(
        profile.fromAnswers.hobbies
    ) + _active_facts(profile.fromAnswers.outsideCollege)
    role_facts = _active_facts(profile.fromAnswers.targetRoles)
    sector_facts = _active_facts(profile.fromAnswers.sectors)
    city_facts = _active_facts(profile.fromAnswers.cities)
    stage_fact = (
        profile.fromAnswers.stagePref
        if profile.fromAnswers.stagePref and not profile.fromAnswers.stagePref.removed
        else None
    )
    hometown_fact = (
        profile.fromAnswers.hometown
        if profile.fromAnswers.hometown and not profile.fromAnswers.hometown.removed
        else None
    )

    # 1. Shared college or past company with founder (Max 20)
    student_colleges = _extract_canonical_entities(edu_facts, COLLEGE_ALIASES)
    founder_colleges = set()
    for raw_c in person.background.education:
        for canon, pat in COLLEGE_ALIASES:
            if pat.search(raw_c):
                founder_colleges.add(canon)
        if raw_c.strip():
            founder_colleges.add(raw_c.strip())

    student_companies = _extract_canonical_entities(exp_facts, COMPANY_ALIASES)
    founder_companies = set()
    for raw_co in person.background.pastCompanies:
        for canon, pat in COMPANY_ALIASES:
            if pat.search(raw_co):
                founder_companies.add(canon)
        if raw_co.strip():
            founder_companies.add(raw_co.strip())

    shared_colleges = [c for c in student_colleges if c in founder_colleges]
    shared_companies = [c for c in student_companies if c in founder_companies]

    pedigree_pts = 0
    pedigree_reasons: list[str] = []
    if shared_colleges:
        col = shared_colleges[0]
        pedigree_pts += 20
        pedigree_reasons.append(f"Shared college: {col}")
        connections.append(
            ConnectionBadgeItem(
                kind="shared_college",
                label=f"Shared alma mater · {col}",
                factId=student_colleges[col],
            )
        )
    if shared_companies:
        comp = shared_companies[0]
        pedigree_pts = min(20, pedigree_pts + 20)
        pedigree_reasons.append(f"Shared past company: {comp}")
        connections.append(
            ConnectionBadgeItem(
                kind="shared_company",
                label=f"Ex-{comp}",
                factId=student_companies[comp],
            )
        )
    breakdown.append(
        ScoreBreakdownItem(
            key="shared_background",
            label="Shared College / Employer",
            points=pedigree_pts,
            maxPoints=20,
            reason="; ".join(pedigree_reasons)
            if pedigree_reasons
            else "No shared college or past employer on public record",
        )
    )

    # 2. Sector interest overlap (Max 25)
    startup_sectors_lower = {s.lower(): s for s in startup.sector}
    matched_sectors: list[tuple[str, str]] = []
    for sf in sector_facts:
        sf_low = sf.text.lower()
        for st_low, st_orig in startup_sectors_lower.items():
            if sf_low == st_low or sf_low in st_low or st_low in sf_low:
                if all(x[0] != st_orig for x in matched_sectors):
                    matched_sectors.append((st_orig, sf.id))

    if len(matched_sectors) >= 2:
        sector_pts = 25
        sec_names = ", ".join(m[0] for m in matched_sectors[:2])
        sector_reason = f"Multi-sector overlap: {sec_names}"
    elif len(matched_sectors) == 1:
        sector_pts = 18
        sec_names = matched_sectors[0][0]
        sector_reason = f"Direct sector overlap: {sec_names}"
    else:
        # Check secondary interest/project domain mention
        joined_interests = " ".join(f.text.lower() for f in (proj_facts + int_facts))
        inferred = [
            st_orig
            for st_low, st_orig in startup_sectors_lower.items()
            if st_low in joined_interests
        ]
        if inferred:
            sector_pts = 10
            sector_reason = f"Project/interest domain overlap: {inferred[0]}"
        else:
            sector_pts = 0
            sector_reason = "Outside selected target sectors"

    if matched_sectors:
        connections.append(
            ConnectionBadgeItem(
                kind="sector_fit",
                label=f"Sector · {matched_sectors[0][0]}",
                factId=matched_sectors[0][1],
            )
        )
    breakdown.append(
        ScoreBreakdownItem(
            key="sector_overlap",
            label="Sector Interest Overlap",
            points=sector_pts,
            maxPoints=25,
            reason=sector_reason,
        )
    )

    # 3. Skill / tech overlap with startup description or hiring signal (Max 25)
    student_tech_facts = skill_facts + proj_facts + exp_facts + role_facts
    startup_tech_blob = " ".join(
        filter(
            None,
            [
                startup.description,
                startup.whyIWouldJoin,
                startup.hiringSignal or "",
                " ".join(startup.sector),
            ],
        )
    )
    matched_caps: list[tuple[str, str]] = []
    for cap_label, student_re, startup_re in TECH_CAPABILITY_RULES:
        if not startup_re.search(startup_tech_blob):
            continue
        matching_fact = next((f for f in student_tech_facts if student_re.search(f.text)), None)
        if matching_fact is not None:
            matched_caps.append((cap_label, matching_fact.id))

    cap_count = len(matched_caps)
    base_skill_pts = {0: 0, 1: 8, 2: 15, 3: 21}.get(cap_count, 25 if cap_count >= 4 else 0)
    hiring_bonus = 3 if (startup.hiringSignal and base_skill_pts > 0) else 0
    skill_pts = min(25, base_skill_pts + hiring_bonus)

    if matched_caps:
        cap_list = ", ".join(c[0] for c in matched_caps[:3])
        skill_reason = f"Stack fit: {cap_list}" + (
            " + active hiring signal" if hiring_bonus else ""
        )
        connections.append(
            ConnectionBadgeItem(
                kind="stack_fit",
                label=f"Stack · {matched_caps[0][0]}",
                factId=matched_caps[0][1],
            )
        )
    else:
        skill_reason = "No confirmed tech-stack overlap detected"

    if startup.hiringSignal:
        connections.append(
            ConnectionBadgeItem(
                kind="hiring_signal",
                label="Hiring signal active",
                factId=None,
            )
        )

    breakdown.append(
        ScoreBreakdownItem(
            key="skill_overlap",
            label="Skill & Tech Overlap",
            points=skill_pts,
            maxPoints=25,
            reason=skill_reason,
        )
    )

    # 4. City or remote fit (Max 10)
    st_city_low = startup.city.lower().strip()
    matched_city_fact = next(
        (f for f in city_facts if f.text.lower().strip() == st_city_low),
        None,
    )
    remote_fact = next(
        (f for f in city_facts if "remote" in f.text.lower()),
        None,
    )
    if matched_city_fact is not None:
        city_pts = 10
        city_reason = f"Target city match: {startup.city}"
        connections.append(
            ConnectionBadgeItem(
                kind="same_city",
                label=f"Hub · {startup.city}",
                factId=matched_city_fact.id,
            )
        )
    elif hometown_fact and hometown_fact.text.lower().strip() == st_city_low:
        city_pts = 10
        city_reason = f"Hometown match: {startup.city}"
        connections.append(
            ConnectionBadgeItem(
                kind="hometown",
                label=f"Hometown · {startup.city}",
                factId=hometown_fact.id,
            )
        )
    elif remote_fact is not None:
        city_pts = 6
        city_reason = f"Open to remote roles (HQ: {startup.city})"
    else:
        city_pts = 0
        city_reason = f"{startup.city} not in preferred cities"

    breakdown.append(
        ScoreBreakdownItem(
            key="city_fit",
            label="City / Remote Fit",
            points=city_pts,
            maxPoints=10,
            reason=city_reason,
        )
    )

    # 5. Stage / team size fit (Max 10)
    stage_pts = 0
    stage_notes: list[str] = []
    st_stage_low = startup.stage.lower()
    if stage_fact is not None:
        pref_low = stage_fact.text.lower()
        if pref_low in st_stage_low or st_stage_low in pref_low or (
            "any" in pref_low and st_stage_low in {"pre-seed", "seed", "series a"}
        ):
            stage_pts += 7
            stage_notes.append(f"Matches {startup.stage} preference")
        elif st_stage_low in {"pre-seed", "seed", "series a"}:
            stage_pts += 4
            stage_notes.append(f"Early-stage ({startup.stage})")
    elif st_stage_low in {"pre-seed", "seed", "series a"}:
        stage_pts += 5
        stage_notes.append(f"Early-stage ({startup.stage})")

    if startup.teamSize is not None and startup.teamSize <= 35:
        stage_pts += 3
        stage_notes.append(f"compact {startup.teamSize}-person team")
    elif startup.teamSize is not None and startup.teamSize <= 100:
        stage_pts += 2
        stage_notes.append(f"{startup.teamSize}-person team")
    elif startup.teamSize is None and st_stage_low in {"pre-seed", "seed"}:
        stage_pts += 2

    stage_pts = min(10, stage_pts)
    breakdown.append(
        ScoreBreakdownItem(
            key="stage_fit",
            label="Stage & Team Size Fit",
            points=stage_pts,
            maxPoints=10,
            reason=", ".join(stage_notes) if stage_notes else f"Stage: {startup.stage}",
        )
    )

    # 6. Data quality & freshness (Max 10, minus penalties for stale/missing data)
    quality_pts = 0
    q_parts: list[str] = []
    if startup.sourceUrl:
        quality_pts += 3
        q_parts.append("+3 verified source")
    if person.background.education or person.background.pastCompanies:
        quality_pts += 2
        q_parts.append("+2 founder bio")
    if startup.teamSize is not None or startup.hiringSignal:
        quality_pts += 2
        q_parts.append("+2 team/hiring signal")
    if email_summary.status == "public":
        quality_pts += 3
        q_parts.append("+3 public domain email")
    elif email_summary.usable:
        quality_pts += 2
        q_parts.append(f"+2 {email_summary.status} email")

    collected = startup.collectedAt
    if collected.tzinfo is None:
        collected = collected.replace(tzinfo=timezone.utc)
    age_days = max(0, (ref_now - collected).days)
    if age_days > 365:
        quality_pts -= 6
        q_parts.append(f"-6 stale ({age_days}d old)")
    elif age_days > 180:
        quality_pts -= 3
        q_parts.append(f"-3 aging ({age_days}d old)")

    if startup.teamSize is None and not startup.hiringSignal:
        quality_pts -= 1
        q_parts.append("-1 missing size/hiring")

    quality_pts = max(0, min(10, quality_pts))
    breakdown.append(
        ScoreBreakdownItem(
            key="data_quality",
            label="Data Quality & Freshness",
            points=quality_pts,
            maxPoints=10,
            reason=", ".join(q_parts) if q_parts else "Minimal public metadata",
        )
    )

    total_score = sum(item.points for item in breakdown)

    # Concise scannable top reason string for the table row
    top_reasons = [
        b.reason
        for b in sorted(breakdown, key=lambda x: x.points / max(1, x.maxPoints), reverse=True)
        if b.points > 0 and b.key != "data_quality"
    ][:2]
    summary_reason = (
        " · ".join(top_reasons)
        if top_reasons
        else "Public Indian startup; add matching skills or sectors to boost rank"
    )

    return MatchComputation(
        score=total_score,
        reason=summary_reason,
        sendable=sendable,
        email_summary=email_summary,
        connections=connections,
        breakdown=breakdown,
    )
