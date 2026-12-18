"""Grounding checks for AI explanations (PRD section 8, step 4).

The page never shows AI text that fails these checks:
  - every number in the text appears in a cited fact (or the shared time window);
  - every cited fact ID exists;
  - the output names the same top issue as the rules module;
  - why <= 2 sentences, next_step = 1 sentence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

MAX_WHY_SENTENCES = 2
MAX_NEXT_SENTENCES = 1
MAX_WHY_CHARS = 320
MAX_NEXT_CHARS = 220

# Fields whose numbers the text may quote. Changes may be quoted as "fell 21 points".
NUMERIC_FIELDS = ("value", "target", "value_2wk_ago", "change_2wk", "scholars_below",
                  "min_absences", "other_days_value")
CONTEXT_FIELDS = ("window_weeks", "window_days", "class_size")
# Prefer the most "headline" field when the same number appears twice in a fact.
FIELD_PRIORITY = {f: i for i, f in enumerate(NUMERIC_FIELDS)}

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "dozen": 12,
    "half": None, "quarter": None, "third": None, "twice": None, "double": None,
}
NUMBER_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?%?")
WORD_RE = re.compile(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", re.IGNORECASE)
CODE_RE = re.compile(r"\b(?:\d\.[A-Z]{1,3}(?:\.[A-Z])?\.\d+|R[LI]\.\d\.\d+)\b")
SENTENCE_END_RE = re.compile(r"[.!?]+(?=\s|$)")

ATTENDANCE_WORDS = ("attend", "absen", "missed", "missing", "days")
TOPIC_WORDS: dict[str, tuple[str, ...]] = {
    "attendance": ATTENDANCE_WORDS,
    "chronic_absence": ATTENDANCE_WORDS,
    "homework": ("homework",),
}


@dataclass
class VerifyResult:
    ok: bool
    errors: list[str] = field(default_factory=list)


# ---- helpers -------------------------------------------------------------

def _facts_by_id(facts_json: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f["id"]: f for f in facts_json["facts"]}


def _number_sources(cited: list[str], facts_json: dict[str, Any]) -> list[tuple[float, str | None, str]]:
    """(number, fact_id, field) the text may use, top issue first, then cited order."""
    by_id = _facts_by_id(facts_json)
    order = list(dict.fromkeys(([facts_json.get("top_issue")] if facts_json.get("top_issue") in cited else []) + cited))
    out: list[tuple[float, str | None, str]] = []
    for fid in order:
        fact = by_id.get(fid)
        if not fact:
            continue
        for name in sorted(NUMERIC_FIELDS, key=FIELD_PRIORITY.get):
            v = fact.get(name)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append((float(v), fid, name))
                if v < 0:
                    out.append((float(-v), fid, name))
    ctx = facts_json.get("context", {})
    for name in CONTEXT_FIELDS:
        if isinstance(ctx.get(name), int):
            out.append((float(ctx[name]), None, name))
    return out


CLASS_RE = re.compile(r"\b(?:class\s+)?\d[A-Z]\b", re.IGNORECASE)  # "Class 4B", "4B"


def _mask_codes(text: str) -> str:
    """Hide standard codes (4.NF.B.3, RL.4.1) and class names (Class 4B): their digits aren't data."""
    text = CODE_RE.sub(lambda m: "§" * len(m.group()), text)
    return CLASS_RE.sub(lambda m: "§" * len(m.group()), text)


def count_sentences(text: str) -> int:
    masked = re.sub(r"(\d)\.(\d)", r"\1,\2", _mask_codes(text.strip()))
    parts = [p for p in SENTENCE_END_RE.split(masked) if p.strip()]
    return len(parts)


def _aliases(fact: dict[str, Any]) -> list[str]:
    t = fact["type"]
    if t in TOPIC_WORDS:
        return list(TOPIC_WORDS[t])
    if t == "homework_weekday":
        return [fact["weekday"].lower()]
    if t == "subject_mastery":
        return [fact["subject"]]
    label = fact["label"].lower()
    return [fact["standard"].lower(), label, label.split(" (")[0], label.split()[0].rstrip("s")]


# ---- public API ----------------------------------------------------------

def annotate(text: str, cited: list[str], facts_json: dict[str, Any]) -> list[dict[str, Any]]:
    """Split text into segments; each grounded number points at the fact field it came from."""
    sources = _number_sources(cited, facts_json)
    masked = _mask_codes(text)
    segments: list[dict[str, Any]] = []
    pos = 0
    for m in NUMBER_RE.finditer(masked):
        num = float(m.group().rstrip("%"))
        src = next(((fid, f) for v, fid, f in sources if v == num), None)
        if src is None:
            continue
        if m.start() > pos:
            segments.append({"text": text[pos:m.start()]})
        segments.append({"text": text[m.start():m.end()], "fact_id": src[0], "field": src[1]})
        pos = m.end()
    if pos < len(text):
        segments.append({"text": text[pos:]})
    return segments


def verify(output: Any, facts_json: dict[str, Any]) -> VerifyResult:
    errors: list[str] = []
    if not isinstance(output, dict):
        return VerifyResult(False, ["output is not a JSON object"])
    why, nxt, cited = output.get("why"), output.get("next_step"), output.get("cited_facts")
    if not isinstance(why, str) or not why.strip():
        errors.append("missing 'why'")
    if not isinstance(nxt, str) or not nxt.strip():
        errors.append("missing 'next_step'")
    if not isinstance(cited, list) or not all(isinstance(c, str) for c in cited):
        errors.append("'cited_facts' must be a list of fact IDs")
    if "top_issue" not in output:
        errors.append("missing 'top_issue'")
    if errors:
        return VerifyResult(False, errors)

    by_id = _facts_by_id(facts_json)
    for fid in cited:
        if fid not in by_id:
            errors.append(f"cited fact {fid} does not exist")

    # Same top issue as the rules module.
    rules_top = facts_json.get("top_issue")
    if output["top_issue"] != rules_top:
        errors.append(f"top issue {output['top_issue']!r} differs from rules top issue {rules_top!r}")
    if rules_top is not None:
        if rules_top not in cited:
            errors.append(f"top issue {rules_top} is not cited")
        text = f"{why} {nxt}".lower()
        if not any(a in text for a in _aliases(by_id[rules_top])):
            errors.append(f"text does not name the top issue ({by_id[rules_top]['label']})")

    # Every number is grounded in a cited fact.
    allowed = {v for v, _, _ in _number_sources([c for c in cited if c in by_id], facts_json)}
    for label, text in (("why", why), ("next_step", nxt)):
        for m in NUMBER_RE.finditer(_mask_codes(text)):
            if float(m.group().rstrip("%")) not in allowed:
                errors.append(f"{label}: number {m.group()} is not in any cited fact")
        for m in WORD_RE.finditer(text):
            value = NUMBER_WORDS[m.group().lower()]
            if value is None or float(value) not in allowed:
                errors.append(f"{label}: number word '{m.group()}' is not grounded in a cited fact")

    # Length limits.
    if count_sentences(why) > MAX_WHY_SENTENCES or len(why) > MAX_WHY_CHARS:
        errors.append(f"why is longer than {MAX_WHY_SENTENCES} sentences / {MAX_WHY_CHARS} chars")
    if count_sentences(nxt) > MAX_NEXT_SENTENCES or len(nxt) > MAX_NEXT_CHARS:
        errors.append(f"next_step is longer than {MAX_NEXT_SENTENCES} sentence / {MAX_NEXT_CHARS} chars")

    return VerifyResult(not errors, errors)
