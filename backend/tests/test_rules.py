"""Rules tests: written before app/rules.py, per the PRD."""

from __future__ import annotations

import json

import pytest

from app import rules
from app.rules import load_config
from data.generate_data import generate, load_scenarios

SCENARIOS = load_scenarios()
CFG = load_config()


@pytest.fixture(scope="module")
def results() -> dict[str, rules.RulesResult]:
    return {name: rules.compute(generate(name)) for name in SCENARIOS}


# ---- single-metric status ------------------------------------------------

@pytest.mark.parametrize(
    "value,target,change,expected",
    [
        (80, 80, 0, "green"),     # at target
        (95, 80, 5, "green"),
        (79, 80, 0, "yellow"),    # just below target
        (65, 80, 0, "yellow"),    # exactly 15 below is still "within 15"
        (64, 80, 0, "red"),       # more than 15 below
        (88, 80, -10, "yellow"),  # above target but down 10 over 2 weeks
        (88, 80, -9, "green"),
        (88, 80, -15, "red"),     # down 15+ over 2 weeks
        (70, 80, -15, "red"),
        (79, 80, None, "yellow"),  # no history yet
    ],
)
def test_metric_status(value: float, target: float, change: float | None, expected: str) -> None:
    assert rules.metric_status(value, target, change, CFG) == expected


# ---- class status --------------------------------------------------------

@pytest.mark.parametrize(
    "statuses,expected",
    [
        ([], "winning"),
        (["green", "green"], "winning"),
        (["green", "yellow"], "winning"),          # at most 1 yellow is still winning
        (["yellow", "yellow"], "watch"),
        (["yellow", "yellow", "green"], "watch"),
        (["red"], "losing"),
        (["green", "yellow", "red"], "losing"),
    ],
)
def test_class_status(statuses: list[str], expected: str) -> None:
    assert rules.class_status(statuses, CFG) == expected


# ---- top issue -----------------------------------------------------------

def _fact(fid: str, status: str, value: float, target: float, n: int, change: float | None = 0) -> dict:
    return {"id": fid, "key": fid, "status": status, "value": value, "target": target,
            "scholars_below": n, "change_2wk": change}


def test_top_issue_is_largest_gap_times_scholars() -> None:
    facts = [
        _fact("F1", "red", 60, 80, 5),      # 20 * 5  = 100
        _fact("F2", "yellow", 75, 80, 25),  # 5  * 25 = 125
        _fact("F3", "green", 90, 80, 28),   # green never counts
    ]
    assert rules.pick_top_issue(facts) == "F2"


def test_top_issue_tie_goes_to_more_recent_change() -> None:
    facts = [
        _fact("F1", "yellow", 70, 80, 10, change=-1),
        _fact("F2", "yellow", 70, 80, 10, change=-12),
    ]
    assert rules.pick_top_issue(facts) == "F2"


def test_no_top_issue_when_all_green() -> None:
    assert rules.pick_top_issue([_fact("F1", "green", 90, 80, 3)]) is None


# ---- every scenario: status and top issue match the planted ground truth --

@pytest.mark.parametrize("name", list(SCENARIOS))
def test_scenario_status(name: str, results: dict) -> None:
    assert results[name].class_status == SCENARIOS[name]["expected"]["class_status"]


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_scenario_top_issue(name: str, results: dict) -> None:
    result = results[name]
    expected = SCENARIOS[name]["expected"]["top_issue"]
    if not expected:
        assert result.top_issue is None
        return
    top = result.fact(result.top_issue)
    assert top["key"] in expected


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_facts_are_well_formed(name: str, results: dict) -> None:
    result = results[name]
    ids = [f["id"] for f in result.facts]
    assert len(ids) == len(set(ids))
    assert all(i == f"F{n}" for n, i in enumerate(ids, start=1))
    for f in result.facts:
        assert f["status"] in {"green", "yellow", "red"}
        assert isinstance(f["value"], int)
        assert isinstance(f["target"], int)
    json.dumps(result.to_json())  # must be serializable for the LLM and the API


def test_all_green_has_no_red_or_yellow(results: dict) -> None:
    statuses = {f["status"] for f in results["all_green"].facts}
    assert statuses == {"green"}


# ---- planted patterns are flagged the way the story says ------------------

def test_fractions_slide_numbers(results: dict) -> None:
    f = results["fractions_slide"].by_key("standard_mastery:4.NF.B.3")
    assert f["status"] == "red"
    assert f["value_2wk_ago"] == 82
    assert f["value"] == 61
    assert f["change_2wk"] == -21
    reading = results["fractions_slide"].by_key("subject_mastery:reading")
    assert reading["status"] == "green"


def test_absence_cluster_flags_four_scholars(results: dict) -> None:
    f = results["absence_cluster"].by_key("chronic_absence")
    assert f["status"] == "red"
    assert f["scholars_below"] == 4
    assert len(f["scholar_ids"]) == 4


def test_homework_mondays_only_monday_flagged(results: dict) -> None:
    keys = {f["key"] for f in results["homework_mondays"].facts if f["type"] == "homework_weekday"}
    assert keys == {"homework_weekday:Monday"}
    assert results["homework_mondays"].by_key("homework_weekday:Monday")["status"] == "red"


def test_class_wide_homework_slide_is_not_a_weekday_problem(results: dict) -> None:
    types = {f["type"] for f in results["homework_and_attendance_slip"].facts}
    assert "homework_weekday" not in types


def test_reading_inference_both_standards_red(results: dict) -> None:
    r = results["reading_inference"]
    assert r.by_key("standard_mastery:RL.4.1")["status"] == "red"
    assert r.by_key("standard_mastery:RI.4.1")["status"] == "red"
    assert r.by_key("standard_mastery:RL.4.2")["status"] == "green"


def test_no_chronic_absence_without_a_cluster(results: dict) -> None:
    for name in ("all_green", "fractions_slide", "homework_mondays"):
        assert results[name].by_key("chronic_absence") is None


def test_rules_are_deterministic() -> None:
    a = rules.compute(generate("fractions_slide")).to_json()
    b = rules.compute(generate("fractions_slide")).to_json()
    assert a == b
