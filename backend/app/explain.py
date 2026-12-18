"""AI explanation: facts in, short "why" + one next step out, verified or replaced by a template.

Pipeline (PRD section 8):
  1. rules.py produces facts.
  2. The LLM gets only the public facts JSON (no names, no raw records).
  3. Output is strict JSON: {why, next_step, cited_facts, top_issue}.
  4. verify.py checks it. On rejection, API failure, missing key or the daily cost cap,
     a template built from the top fact is used instead. Unverified AI text is never returned.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from datetime import date
from pathlib import Path
from typing import Any, Protocol

from app.rules import RulesResult, load_config
from app.verify import annotate, verify

MODEL = os.environ.get("CLASS_PULSE_MODEL", "claude-haiku-5-5")
PROMPT_VERSION = "v5"
# USD per million tokens for claude-haiku-5-5 (prompts under 100K tokens).
PRICE_IN, PRICE_OUT = 0.10, 0.50
MAX_ATTEMPTS = 2          # one retry with the verifier's errors, then the template
REQUEST_TIMEOUT_S = 5.0   # per model call
RETRY_IF_UNDER_S = 2.5    # only retry when the first call was quick, so the panel never waits > ~6 s

BACKEND_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = Path(os.environ.get("CLASS_PULSE_CACHE_DIR", BACKEND_DIR / ".cache"))

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "why": {"type": "string"},
        "next_step": {"type": "string"},
        "cited_facts": {"type": "array", "items": {"type": "string"}},
        "top_issue": {"type": ["string", "null"]},
    },
    "required": ["why", "next_step", "cited_facts", "top_issue"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You write the "why" and the "next step" for a dashboard a busy elementary-school teacher reads in five seconds.

You receive JSON facts computed by a rules engine. The rules engine has already decided every status color and the top issue. You explain; you never re-decide.

Output JSON with exactly these keys:
- "why": at most 2 short sentences. Say what changed and since when, about the top issue first. Plain words a teacher uses. No statistics terms.
- "next_step": exactly 1 sentence. One concrete action the teacher can do tomorrow, tied to the top issue. Name the standard, the weekday, or the group of scholars when relevant. Never generic advice like "keep monitoring" or "continue to track".
- "cited_facts": the IDs of every fact you used. Always include the top issue.
- "top_issue": copy the "top_issue" value from the input exactly (it may be null).

What the fields mean:
- value / value_2wk_ago: for mastery, the class average quiz score (%); for attendance and homework, the class rate (%). It is NOT a share of scholars.
- scholars_below: how many scholars are below target. change_2wk: points gained or lost over the window.
- For chronic_absence, value is the attendance rate of the flagged scholars only.

Hard rules:
- Every number you write must appear in a fact you cite (value, target, value_2wk_ago, change_2wk, scholars_below, min_absences, other_days_value) or be the window length (window_weeks / window_days). Copy numbers exactly. Do not compute new numbers (no differences, sums, averages or percentages of your own). Write numbers as digits, never as words, and do not use words like "half", "double" or "twice".
- A change of -21 may be written as "fell 21 points". A value of 61 with target 80 is written "61% (target 80%)" or "61%, below the 80% target".
- Do not mention the class name, the grade, times of day, or durations (no "15 minutes"). Never write the word "one" ("a" or "the" usually works).
- Keep "why" under 280 characters and "next_step" under 200 characters, as one sentence with no semicolons.
- Say "scholars", never "students".
- Do not mention fact IDs in the text.
- Only use facts with status "red" or "yellow" as problems. Green facts are on target.
- If "top_issue" is null, everything is on target: say so plainly in "why", and make "next_step" say no fix is needed (for example, keep the current plan). Do not invent a problem.
- If class_status is "winning" but there is a top issue, it is one thing to watch, not a crisis; keep the tone calm."""


# ---- configuration helpers --------------------------------------------------

