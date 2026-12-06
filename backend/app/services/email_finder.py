# Plain-English purpose:
# Generates founder email pattern candidates (`first@`, `first.last@`, `firstlast@`,
# `f.last@`, `first.l@`) on the startup's root domain, checks RFC syntax and live DNS
# MX records (`dnspython`), and NEVER labels a pattern guess as verified.

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import dns.exception
import dns.resolver

from app.core.demo_mode import is_valid_email_syntax

TOKEN_CLEAN_RE = re.compile(r"[^a-z0-9]")


@dataclass(frozen=True)
class GeneratedPattern:
    """Single deterministic email pattern guess on a company domain."""

    pattern_label: str
    address: str
    syntax_ok: bool


@dataclass(frozen=True)
class DomainMXResult:
    """Result of querying DNS MX records for a startup domain."""

    has_mx: bool
    mx_hosts: list[str]
    provider_hint: str
    error: str | None = None


def _normalize_name_token(raw: str) -> str:
    ascii_str = (
        unicodedata.normalize("NFKD", raw)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )
    return TOKEN_CLEAN_RE.sub("", ascii_str)


def generate_founder_patterns(founder_name: str, domain: str) -> list[GeneratedPattern]:
    """Generate up to 5 standard corporate email patterns from founder name + domain.

    Patterns: `first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@`.
    Handles single-token Indian names cleanly without emitting broken trailing dots.
    """
    clean_domain = (domain or "").strip().lower().lstrip("@")
    raw_parts = [p for p in re.split(r"[\s._-]+", (founder_name or "").strip()) if p]
    tokens = [_normalize_name_token(p) for p in raw_parts]
    tokens = [t for t in tokens if len(t) >= 1]

    if not tokens or not clean_domain or "." not in clean_domain:
        return []

    first = tokens[0]
    last = tokens[-1] if len(tokens) >= 2 else ""

    raw_candidates: list[tuple[str, str]] = [("first", f"{first}@{clean_domain}")]
    if last and last != first:
        raw_candidates.extend(
            [
                ("first.last", f"{first}.{last}@{clean_domain}"),
                ("firstlast", f"{first}{last}@{clean_domain}"),
                ("f.last", f"{first[0]}.{last}@{clean_domain}"),
                ("first.l", f"{first}.{last[0]}@{clean_domain}"),
            ]
        )

    seen: set[str] = set()
    out: list[GeneratedPattern] = []
    for label, addr in raw_candidates:
        if addr in seen:
            continue
        seen.add(addr)
        out.append(
            GeneratedPattern(
                pattern_label=label,
                address=addr,
                syntax_ok=is_valid_email_syntax(addr),
            )
        )
    return out


def _detect_mx_provider(mx_hosts: list[str]) -> str:
    joined = " ".join(mx_hosts).lower()
    if "google.com" in joined or "googlemail.com" in joined:
        return "Google Workspace"
    if "outlook.com" in joined or "protection.outlook.com" in joined:
        return "Microsoft 365"
    if "zoho." in joined:
        return "Zoho Mail"
    if "cloudflare.net" in joined:
        return "Cloudflare Email Routing"
    if "protonmail.ch" in joined:
        return "Proton Mail"
    if "amazonaws.com" in joined:
        return "AWS SES"
    return "Custom / Other MX"


class MXChecker:
    """Cached DNS MX resolver using `dnspython`."""

    def __init__(self, lifetime_seconds: float = 4.0) -> None:
        self._resolver = dns.resolver.Resolver()
        self._resolver.timeout = lifetime_seconds
        self._resolver.lifetime = lifetime_seconds
        self._cache: dict[str, DomainMXResult] = {}

    def check_domain(self, domain: str) -> DomainMXResult:
        clean = (domain or "").strip().lower()
        if clean in self._cache:
            return self._cache[clean]

        try:
            answers = self._resolver.resolve(clean, "MX")
            hosts: list[str] = []
            for rdata in sorted(answers, key=lambda r: int(getattr(r, "preference", 10))):
                exch = str(getattr(rdata, "exchange", "")).rstrip(".").lower()
                # RFC 7505 Null MX (`0 .`) explicitly states domain accepts no mail
                if exch:
                    hosts.append(exch)
            has_mx = len(hosts) > 0
            res = DomainMXResult(
                has_mx=has_mx,
                mx_hosts=hosts,
                provider_hint=_detect_mx_provider(hosts) if has_mx else "No MX",
                error=None if has_mx else "null_or_empty_mx",
            )
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers) as exc:
            res = DomainMXResult(
                has_mx=False,
                mx_hosts=[],
                provider_hint="None",
                error=type(exc).__name__,
            )
        except dns.exception.DNSException as exc:
            res = DomainMXResult(
                has_mx=False,
                mx_hosts=[],
                provider_hint="DNS Timeout/Error",
                error=type(exc).__name__,
            )

        self._cache[clean] = res
        return res
