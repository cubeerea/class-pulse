"""Screen-shaped views built from ClassData + rules output: tiles, heatmap, drill-down.

No status is decided here that the rules module did not define: heatmap cells reuse
rules.metric_status on the week's value, and tiles take their status from facts.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from statistics import mean
from typing import Any

from app.models import ClassData
from app.rules import RulesResult, load_config, metric_status

STATUS_ORDER = {"green": 0, "yellow": 1, "red": 2}


def _label(d: date) -> str:
    return f"{d:%b} {d.day}"


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _worst(statuses: list[str]) -> str:
    return max(statuses, key=lambda s: STATUS_ORDER[s]) if statuses else "green"


# ---- weekly series -------------------------------------------------------

def _quiz_scores(data: ClassData) -> dict[tuple[str, date], dict[str, int]]:
    out: dict[tuple[str, date], dict[str, int]] = defaultdict(dict)
    for a in data.assessments:
        out[(a.standard_code, a.date)][a.scholar_id] = a.score_pct
    return out


def _quiz_dates(data: ClassData, n: int) -> list[date]:
    return sorted({a.date for a in data.assessments})[-n:]


def subject_series(data: ClassData, subject: str, n: int) -> list[dict[str, Any]]:
    scores = _quiz_scores(data)
    codes = [s.code for s in data.standards if s.subject == subject]
    return [
        {"week": _label(_week_start(d)), "value": round(mean(mean(scores[(c, d)].values()) for c in codes))}
        for d in _quiz_dates(data, n)
    ]


def _weekly_rate(rows: list[tuple[date, bool]], n: int) -> list[dict[str, Any]]:
    by_week: dict[date, list[bool]] = defaultdict(list)
    for d, ok in rows:
        by_week[_week_start(d)].append(ok)
    weeks = sorted(by_week)[-n:]
    return [{"week": _label(w), "value": round(100 * sum(by_week[w]) / len(by_week[w]))} for w in weeks]


def attendance_series(data: ClassData, n: int, scholar_id: str | None = None) -> list[dict[str, Any]]:
    rows = [(a.date, a.status != "absent") for a in data.attendance
            if scholar_id is None or a.scholar_id == scholar_id]
    return _weekly_rate(rows, n)


def homework_series(
    data: ClassData, n: int, scholar_id: str | None = None, weekday: int | None = None
) -> list[dict[str, Any]]:
    rows = [(h.date, h.completed) for h in data.homework
            if (scholar_id is None or h.scholar_id == scholar_id)
            and (weekday is None or h.date.weekday() == weekday)]
    return _weekly_rate(rows, n)


# ---- tiles ---------------------------------------------------------------

def _metric(fact: dict[str, Any]) -> dict[str, Any]:
    return {
        "label": fact["label"], "fact_id": fact["id"], "status": fact["status"],
        "value": fact["value"], "target": fact["target"], "change_2wk": fact["change_2wk"],
    }


def build_tiles(data: ClassData, result: RulesResult) -> list[dict[str, Any]]:
    cfg = load_config()
    n = cfg["display"]["sparkline_weeks"]
    tiles: list[dict[str, Any]] = []
    for subject in data.klass.subjects:
        subj = result.by_key(f"subject_mastery:{subject}")
        flagged = [f for f in result.facts
                   if f["type"] == "standard_mastery" and f["subject"] == subject and f["status"] != "green"]
        flagged.sort(key=lambda f: (-STATUS_ORDER[f["status"]], f["value"]))
        tiles.append({
            "key": subject,
            "title": subject.capitalize(),
            "status": _worst([subj["status"], *[f["status"] for f in flagged]]),
            "metrics": [_metric(subj)],
            "sparkline": subject_series(data, subject, n),
            "flags": [{"fact_id": f["id"], "status": f["status"],
                       "text": f"{f['label']} ({f['standard']}): {f['value']}% (target {f['target']}%)"} for f in flagged],
            "drill_fact_id": flagged[0]["id"] if flagged else subj["id"],
        })

    att, hw = result.by_key("attendance"), result.by_key("homework")
    extra = [f for f in result.facts if f["type"] in ("chronic_absence", "homework_weekday")]
    flags = []
    for f in extra:
        text = (f"{f['scholars_below']} scholars missing {f['min_absences']}+ days"
                if f["type"] == "chronic_absence"
                else f"{f['label']}: {f['value']}% (target {f['target']}%)")
        flags.append({"fact_id": f["id"], "status": f["status"], "text": text})
    # Attendance and homework are already shown as metrics; flags only add what they don't.
    flags.sort(key=lambda fl: -STATUS_ORDER[fl["status"]])
    tiles.append({
        "key": "attendance_homework",
        "title": "Attendance & Homework",
        "status": _worst([att["status"], hw["status"], *[f["status"] for f in extra]]),
        "metrics": [_metric(att), _metric(hw)],
        "sparkline": attendance_series(data, n),
        "sparkline_secondary": homework_series(data, n),
        "flags": flags,
        "drill_fact_id": (flags[0]["fact_id"] if flags else
                          max((att, hw), key=lambda f: STATUS_ORDER[f["status"]])["id"]),
    })
    return tiles


# ---- heatmap -------------------------------------------------------------

def build_heatmap(data: ClassData, result: RulesResult) -> dict[str, Any]:
    cfg = load_config()
    target = cfg["targets"]["mastery"]
    dates = _quiz_dates(data, cfg["display"]["heatmap_weeks"])
    scores = _quiz_scores(data)
    rows = []
    for s in data.standards:
        fact = result.by_key(f"standard_mastery:{s.code}")
        cells = []
        for d in dates:
            v = round(mean(scores[(s.code, d)].values()))
            cells.append({"week": _label(_week_start(d)), "value": v,
                          "status": metric_status(v, target, None, cfg)})
        rows.append({"standard": s.code, "label": s.short_name, "subject": s.subject,
                     "fact_id": fact["id"], "status": fact["status"], "cells": cells})
    return {"weeks": [_label(_week_start(d)) for d in dates], "target": target, "rows": rows}


# ---- drill-down ----------------------------------------------------------

def build_drilldown(data: ClassData, result: RulesResult, fact_id: str) -> dict[str, Any] | None:
    fact = result.fact(fact_id)
    if fact is None:
        return None
    cfg = load_config()
    n = cfg["display"]["heatmap_weeks"]
    target = fact["target"]
    names = {s.id: s.display_name for s in data.scholars}
    t = fact["type"]
    scholars: list[dict[str, Any]] = []

    if t in ("standard_mastery", "subject_mastery"):
        scores = _quiz_scores(data)
        dates = _quiz_dates(data, n)
        codes = ([fact["standard"]] if t == "standard_mastery"
                 else [s.code for s in data.standards if s.subject == fact["subject"]])
        for sid, name in names.items():
            trend = [round(mean(scores[(c, d)][sid] for c in codes)) for d in dates]
            scholars.append({"id": sid, "name": name, "current": trend[-1], "trend": trend})
        title = (f"{fact['label']} ({fact['standard']})" if t == "standard_mastery"
                 else f"{fact['label']} mastery")
        metric = "Quiz score"
    elif t in ("attendance", "chronic_absence"):
        window = sorted({a.date for a in data.attendance})[-cfg["window"]["days"]:]
        absences: dict[str, int] = defaultdict(int)
        for a in data.attendance:
            if a.date in window and a.status == "absent":
                absences[a.scholar_id] += 1
        ids = fact.get("scholar_ids") or list(names)
        for sid in ids:
            trend = [p["value"] for p in attendance_series(data, n, sid)]
            current = round(100 * (len(window) - absences[sid]) / len(window))
            scholars.append({"id": sid, "name": names[sid], "current": current, "trend": trend,
                             "note": f"{absences[sid]} of {len(window)} days missed"})
        title = fact["label"]
        metric = "Attendance"
    else:  # homework, homework_weekday
        weekday = (["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"].index(fact["weekday"])
                   if t == "homework_weekday" else None)
        window = set(sorted({h.date for h in data.homework})[-cfg["window"]["days"]:])
        for sid, name in names.items():
            rows = [h.completed for h in data.homework if h.scholar_id == sid and h.date in window
                    and (weekday is None or h.date.weekday() == weekday)]
            current = round(100 * sum(rows) / len(rows))
            trend = [p["value"] for p in homework_series(data, n, sid, weekday)]
            scholars.append({"id": sid, "name": name, "current": current, "trend": trend})
        title = fact["label"]
        metric = "Homework turned in"

    for s in scholars:
        s["target"] = target
        s["status"] = metric_status(s["current"], target, None, cfg)
    scholars.sort(key=lambda s: (s["current"], s["name"]))
    return {
        "fact_id": fact_id,
        "title": title,
        "metric": metric,
        "target": target,
        "status": fact["status"],
        "below_target": sum(s["current"] < target for s in scholars),
        "scholars": scholars,
    }


# ---- verdict banner ------------------------------------------------------

AREA = {"standard_mastery": None, "subject_mastery": None, "attendance": "Attendance",
        "chronic_absence": "Attendance", "homework": "Homework", "homework_weekday": "Homework"}


def verdict_line(fact: dict[str, Any], window_weeks: int) -> str:
    """One plain-English line about a fact. Every number comes from the fact itself."""
    t = fact["type"]
    change = fact.get("change_2wk") or 0
    if t == "chronic_absence":
        return (f"{fact['scholars_below']} scholars missed {fact['min_absences']}+ days "
                f"in the last {window_weeks} weeks.")
    if t == "standard_mastery" and change <= -load_config()["status"]["drop_yellow"]:
        return f"{fact['label']} mastery fell {-change} points in {window_weeks} weeks."
    if t == "homework" and change <= -5:
        return f"Homework fell to {fact['value']}% (target {fact['target']}%)."
    noun = f"{fact['label']} mastery" if t in ("standard_mastery", "subject_mastery") else fact["label"]
    return f"{noun} is at {fact['value']}% (target {fact['target']}%)."


def build_verdict(result: RulesResult) -> dict[str, Any]:
    word = result.class_status.upper()
    top = result.fact(result.top_issue)
    if top is None:
        return {"status": result.class_status, "word": word, "area": None, "fact_id": None,
                "line": "Every subject, attendance and homework are on target."}
    area = AREA[top["type"]] or top["subject"].capitalize()
    line = verdict_line(top, result.context["window_weeks"])
    if result.class_status == "winning":
        line = f"One thing to watch: {line[0].lower()}{line[1:]}"
    return {"status": result.class_status, "word": word, "area": area, "fact_id": top["id"], "line": line}