def load_dotenv(path: Path = BACKEND_DIR / ".env") -> None:
    """Minimal .env reader (no extra dependency). Existing env vars win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def daily_cap_usd() -> float:
    return float(os.environ.get("CLASS_PULSE_DAILY_CAP_USD", "1.00"))


# ---- template fallback ------------------------------------------------------

def _template_sentences(fact: dict[str, Any], weeks: int) -> tuple[str, str]:
    t, v, tgt, n = fact["type"], fact["value"], fact["target"], fact["scholars_below"]
    prev, change = fact.get("value_2wk_ago"), fact.get("change_2wk") or 0
    drop_yellow = load_config()["status"]["drop_yellow"]
    if t == "standard_mastery":
        name = f"{fact['label']} ({fact['standard']})"
        if change <= -drop_yellow and prev is not None:
            why = f"{name} fell from {prev}% to {v}% in {weeks} weeks; {n} scholars are below the {tgt}% target."
        else:
            why = f"{name} is at {v}% (target {tgt}%); {n} scholars are below target."
        step = f"Reteach {fact['description'][0].lower()}{fact['description'][1:]} in small groups tomorrow, starting with the {n} scholars below {tgt}%."
    elif t == "subject_mastery":
        why = f"{fact['label']} is at {v}% (target {tgt}%); {n} scholars are below target."
        step = f"Pick the lowest {fact['subject']} standard and reteach it to the {n} scholars below {tgt}% tomorrow."
    elif t == "chronic_absence":
        why = (f"{n} scholars missed {fact['min_absences']}+ days in the last {weeks} weeks; "
               f"their attendance is {v}% (target {tgt}%).")
        step = f"Call home tomorrow for the {n} scholars who missed {fact['min_absences']}+ days."
    elif t == "homework_weekday":
        day = fact["weekday"]
        why = (f"{day} homework completion is {v}% (target {tgt}%), "
               f"while other days are at {fact['other_days_value']}%.")
        step = f"Send a reminder home before {day} and check in with the {n} scholars who missed {day} homework."
    elif t == "homework":
        why = (f"Homework completion is {v}% (target {tgt}%), down from {prev}% {weeks} weeks earlier."
               if prev is not None and change < 0 else f"Homework completion is {v}% (target {tgt}%).")
        step = f"Check in tomorrow with the {n} scholars below {tgt}% on homework."
    else:  # attendance
        why = f"Attendance is {v}% over the last {weeks} weeks (target {tgt}%)."
        step = f"Call home for the {n} scholars who missed school in the last {weeks} weeks."
    return why, step


def template_explanation(result: RulesResult) -> dict[str, Any]:
    weeks = result.context["window_weeks"]
    top = result.fact(result.top_issue)
    if top is None:
        why = "Every subject, attendance and homework are at or above target."
        step = "No fix is needed this week; keep the current plan."
        cited: list[str] = []
    else:
        why, step = _template_sentences(top, weeks)
        cited = [top["id"]]
    return {"why": why, "next_step": step, "cited_facts": cited, "top_issue": result.top_issue}


# ---- cost guard ----------------------------------------------------------------

class CostGuard:
    """Hard daily cap on LLM spend, persisted in a small ledger file."""

    def __init__(self, path: Path | None = None, cap_usd: float | None = None) -> None:
        self.path = path or CACHE_DIR / "spend.json"
        self.cap = daily_cap_usd() if cap_usd is None else cap_usd
        self._lock = threading.Lock()

    def _read(self) -> dict[str, float]:
        try:
            return json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}

    def spent_today(self) -> float:
        return self._read().get(date.today().isoformat(), 0.0)

    def allows(self) -> bool:
        return self.spent_today() < self.cap

    def add(self, usd: float) -> None:
        with self._lock:
            ledger = self._read()
            today = date.today().isoformat()
            ledger = {today: ledger.get(today, 0.0) + usd}  # keep only today
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(ledger))


# ---- LLM call ------------------------------------------------------------------

class LLMClient(Protocol):
    def complete(self, system: str, user: str) -> tuple[str, int, int]:
        """Return (text, input_tokens, output_tokens)."""
        ...


def prewarm_sdk() -> None:
    """Import the SDK in the background. It is slow to import (seconds on Lambda), and doing it
    here lets the summary answer at once while the first explanation finds the SDK ready."""
    threading.Thread(target=lambda: __import__("anthropic"), daemon=True).start()


class AnthropicClient:
    def __init__(self) -> None:
        import anthropic  # usually already imported by prewarm_sdk()

        self._client = anthropic.Anthropic(timeout=REQUEST_TIMEOUT_S, max_retries=0)

    def complete(self, system: str, user: str) -> tuple[str, int, int]:
        # Haiku 5.5 rejects non-default temperature, so determinism comes from no thinking,
        # low effort, a strict JSON schema, and caching per data version.
        response = self._client.messages.create(
            model=MODEL,
            max_tokens=600,
            system=system,
            thinking={"type": "disabled"},
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
            messages=[{"role": "user", "content": user}],
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("model refused")
        text = next(b.text for b in response.content if b.type == "text")
        return text, response.usage.input_tokens, response.usage.output_tokens


def _user_prompt(facts_json: dict[str, Any], feedback: list[str] | None) -> str:
    msg = "Facts:\n" + json.dumps(facts_json, separators=(",", ":"))
    if feedback:
        msg += ("\n\nYour previous answer was rejected by the checker for these reasons. "
                "Fix them:\n- " + "\n- ".join(feedback))
    return msg


# ---- public entry point ------------------------------------------------------

class Explainer:
    def __init__(self, client: LLMClient | None = None, guard: CostGuard | None = None,
                 cache_dir: Path | None = None, use_llm: bool = True) -> None:
        self._client = client
        self.guard = guard or CostGuard()
        self.cache_dir = cache_dir or CACHE_DIR
        self.use_llm = use_llm
        self._memory: dict[str, dict[str, Any]] = {}

    def _get_client(self) -> LLMClient | None:
        if self._client is None and os.environ.get("ANTHROPIC_API_KEY"):
            self._client = AnthropicClient()
        return self._client

    @staticmethod
    def cache_key(facts_json: dict[str, Any]) -> str:
        blob = json.dumps(facts_json, sort_keys=True) + MODEL + PROMPT_VERSION
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    def cached(self, result: RulesResult) -> dict[str, Any] | None:
        key = self.cache_key(result.to_json())
        if key in self._memory:
            return self._memory[key]
        path = self.cache_dir / f"explain_{key}.json"
        if path.exists():
            self._memory[key] = json.loads(path.read_text())
            return self._memory[key]
        return None

    def _store(self, key: str, value: dict[str, Any]) -> None:
        self._memory[key] = value
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            (self.cache_dir / f"explain_{key}.json").write_text(json.dumps(value))
        except OSError:
            pass  # read-only filesystem: memory cache only

    def explain(self, result: RulesResult, use_cache: bool = True) -> dict[str, Any]:
        facts_json = result.to_json()
        key = self.cache_key(facts_json)
        if use_cache and (hit := self.cached(result)) is not None:
            return {**hit, "meta": {**hit["meta"], "cached": True}}

        started = time.perf_counter()
        meta: dict[str, Any] = {"model": MODEL, "attempts": 0, "cost_usd": 0.0,
                                "first_try_pass": False, "errors": [], "cached": False}
        output: dict[str, Any] | None = None
        client = self._get_client() if self.use_llm else None

        if client is None:
            meta["fallback_reason"] = "no API key" if self.use_llm else "LLM disabled"
        elif not self.guard.allows():
            meta["fallback_reason"] = "daily cost cap reached"
        else:
            feedback: list[str] | None = None
            for attempt in range(1, MAX_ATTEMPTS + 1):
                meta["attempts"] = attempt
                try:
                    text, tin, tout = client.complete(SYSTEM_PROMPT, _user_prompt(facts_json, feedback))
                except Exception as exc:  # API down, timeout, refusal: never break the page
                    meta["fallback_reason"] = f"API error: {type(exc).__name__}"
                    break
                cost = (tin * PRICE_IN + tout * PRICE_OUT) / 1_000_000
                meta["cost_usd"] += cost
                self.guard.add(cost)
                try:
                    candidate = json.loads(text)
                except ValueError:
                    candidate = None
                check = verify(candidate, facts_json)
                if check.ok:
                    output = candidate
                    meta["first_try_pass"] = attempt == 1
                    break
                meta["errors"].append(check.errors)
                feedback = check.errors
                if not self.guard.allows() or time.perf_counter() - started > RETRY_IF_UNDER_S:
                    break
            if output is None and "fallback_reason" not in meta:
                meta["fallback_reason"] = "verifier rejected the AI output"

        source = "ai" if output is not None else "template"
        output = output or template_explanation(result)
        cited = output["cited_facts"]
        meta["latency_ms"] = round((time.perf_counter() - started) * 1000)
        value = {
            **output,
            "source": source,
            "why_segments": annotate(output["why"], cited, facts_json),
            "next_step_segments": annotate(output["next_step"], cited, facts_json),
            "meta": meta,
        }
        # Cache AI answers and deliberate fallbacks; don't pin a transient API error.
        if source == "ai" or meta.get("fallback_reason") in ("verifier rejected the AI output",):
            self._store(key, value)
        return value
