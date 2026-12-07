# Plain-English purpose:
# Builds the strict `AllowedFact` JSON list for a (student, founder, startup) trio,
# generates cold-outreach drafts via `llm.generate(prompt, DraftLLMOutput)` with ONLY
# that JSON list as input, validates with `fact_validator.py` (retrying once on failure),
# and falls back deterministically to clean human templates when needed.

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Literal

from app.llm import UnifiedLLMClient, llm
from app.models.draft import DraftTemplate, DraftTone
from app.models.person import PersonDocument
from app.models.profile import FactItem, ProfileDocument
from app.models.startup import StartupDocument
from app.schemas.drafts import AllowedFact, DraftLLMOutput
from app.services.fact_validator import (
    LOW_FRICTION_ASK_RE,
    DraftValidationResult,
    validate_draft_output,
)

PRESERVED_ACRONYMS = {
    "AI",
    "API",
    "APIS",
    "B2B",
    "B2C",
    "CLI",
    "CRM",
    "ERP",
    "EV",
    "EVS",
    "GPU",
    "GPUS",
    "IOT",
    "LLM",
    "LLMS",
    "ML",
    "NACH",
    "NLP",
    "OS",
    "RAG",
    "SAAS",
    "SDK",
    "SQL",
    "UI",
    "UPI",
    "UX",
}

SIGNOFF_RE = re.compile(
    r"(\n+\s*(?:Best|Thanks|Thank you|Regards|Warm regards|Cheers),?[^\n]*)$",
    re.I,
)


def ensure_cta_in_body(draft: DraftLLMOutput) -> DraftLLMOutput:
    """Append `draft.cta` cleanly into `draft.body` if the LLM omitted the ask from `body`."""
    if LOW_FRICTION_ASK_RE.search(draft.body):
        return draft
    cta_clean = (draft.cta or "").strip()
    if not cta_clean or not LOW_FRICTION_ASK_RE.search(cta_clean):
        return draft

    body_clean = draft.body.rstrip()
    m = SIGNOFF_RE.search(body_clean)
    if m:
        prefix = body_clean[: m.start()].rstrip()
        signoff = m.group(1).lstrip("\n")
        merged = f"{prefix}\n\n{cta_clean}\n\n{signoff}"
    else:
        merged = f"{body_clean}\n\n{cta_clean}"

    return draft.model_copy(update={"body": merged})


