"""Explainer pipeline tests with a fake LLM (no network, no API key needed)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app import rules
from app.explain import CostGuard, Explainer
from data.generate_data import generate

GOOD = {
    "why": "Fractions (4.NF.B.3) fell from 82% to 61% in 2 weeks.",
    "next_step": "Reteach adding fractions to the 28 scholars below 80% in small groups tomorrow.",
    "cited_facts": ["F3"],
    "top_issue": "F3",
}
BAD = dict(GOOD, next_step="Reteach fractions to the 12 scholars below 70% tomorrow.")


class FakeClient:
    def __init__(self, *replies: dict | Exception) -> None:
        self.replies = list(replies)
        self.calls = 0

    def complete(self, system: str, user: str) -> tuple[str, int, int]:
        self.calls += 1
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        assert "Facts:" in user and "first_name" not in user  # facts only, no names
        return json.dumps(reply), 1500, 120


@pytest.fixture()
def result() -> rules.RulesResult:
    return rules.compute(generate("fractions_slide"))


def make(tmp_path: Path, client: FakeClient | None, cap: float = 1.0) -> Explainer:
    return Explainer(client=client, guard=CostGuard(tmp_path / "spend.json", cap), cache_dir=tmp_path)


def test_verified_ai_output_is_used(tmp_path: Path, result) -> None:
    out = make(tmp_path, FakeClient(GOOD)).explain(result)
    assert out["source"] == "ai"
    assert out["meta"]["first_try_pass"]
    assert any(s.get("fact_id") == "F3" for s in out["why_segments"])


def test_retry_then_pass(tmp_path: Path, result) -> None:
    client = FakeClient(BAD, GOOD)
    out = make(tmp_path, client).explain(result)
    assert out["source"] == "ai" and client.calls == 2
    assert not out["meta"]["first_try_pass"]


def test_rejected_twice_falls_back_to_template(tmp_path: Path, result) -> None:
    out = make(tmp_path, FakeClient(BAD, BAD)).explain(result)
    assert out["source"] == "template"
    assert "12" not in out["next_step"]
    assert out["meta"]["fallback_reason"] == "verifier rejected the AI output"


def test_api_error_falls_back(tmp_path: Path, result) -> None:
    out = make(tmp_path, FakeClient(TimeoutError("down"))).explain(result)
    assert out["source"] == "template"
    assert "API error" in out["meta"]["fallback_reason"]


def test_no_api_key_falls_back(tmp_path: Path, result, monkeypatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = make(tmp_path, None).explain(result)
    assert out["source"] == "template"
    assert out["meta"]["fallback_reason"] == "no API key"
    assert "61%" in out["why"]


def test_cost_cap_blocks_calls(tmp_path: Path, result) -> None:
    client = FakeClient(GOOD)
    guard = CostGuard(tmp_path / "spend.json", cap_usd=0.0)
    out = Explainer(client=client, guard=guard, cache_dir=tmp_path).explain(result)
    assert client.calls == 0
    assert out["meta"]["fallback_reason"] == "daily cost cap reached"


def test_spend_is_recorded(tmp_path: Path, result) -> None:
    guard = CostGuard(tmp_path / "spend.json", 1.0)
    Explainer(client=FakeClient(GOOD), guard=guard, cache_dir=tmp_path).explain(result)
    assert guard.spent_today() == pytest.approx((1500 * 0.10 + 120 * 0.50) / 1e6)


def test_cache_prevents_second_call(tmp_path: Path, result) -> None:
    client = FakeClient(GOOD)
    explainer = make(tmp_path, client)
    explainer.explain(result)
    again = explainer.explain(result)
    assert client.calls == 1 and again["meta"]["cached"]
    # A fresh process reads the file cache too.
    assert make(tmp_path, FakeClient()).explain(result)["source"] == "ai"
