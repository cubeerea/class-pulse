"""Verifier tests: written before app/verify.py, per the PRD."""

from __future__ import annotations

import pytest

from app import rules
from app.explain import template_explanation
from app.verify import annotate, verify
from data.generate_data import generate, load_scenarios

SCENARIOS = load_scenarios()


@pytest.fixture(scope="module")
def fractions() -> dict:
    # F3 = 4.NF.B.3: 82 -> 61, change -21, 28 scholars below 80. F2 = reading 86.
    return rules.compute(generate("fractions_slide")).to_json()


def good_output() -> dict:
    return {
        "why": "Fractions (4.NF.B.3) fell from 82% to 61% in 2 weeks. All 28 scholars scored below the 80% target.",
        "next_step": "Reteach adding fractions to all 28 scholars in small groups tomorrow.",
        "cited_facts": ["F3"],
        "top_issue": "F3",
    }


def test_good_output_passes(fractions: dict) -> None:
    result = verify(good_output(), fractions)
    assert result.ok, result.errors


def test_rejects_made_up_number(fractions: dict) -> None:
    out = good_output()
    out["next_step"] = "Reteach fractions to the 12 scholars below 70% tomorrow."
    result = verify(out, fractions)
    assert not result.ok
    assert any("12" in e for e in result.errors)


def test_rejects_number_from_uncited_fact(fractions: dict) -> None:
    out = good_output()
    reading = next(f for f in fractions["facts"] if f["key"] == "subject_mastery:reading")
    out["why"] = f"Fractions fell from 82% to 61% in 2 weeks. Reading is at {reading['value']}%."
    assert not verify(out, fractions).ok  # reading fact not cited
    out["cited_facts"] = ["F3", reading["id"]]
    assert verify(out, fractions).ok


def test_rejects_spelled_out_numbers(fractions: dict) -> None:
    out = good_output()
    out["next_step"] = "Pull a group of fifteen scholars for a fractions reteach tomorrow."
    assert not verify(out, fractions).ok


def test_rejects_missing_fact_id(fractions: dict) -> None:
    out = good_output()
    out["cited_facts"] = ["F3", "F99"]
    result = verify(out, fractions)
    assert not result.ok
    assert any("F99" in e for e in result.errors)


def test_rejects_wrong_top_issue(fractions: dict) -> None:
    out = good_output()
    out["top_issue"] = "F2"
    assert not verify(out, fractions).ok


def test_rejects_top_issue_not_cited(fractions: dict) -> None:
    out = good_output()
    out["cited_facts"] = ["F2"]
    out["why"] = "Math is the problem in 2 weeks."
    assert not verify(out, fractions).ok


def test_rejects_text_about_a_different_issue(fractions: dict) -> None:
    out = good_output()
    out["why"] = "Homework is slipping this month."
    out["next_step"] = "Send a homework reminder home tomorrow."
    result = verify(out, fractions)
    assert not result.ok
    assert any("top issue" in e for e in result.errors)


def test_rejects_too_many_sentences(fractions: dict) -> None:
    out = good_output()
    out["why"] = "Fractions fell. It fell from 82% to 61%. That is in 2 weeks."
    assert not verify(out, fractions).ok


def test_rejects_two_sentence_next_step(fractions: dict) -> None:
    out = good_output()
    out["next_step"] = "Reteach fractions tomorrow. Then quiz again Friday."
    assert not verify(out, fractions).ok


def test_rejects_missing_fields(fractions: dict) -> None:
    assert not verify({"why": "x"}, fractions).ok
    assert not verify("not a dict", fractions).ok  # type: ignore[arg-type]


def test_standard_codes_are_not_numbers(fractions: dict) -> None:
    out = good_output()
    out["why"] = "4.NF.B.3 fell from 82% to 61% in 2 weeks."
    assert verify(out, fractions).ok


def test_all_green_requires_no_top_issue() -> None:
    green = rules.compute(generate("all_green")).to_json()
    ok = {"why": "Every subject is on target.", "next_step": "No fix is needed this week.",
          "cited_facts": [], "top_issue": None}
    assert verify(ok, green).ok
    bad = dict(ok, top_issue="F3", cited_facts=["F3"])
    assert not verify(bad, green).ok


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_template_fallback_always_verifies(name: str) -> None:
    result = rules.compute(generate(name))
    out = template_explanation(result)
    check = verify(out, result.to_json())
    assert check.ok, (name, check.errors, out)


def test_annotate_links_numbers_to_facts(fractions: dict) -> None:
    segs = annotate("Fractions fell from 82% to 61% in 2 weeks.", ["F3"], fractions)
    linked = [(s["text"], s.get("fact_id"), s.get("field")) for s in segs if s.get("field")]
    assert ("82%", "F3", "value_2wk_ago") in linked
    assert ("61%", "F3", "value") in linked
    assert ("2", None, "window_weeks") in linked
    assert "".join(s["text"] for s in segs) == "Fractions fell from 82% to 61% in 2 weeks."


def test_class_name_is_not_a_number(fractions: dict) -> None:
    out = good_output()
    out["why"] = "In Class 4B, fractions (4.NF.B.3) fell from 82% to 61% in 2 weeks."
    assert verify(out, fractions).ok
    out["why"] = "Fractions fell from 82% to 61% in 4 weeks."
    assert not verify(out, fractions).ok
