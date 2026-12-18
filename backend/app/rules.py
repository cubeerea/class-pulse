"""Deterministic rules: status, trends and top issue -> a list of facts.

This is the only module that decides a color. The LLM receives its output and
may cite facts by ID, but never changes a status.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from statistics import mean
from typing import Any, Literal

import yaml

from app.models import ClassData

Status = Literal["green", "yellow", "red"]
ClassStatus = Literal["winning", "watch", "losing"]
Fact = dict[str, Any]

CONFIG_PATH = Path(__file__).with_name("config.yaml")
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
PRIVATE_FIELDS = {"scholar_ids"}  # never sent to the LLM or the summary endpoint


@lru_cache(maxsize=4)
def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    return yaml.safe_load(path.read_text())


# ---- status rules --------------------------------------------------------

def metric_status(value: float, target: float, change: float | None, cfg: dict[str, Any]) -> Status:
    """PRD section 6: green / yellow / red for one standard or metric."""
    s = cfg["status"]
    drop = -change if change is not None else 0
    if value < target - s["yellow_band"] or drop >= s["drop_red"]:
        return "red"
    if value < target or drop >= s["drop_yellow"]:
        return "yellow"
    return "green"


def class_status(statuses: list[str], cfg: dict[str, Any]) -> ClassStatus:
    """Losing: any red. Winning: no red and at most N yellows. Watch: otherwise."""
    if "red" in statuses:
        return "losing"
    if statuses.count("yellow") <= cfg["class_status"]["max_yellow_for_winning"]:
        return "winning"
    return "watch"


def priority(fact: Fact) -> float:
    """Gap to target x scholars affected (PRD section 6)."""
    gap = max(fact["target"] - fact["value"], 1)
    return gap * max(fact.get("scholars_below") or 0, 1)


def pick_top_issue(facts: list[Fact]) -> str | None:
    """Largest gap x scholars among red/yellow facts; ties go to the more recent drop."""
    flagged = [f for f in facts if f["status"] in ("red", "yellow")]
    if not flagged:
        return None
    best = max(flagged, key=lambda f: (priority(f), -(f.get("change_2wk") or 0)))
    return best["id"]


# ---- result container ----------------------------------------------------

@dataclass
class RulesResult:
    class_status: ClassStatus
    facts: list[Fact]
    top_issue: str | None
    context: dict[str, Any] = field(default_factory=dict)

    def fact(self, fact_id: str | None) -> Fact | None:
        return next((f for f in self.facts if f["id"] == fact_id), None)

    def by_key(self, key: str) -> Fact | None:
        return next((f for f in self.facts if f["key"] == key), None)

    def to_json(self) -> dict[str, Any]:
        """Public form: what the LLM and the browser may see (no scholar IDs)."""
        return {
            "class_status": self.class_status,
            "context": self.context,
            "facts": [{k: v for k, v in f.items() if k not in PRIVATE_FIELDS} for f in self.facts],
            "top_issue": self.top_issue,
        }


# ---- computing facts -----------------------------------------------------

def _pct(x: float) -> int:
    return int(round(x))


def _rate(flags: list[bool]) -> float:
    return 100.0 * sum(flags) / len(flags) if flags else 0.0


def _metric_fact(
    ftype: str, key: str, label: str, value: int, prev: int | None, target: int,
    scholars_below: int, cfg: dict[str, Any], **extra: Any,
) -> Fact:
    change = value - prev if prev is not None else None
    return {
        "key": key, "type": ftype, "label": label, **extra,
        "value": value, "target": target, "value_2wk_ago": prev, "change_2wk": change,
        "scholars_below": scholars_below,
        "status": metric_status(value, target, change, cfg),
    }


def _quiz_dates(data: ClassData, weeks: int) -> tuple[date, date | None]:
    dates = sorted({a.date for a in data.assessments})
    latest = dates[-1]
    earlier = latest - timedelta(weeks=weeks)
    return latest, earlier if earlier in dates else None


def _mastery_facts(data: ClassData, cfg: dict[str, Any]) -> list[Fact]:
    target = cfg["targets"]["mastery"]
    latest, earlier = _quiz_dates(data, cfg["window"]["weeks"])
    scores: dict[tuple[str, date], dict[str, int]] = defaultdict(dict)
    for a in data.assessments:
        scores[(a.standard_code, a.date)][a.scholar_id] = a.score_pct

    def class_mean(code: str, day: date | None) -> int | None:
        if day is None or not scores.get((code, day)):
            return None
        return _pct(mean(scores[(code, day)].values()))

    facts: list[Fact] = []
    for subject in data.klass.subjects:
        stds = [s for s in data.standards if s.subject == subject]
        now = [class_mean(s.code, latest) for s in stds]
        before = [class_mean(s.code, earlier) for s in stds]
        per_scholar = [
            mean(scores[(s.code, latest)][sch.id] for s in stds) for sch in data.scholars
        ]
        facts.append(_metric_fact(
            "subject_mastery", f"subject_mastery:{subject}", subject.capitalize(),
            _pct(mean(v for v in now if v is not None)),
            _pct(mean(before)) if all(b is not None for b in before) else None,
            target, sum(v < target for v in per_scholar), cfg, subject=subject,
        ))
    for s in data.standards:
        latest_scores = scores[(s.code, latest)]
        facts.append(_metric_fact(
            "standard_mastery", f"standard_mastery:{s.code}", s.short_name,
            class_mean(s.code, latest) or 0, class_mean(s.code, earlier), target,
            sum(v < target for v in latest_scores.values()), cfg,
            subject=s.subject, standard=s.code, description=s.description,
            scholar_ids=sorted(sid for sid, v in latest_scores.items() if v < target),
        ))
    return facts


def _windows(days: list[date], size: int) -> tuple[set[date], set[date]]:
    ordered = sorted(set(days))
    return set(ordered[-size:]), set(ordered[-2 * size:-size])


def _attendance_facts(data: ClassData, cfg: dict[str, Any]) -> list[Fact]:
    target = cfg["targets"]["attendance"]
    now_days, prev_days = _windows([a.date for a in data.attendance], cfg["window"]["days"])
    attended_now: dict[str, list[bool]] = defaultdict(list)
    attended_prev: dict[str, list[bool]] = defaultdict(list)
    for a in data.attendance:
        bucket = attended_now if a.date in now_days else attended_prev if a.date in prev_days else None
        if bucket is not None:
            bucket[a.scholar_id].append(a.status != "absent")

    all_now = [x for v in attended_now.values() for x in v]
    all_prev = [x for v in attended_prev.values() for x in v]
    facts = [_metric_fact(
        "attendance", "attendance", "Attendance",
        _pct(_rate(all_now)), _pct(_rate(all_prev)) if all_prev else None, target,
        sum(_rate(v) < target for v in attended_now.values()), cfg,
    )]

    ca = cfg["chronic_absence"]
    flagged = sorted(
        sid for sid, v in attended_now.items() if v.count(False) >= ca["min_absences"]
    )
    if flagged:
        n = len(flagged)
        their_now = _pct(_rate([x for sid in flagged for x in attended_now[sid]]))
        their_prev_flags = [x for sid in flagged for x in attended_prev.get(sid, [])]
        their_prev = _pct(_rate(their_prev_flags)) if their_prev_flags else None
        status: Status = "red" if n >= ca["red_scholars"] else "yellow"
        facts.append({
            "key": "chronic_absence", "type": "chronic_absence",
            "label": f"Scholars missing {ca['min_absences']}+ days",
            "min_absences": ca["min_absences"],
            "value": their_now, "target": target, "value_2wk_ago": their_prev,
            "change_2wk": their_now - their_prev if their_prev is not None else None,
            "scholars_below": n, "status": status, "scholar_ids": flagged,
        })
    return facts


def _homework_facts(data: ClassData, cfg: dict[str, Any]) -> list[Fact]:
    target = cfg["targets"]["homework"]
    now_days, prev_days = _windows([h.date for h in data.homework], cfg["window"]["days"])
    now = [h for h in data.homework if h.date in now_days]
    prev = [h for h in data.homework if h.date in prev_days]

    def by_scholar(rows: list) -> dict[str, list[bool]]:
        out: dict[str, list[bool]] = defaultdict(list)
        for h in rows:
            out[h.scholar_id].append(h.completed)
        return out

    facts = [_metric_fact(
        "homework", "homework", "Homework",
        _pct(_rate([h.completed for h in now])),
        _pct(_rate([h.completed for h in prev])) if prev else None, target,
        sum(_rate(v) < target for v in by_scholar(now).values()), cfg,
    )]

    min_gap = cfg["homework_weekday"]["min_gap_vs_other_days"]
    for wd, name in enumerate(WEEKDAYS):
        day_rows = [h for h in now if h.date.weekday() == wd]
        other_rows = [h for h in now if h.date.weekday() != wd]
        if not day_rows or not other_rows:
            continue
        value = _pct(_rate([h.completed for h in day_rows]))
        others = _pct(_rate([h.completed for h in other_rows]))
        if value >= target or others - value < min_gap:
            continue
        prev_rows = [h for h in prev if h.date.weekday() == wd]
        per_scholar = by_scholar(day_rows)
        facts.append(_metric_fact(
            "homework_weekday", f"homework_weekday:{name}", f"{name} homework",
            value, _pct(_rate([h.completed for h in prev_rows])) if prev_rows else None, target,
            sum(_rate(v) < target for v in per_scholar.values()), cfg,
            weekday=name, other_days_value=others,
            scholar_ids=sorted(sid for sid, v in per_scholar.items() if _rate(v) < target),
        ))
    return facts


def compute(data: ClassData, cfg: dict[str, Any] | None = None) -> RulesResult:
    cfg = cfg or load_config()
    facts = _mastery_facts(data, cfg) + _attendance_facts(data, cfg) + _homework_facts(data, cfg)
    for n, f in enumerate(facts, start=1):
        f["id"] = f"F{n}"
    facts = [{"id": f["id"], **{k: v for k, v in f.items() if k != "id"}} for f in facts]
    return RulesResult(
        class_status=class_status([f["status"] for f in facts], cfg),
        facts=facts,
        top_issue=pick_top_issue(facts),
        context={
            "class_name": data.klass.name,
            "as_of": data.as_of.isoformat(),
            "class_size": len(data.scholars),
            "window_weeks": cfg["window"]["weeks"],
            "window_days": cfg["window"]["days"],
        },
    )
