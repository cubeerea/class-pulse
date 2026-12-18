"""FastAPI routes (PRD section 9.1). Runs locally with uvicorn and on AWS Lambda via Mangum.

The Anthropic API key is read server-side only and never appears in any response.
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

from app import rules, views
from app.explain import Explainer, load_dotenv, prewarm_sdk
from app.models import ClassData

load_dotenv()

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "generated"
DEFAULT_SCENARIO = os.environ.get("CLASS_PULSE_SCENARIO", "fractions_slide")
SCENARIO_RE = re.compile(r"[a-z0-9_]{1,64}")
PUBLIC_META = ("cached", "latency_ms", "fallback_reason", "model")

app = FastAPI(title="Class Pulse API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CLASS_PULSE_CORS_ORIGINS", "*").split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

explainer = Explainer()
if os.environ.get("ANTHROPIC_API_KEY"):
    prewarm_sdk()
state: dict[str, str] = {"scenario": DEFAULT_SCENARIO}


# ---- data access ---------------------------------------------------------

def scenario_descriptions() -> dict[str, str]:
    import yaml

    raw = yaml.safe_load((DATA_DIR.parent / "scenarios.yaml").read_text())["scenarios"]
    return {name: spec["description"] for name, spec in raw.items() if (DATA_DIR / f"{name}.json").exists()}


@lru_cache(maxsize=16)
def load(scenario: str) -> tuple[ClassData, rules.RulesResult]:
    path = DATA_DIR / f"{scenario}.json"
    if not SCENARIO_RE.fullmatch(scenario) or not path.exists():
        raise HTTPException(404, f"Unknown scenario '{scenario}'")
    data = ClassData.load(path)
    return data, rules.compute(data)


def current(class_id: str, scenario: str | None) -> tuple[ClassData, rules.RulesResult]:
    # `scenario` lets a stateless deployment (Lambda) serve the scenario the browser chose.
    data, result = load(scenario or state["scenario"])
    if class_id != data.klass.id:
        raise HTTPException(404, f"Unknown class '{class_id}'")
    return data, result


def public_explanation(expl: dict[str, Any]) -> dict[str, Any]:
    meta = expl.get("meta", {})
    return {**{k: v for k, v in expl.items() if k != "meta"},
            "meta": {k: meta[k] for k in PUBLIC_META if k in meta}}


def llm_would_run() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY")) and explainer.guard.allows()


# ---- routes --------------------------------------------------------------

@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "scenario": state["scenario"]}


@app.get("/api/classes/{class_id}/summary")
def summary(class_id: str, scenario: str | None = None) -> dict[str, Any]:
    data, result = current(class_id, scenario)
    # Fast path: return at once. Include the explanation only if it costs no LLM call
    # (cached, or the template when the LLM is unavailable); otherwise the page fetches
    # /explanation separately so the screen never waits on the model.
    expl = explainer.cached(result)
    if expl is None and not llm_would_run():
        expl = explainer.explain(result)
    return {
        **result.to_json(),
        "scenario": data.scenario,
        "class": {"id": data.klass.id, "name": data.klass.name,
                  "teacher_name": data.klass.teacher_name, "grade": data.klass.grade},
        "verdict": views.build_verdict(result),
        "tiles": views.build_tiles(data, result),
        "heatmap": views.build_heatmap(data, result),
        "explanation": public_explanation(expl) if expl else None,
    }


@app.get("/api/classes/{class_id}/explanation")
def explanation(class_id: str, scenario: str | None = None) -> dict[str, Any]:
    _, result = current(class_id, scenario)
    return public_explanation(explainer.explain(result))


@app.get("/api/classes/{class_id}/drilldown")
def drilldown(class_id: str, fact_id: str = Query(..., pattern=r"^F\d+$"),
              scenario: str | None = None) -> dict[str, Any]:
    data, result = current(class_id, scenario)
    view = views.build_drilldown(data, result, fact_id)
    if view is None:
        raise HTTPException(404, f"Unknown fact '{fact_id}'")
    return view


@app.get("/api/scenarios")
def list_scenarios() -> dict[str, Any]:
    return {"current": state["scenario"],
            "scenarios": [{"name": n, "description": d} for n, d in scenario_descriptions().items()]}


@app.post("/api/scenarios/{name}")
def switch_scenario(name: str) -> dict[str, str]:
    if name not in scenario_descriptions():
        raise HTTPException(404, f"Unknown scenario '{name}'")
    state["scenario"] = name
    return {"current": name}


_mangum = Mangum(app, lifespan="off")


def handler(event: dict[str, Any], context: Any) -> Any:
    """Lambda entry point. A scheduled {"warmup": true} event keeps a container warm with the
    Anthropic SDK loaded, so real visitors don't pay its multi-second import."""
    if isinstance(event, dict) and event.get("warmup"):
        if os.environ.get("ANTHROPIC_API_KEY"):
            explainer._get_client()
        return {"warm": True}
    return _mangum(event, context)
