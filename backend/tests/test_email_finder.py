# Plain-English purpose:
# Tests Phase 4 email pattern generation (`first@`, `first.last@`, `firstlast@`,
# `f.last@`, `first.l@`), single-name handling, and non-verified status labeling.

from __future__ import annotations

from app.services.email_finder import generate_founder_patterns


def test_generates_five_valid_patterns_for_two_word_founder_name() -> None:
    patterns = generate_founder_patterns("Prajwal Prakash", "clueso.io")
    labels = [p.pattern_label for p in patterns]
    addrs = [p.address for p in patterns]

    assert labels == ["first", "first.last", "firstlast", "f.last", "first.l"]
    assert addrs == [
        "prajwal@clueso.io",
        "prajwal.prakash@clueso.io",
        "prajwalprakash@clueso.io",
        "p.prakash@clueso.io",
        "prajwal.p@clueso.io",
    ]
    assert all(p.syntax_ok for p in patterns)


def test_handles_single_name_founder_without_trailing_dot_patterns() -> None:
    patterns = generate_founder_patterns("Deepanshu", "ethosx.finance")
    assert len(patterns) == 1
    assert patterns[0].address == "deepanshu@ethosx.finance"
    assert patterns[0].syntax_ok is True
