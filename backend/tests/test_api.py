"""API tests: both endpoints return valid data for every scenario; the key never leaks."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import main
from data.generate_data import load_scenarios

SCENARIOS = list(load_scenarios())
FAKE_KEY = "sk-ant-test-not-a-real-key-123456"


@pytest.fixture()
def client(monkeypatch, tmp_path) -> TestClient:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(main.explainer, "cache_dir", tmp_path)
    main.explainer._memory.clear()
    return TestClient(main.app)


@pytest.mark.parametrize("name", SCENARIOS)
def test_summary_and_drilldown_for_every_scenario(client: TestClient, name: str) -> None:
    assert client.post(f"/api/scenarios/{name}").json() == {"current": name}
    s = client.get("/api/classes/4B/summary").json()
    assert s["scenario"] == name
    assert s["class_status"] in {"winning", "watch", "losing"}
    assert {"facts", "top_issue", "tiles", "heatmap", "explanation", "verdict"} <= set(s)
    assert len(s["tiles"]) == 3
    assert len(s["heatmap"]["rows"]) == 8 and all(len(r["cells"]) == 6 for r in s["heatmap"]["rows"])
    # LLM down -> template explanation inline, never empty.
    assert s["explanation"]["source"] == "template" and s["explanation"]["why"]
    assert all("scholar_ids" not in f for f in s["facts"])
    for fact in s["facts"]:
        d = client.get("/api/classes/4B/drilldown", params={"fact_id": fact["id"]})
        assert d.status_code == 200, fact
        body = d.json()
        assert body["scholars"], fact
        currents = [x["current"] for x in body["scholars"]]
        assert currents == sorted(currents)  # sorted by need


def test_scenario_query_param_overrides_state(client: TestClient) -> None:
    client.post("/api/scenarios/all_green")
    s = client.get("/api/classes/4B/summary", params={"scenario": "homework_mondays"}).json()
    assert s["scenario"] == "homework_mondays"


def test_unknown_things_404(client: TestClient) -> None:
    assert client.get("/api/classes/9Z/summary").status_code == 404
    assert client.get("/api/classes/4B/drilldown", params={"fact_id": "F999"}).status_code == 404
    assert client.post("/api/scenarios/nope").status_code == 404
    assert client.get("/api/classes/4B/summary", params={"scenario": "../etc"}).status_code == 404


def test_scenarios_list(client: TestClient) -> None:
    body = client.get("/api/scenarios").json()
    assert {s["name"] for s in body["scenarios"]} == set(SCENARIOS)


def test_api_key_never_sent_to_client(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    monkeypatch.setattr(main.explainer, "cache_dir", tmp_path)
    main.explainer._memory.clear()

    class Boom:
        def complete(self, system: str, user: str):  # simulate the API being unreachable
            raise ConnectionError(FAKE_KEY)

    monkeypatch.setattr(main.explainer, "_client", Boom())
    client = TestClient(main.app)
    bodies = [
        client.get("/api/classes/4B/summary").text,
        client.get("/api/classes/4B/explanation").text,
        client.get("/api/scenarios").text,
        client.get("/api/health").text,
    ]
    assert all(FAKE_KEY not in b for b in bodies)
    assert all("sk-ant" not in b for b in bodies)
    expl = client.get("/api/classes/4B/explanation").json()
    assert expl["source"] == "template"


def test_warmup_event_does_not_hit_the_api(monkeypatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main.handler({"warmup": True}, None) == {"warm": True}