def format_startup_topic(raw_desc: str) -> str:
    """Convert Title-Cased startup taglines into natural prose while keeping tech acronyms."""
    cleaned = raw_desc.strip().rstrip(".")
    words = cleaned.split()
    if not words:
        return cleaned

    # Check if tagline is Title Cased (>= 50% capitalized non-acronym words)
    cap_words = sum(
        1 for w in words if len(w) > 2 and w[0].isupper() and w[1:].islower()
    )
    is_title_case = cap_words >= max(2, len(words) // 2)

    if is_title_case:
        out_words: list[str] = []
        for w in words:
            stripped = re.sub(r"[^A-Za-z0-9]", "", w)
            if stripped.upper() in PRESERVED_ACRONYMS or (w.isupper() and len(w) >= 2):
                out_words.append(w)
            elif len(w) > 1 and w[0].isupper() and w[1:].islower():
                out_words.append(w.lower())
            else:
                out_words.append(w)
        cleaned = " ".join(out_words)
    elif len(cleaned) > 2 and cleaned[0].isupper() and cleaned[1].islower():
        cleaned = cleaned[0].lower() + cleaned[1:]

    return re.sub(r"^(?:the|a|an)\s+", "", cleaned, flags=re.I)
from app.services.matching import score_founder_match


@dataclass
class GeneratedDraftBundle:
    """Validated draft output alongside provenance and allowed facts."""

    output: DraftLLMOutput
    allowed_facts: list[AllowedFact]
    shared_connection_label: str
    method: Literal["llm", "template_fallback"]
    validation: DraftValidationResult


def _active(items: list[FactItem]) -> list[FactItem]:
    return [f for f in items if not f.removed and f.text.strip()]


def build_allowed_facts(
    profile: ProfileDocument,
    startup: StartupDocument,
    person: PersonDocument,
) -> list[AllowedFact]:
    """Assemble the complete, closed world of facts the LLM is permitted to cite."""
    facts: list[AllowedFact] = []

    def add_student(group: list[FactItem], category: str) -> None:
        for item in _active(group):
            facts.append(
                AllowedFact(
                    id=item.id,
                    owner="student",
                    category=category,
                    text=item.text,
                    source=item.source,
                )
            )

    add_student(profile.fromResume.education, "education")
    add_student(profile.fromResume.experience, "experience")
    add_student(profile.fromResume.projects, "projects")
    add_student(profile.fromResume.skills, "skills")
    add_student(profile.fromResume.awards, "awards")
    add_student(profile.fromResume.interests, "interests")

    add_student(profile.fromAnswers.targetRoles, "target_role")
    add_student(profile.fromAnswers.sectors, "sector_interest")
    add_student(profile.fromAnswers.cities, "preferred_city")
    if profile.fromAnswers.stagePref and not profile.fromAnswers.stagePref.removed:
        facts.append(
            AllowedFact(
                id=profile.fromAnswers.stagePref.id,
                owner="student",
                category="stage_preference",
                text=profile.fromAnswers.stagePref.text,
                source=profile.fromAnswers.stagePref.source,
            )
        )
    if profile.fromAnswers.hometown and not profile.fromAnswers.hometown.removed:
        facts.append(
            AllowedFact(
                id=profile.fromAnswers.hometown.id,
                owner="student",
                category="hometown",
                text=profile.fromAnswers.hometown.text,
                source=profile.fromAnswers.hometown.source,
            )
        )
    add_student(profile.fromAnswers.hobbies, "hobby")
    add_student(profile.fromAnswers.outsideCollege, "outside_college")

    # Founder facts (grounded in public sourceUrl)
    facts.append(
        AllowedFact(
            id="fnd_name",
            owner="founder",
            category="founder_identity",
            text=f"{person.name} ({person.role})",
            source=person.sourceUrl,
        )
    )
    for idx, edu in enumerate(person.background.education, start=1):
        facts.append(
            AllowedFact(
                id=f"fnd_edu_{idx}",
                owner="founder",
                category="founder_education",
                text=edu,
                source=person.sourceUrl,
            )
        )
    for idx, comp in enumerate(person.background.pastCompanies, start=1):
        facts.append(
            AllowedFact(
                id=f"fnd_comp_{idx}",
                owner="founder",
                category="founder_past_company",
                text=comp,
                source=person.sourceUrl,
            )
        )

    # Startup facts (grounded in startup sourceUrl)
    facts.append(
        AllowedFact(
            id="stp_name",
            owner="startup",
            category="startup_name",
            text=f"{startup.name} ({startup.city}, {startup.stage})",
            source=startup.sourceUrl,
        )
    )
    facts.append(
        AllowedFact(
            id="stp_sector",
            owner="startup",
            category="startup_sector",
            text=", ".join(startup.sector),
            source=startup.sourceUrl,
        )
    )
    facts.append(
        AllowedFact(
            id="stp_desc",
            owner="startup",
            category="startup_description",
            text=startup.description,
            source=startup.sourceUrl,
        )
    )
    facts.append(
        AllowedFact(
            id="stp_why",
            owner="startup",
            category="engineering_angle",
            text=startup.whyIWouldJoin,
            source=startup.sourceUrl,
        )
    )
    if startup.hiringSignal:
        facts.append(
            AllowedFact(
                id="stp_hiring",
                owner="startup",
                category="hiring_signal",
                text=startup.hiringSignal,
                source=startup.sourceUrl,
            )
        )

    return facts


def _strip_unlisted_pedigree(text: str) -> str:
    """Keep a project/skill snippet focused so deterministic templates mention <=1 pedigree."""
    cleaned = text.strip().rstrip(".")
    if len(cleaned) > 110:
        cleaned = cleaned[:107].rsplit(" ", 1)[0]
    return cleaned


def build_deterministic_template_draft(
    template: DraftTemplate,
    tone: DraftTone,
    allowed_facts: list[AllowedFact],
    founder_name: str,
    startup_name: str,
    shared_connection_label: str,
    shared_connection_fact_id: str,
) -> DraftLLMOutput:
    """Construct a crisp, <120-word outreach draft strictly from `allowed_facts`."""
    fact_map = {f.id: f for f in allowed_facts}
    founder_first = founder_name.strip().split()[0]

    desc_fact = fact_map.get("stp_desc") or fact_map["stp_name"]
    desc_phrase = format_startup_topic(desc_fact.text)

    # Pick strongest student proof fact (project -> skill -> role -> education)
    student_facts = [f for f in allowed_facts if f.owner == "student"]
    proj_fact = next((f for f in student_facts if f.category == "projects"), None)
    skill_fact = next((f for f in student_facts if f.category == "skills"), None)
    role_fact = next((f for f in student_facts if f.category == "target_role"), None)
    primary_student_fact = proj_fact or skill_fact or role_fact or student_facts[0]

    conn_fact = fact_map.get(shared_connection_fact_id, primary_student_fact)
    used_ids: list[str] = []
    for fid in ("fnd_name", "stp_name", "stp_desc", conn_fact.id, primary_student_fact.id):
        if fid in fact_map and fid not in used_ids:
            used_ids.append(fid)

    # Connection sentence grounded in the single chosen connection fact
    if "Shared alma mater" in shared_connection_label or conn_fact.category == "education":
        col_match = re.search(
            r"\b(IIT\s*\w+|BITS\s*\w+|IIIT\s*\w+|NIT\s*\w+|DTU|NSUT|VIT|ISB|Stanford|CMU|Harvard|Waterloo)\b",
            conn_fact.text,
            re.I,
        )
        col_name = col_match.group(0) if col_match else conn_fact.text
        conn_line = f"I'm studying at {col_name} and noticed our shared background."
    elif "Ex-" in shared_connection_label or conn_fact.category == "experience":
        conn_line = f"From my experience ({_strip_unlisted_pedigree(conn_fact.text)}), your engineering focus stood out."
    elif conn_fact.category in ("preferred_city", "hometown"):
        conn_line = f"Based around {conn_fact.text}, I've been following early-stage builders in the ecosystem."
    elif conn_fact.category == "sector_interest":
        conn_line = (
            f"I'm especially interested in engineering roles across {conn_fact.text} "
            f"and have been building hands-on projects in this space."
        )
    else:
        conn_line = f"My recent engineering work centers on {_strip_unlisted_pedigree(conn_fact.text)}."

    # Proof sentence (avoid duplicating if same as conn_fact)
    if primary_student_fact.id != conn_fact.id:
        proof_line = f"Recently, I worked on {_strip_unlisted_pedigree(primary_student_fact.text)}."
    elif skill_fact and skill_fact.id != conn_fact.id:
        proof_line = f"My core stack includes {_strip_unlisted_pedigree(skill_fact.text)}."
        if skill_fact.id not in used_ids:
            used_ids.append(skill_fact.id)
    else:
        proof_line = "I enjoy shipping clean backend and web features end to end."

    greeting = "Hi" if tone in ("warm", "concise") else "Hello"
    signoff = "Best," if tone in ("professional", "concise") else "Thanks,"

    if template == "follow_up":
        subject = f"Following up — {startup_name} engineering"
        opening = f"Following up briefly on my earlier note regarding {startup_name} ({desc_phrase})."
        cta = f"Would you be open to a quick 15-minute chat next week about engineering problems at {startup_name}?"
    elif template == "thank_you_after_call":
        subject = f"Thank you, {founder_first} — {startup_name}"
        opening = f"Thank you for taking time to discuss how {startup_name} approaches {desc_phrase}."
        cta = "Could we schedule a 15-minute follow-up chat once I share a small prototype?"
    elif template == "meeting_request":
        subject = f"15-min engineering chat — {startup_name}"
        opening = f"I've been studying how {startup_name} tackles {desc_phrase}."
        cta = f"Would you have 15-20 minutes this week for a brief chat on your engineering roadmap at {startup_name}?"
    elif template == "referral_request":
        subject = f"Engineering team question — {startup_name}"
        opening = f"I've been exploring {startup_name}'s work on {desc_phrase}."
        cta = f"Would you be open to a 15-minute chat, or pointing me to the right engineer at {startup_name}?"
    else:
        # initial_outreach
        subject = f"Question on {startup_name}'s engineering"
        opening = f"I came across {startup_name} and your work on {desc_phrase}."
        cta = f"Would you be open to a 15-20 minute chat about engineering internship opportunities or technical problems at {startup_name}?"

    body = f"{greeting} {founder_first},\n\n{opening} {conn_line} {proof_line}\n\n{cta}\n\n{signoff}"

    return DraftLLMOutput(
        subject=subject,
        body=body,
        usedFactIds=used_ids,
        sharedConnectionFactId=conn_fact.id,
        cta=cta,
    )


async def generate_validated_draft(
    profile: ProfileDocument,
    startup: StartupDocument,
    person: PersonDocument,
    template: DraftTemplate = "initial_outreach",
    tone: DraftTone = "warm",
    llm_client: UnifiedLLMClient | None = None,
) -> GeneratedDraftBundle:
    """Generate a fact-grounded outreach draft with 1 validation retry -> template fallback."""
    allowed_facts = build_allowed_facts(profile, startup, person)
    match = score_founder_match(profile, startup, person, [])

    # Determine single primary shared connection fact ID
    top_conn = match.connections[0] if match.connections else None
    shared_label = top_conn.label if top_conn else f"Sector · {startup.sector[0]}"
    shared_fact_id = (
        top_conn.factId
        if (top_conn and top_conn.factId)
        else next(
            (f.id for f in allowed_facts if f.owner == "student"),
            "stp_sector",
        )
    )

    fallback_fn = lambda: build_deterministic_template_draft(
        template=template,
        tone=tone,
        allowed_facts=allowed_facts,
        founder_name=person.name,
        startup_name=startup.name,
        shared_connection_label=shared_label,
        shared_connection_fact_id=shared_fact_id,
    )

    client = llm_client or llm
    if client.settings.resolved_llm_provider != "template":
        facts_json = json.dumps([f.model_dump() for f in allowed_facts], indent=2)
        base_prompt = (
            "Write a short, genuine student cold-outreach email using ONLY the JSON list of allowed facts below.\n"
            f"Template: {template} | Tone: {tone}\n"
            f"Required single sharedConnectionFactId: {shared_fact_id} ({shared_label})\n\n"
            "STRICT VALIDATOR RULES (draft is rejected if ANY rule breaks):\n"
            "1. Every ID in `usedFactIds` and `sharedConnectionFactId` MUST come verbatim from ALLOWED_FACTS.\n"
            "2. Cite at least one `owner='student'` fact and at least one `owner='startup'` or `owner='founder'` fact.\n"
            "3. Body MUST be between 35 and 110 words (strictly under 120 words).\n"
            f"4. Start `body` by addressing the founder by first name ('Hi {person.name.split()[0]},'), mention exact startup name '{startup.name}', and reference ONE concrete product topic from `stp_desc`.\n"
            "5. Use AT MOST ONE shared college or past company hook (never list multiple colleges/employers).\n"
            "6. Never invent ANY number, metric, college, or company not present in ALLOWED_FACTS.\n"
            "7. Include a single low-friction '15-20 minute chat' (or '15-minute chat') ask BOTH inside `body` and in `cta`.\n"
            "8. Zero AI branding, zero flattery words (no 'visionary', 'revolutionary', 'game-changing', 'incredible journey'), zero 'hope this email finds you well'.\n\n"
            f"ALLOWED_FACTS JSON:\n{facts_json}"
        )

        feedback_suffix = ""
        for _attempt in range(2):  # Initial try + 1 retry on validator failure
            try:
                candidate, meta = await client.generate_with_meta(
                    prompt=base_prompt + feedback_suffix,
                    schema=DraftLLMOutput,
                    fallback_builder=None,
                )
                if meta.provider_used != "template_fallback":
                    candidate = ensure_cta_in_body(candidate)
                    val = validate_draft_output(
                        candidate, allowed_facts, person.name, startup.name
                    )
                    if val.passed:
                        return GeneratedDraftBundle(
                            output=candidate,
                            allowed_facts=allowed_facts,
                            shared_connection_label=shared_label,
                            method="llm",
                            validation=val,
                        )
                    feedback_suffix = (
                        "\n\nPREVIOUS OUTPUT FAILED VALIDATION — FIX ALL OF THESE ISSUES:\n- "
                        + "\n- ".join(val.issues)
                    )
            except Exception:  # noqa: BLE001
                break

    # Deterministic template fallback (guaranteed valid)
    fb_out = fallback_fn()
    fb_val = validate_draft_output(fb_out, allowed_facts, person.name, startup.name)
    return GeneratedDraftBundle(
        output=fb_out,
        allowed_facts=allowed_facts,
        shared_connection_label=shared_label,
        method="template_fallback",
        validation=fb_val,
    )

