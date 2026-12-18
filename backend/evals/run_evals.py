"""Run every scenario through the full pipeline and report the PRD section 10 metrics.

    uv run python evals/run_evals.py            # live LLM if ANTHROPIC_API_KEY is set (in env or backend/.env)
    uv run python evals/run_evals.py --no-llm   # template-only baseline

Writes evals/results.md.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app import rules  # noqa: E402
from app.explain import MODEL, CostGuard, Explainer, load_dotenv  # noqa: E402
from app.verify import verify  # noqa: E402
from data.generate_data import generate, load_scenarios  # noqa: E402

RESULTS = BACKEND / "evals" / "results.md"


def run(use_llm: bool) -> str:
    scenarios = load_scenarios()
    explainer = Explainer(use_llm=use_llm, guard=CostGuard(BACKEND / ".cache" / "eval_spend.json", 2.0))
    rows, lines = [], []
    for name, spec in scenarios.items():
        result = rules.compute(generate(name))
        facts = result.to_json()
        expected = spec["expected"]["top_issue"]
        top = result.fact(result.top_issue)
        rules_ok = (top is None and not expected) or (top is not None and top["key"] in expected)
        status_ok = result.class_status == spec["expected"]["class_status"]

        out = explainer.explain(result, use_cache=False)
        shown = {k: out[k] for k in ("why", "next_step", "cited_facts", "top_issue")}
        check = verify(shown, facts)
        ungrounded = sum("number" in e for e in check.errors)
        named_ok = rules_ok and out["top_issue"] == result.top_issue and check.ok
        m = out["meta"]
        rows.append({
            "name": name, "status_ok": status_ok, "rules_ok": rules_ok, "named_ok": named_ok,
            "ai_named_ok": named_ok and out["source"] == "ai", "source": out["source"],
            "ungrounded": ungrounded, "first_try": m["first_try_pass"], "attempts": m["attempts"],
            "latency": m["latency_ms"], "cost": m["cost_usd"], "reason": m.get("fallback_reason", ""),
            "why": out["why"], "next": out["next_step"],
        })
        print(f"{name:30} {out['source']:8} top={'ok' if named_ok else 'WRONG'} "
              f"{m['latency_ms']:>5} ms  {m.get('fallback_reason', '')}")

    n = len(rows)
    mode = ("template only (--no-llm)" if not use_llm else
            "live LLM" if os.environ.get("ANTHROPIC_API_KEY") else "template only (no API key set)")
    llm_rows = [r for r in rows if r["attempts"] > 0]
    lines += [
        "# Eval results",
        "",
        f"Run: {datetime.now():%Y-%m-%d %H:%M} · model `{MODEL}` · mode: {mode}",
        "",
        "| Metric | Result | Target |",
        "|---|---|---|",
        f"| Class status matches planted story | {sum(r['status_ok'] for r in rows)}/{n} | {n}/{n} |",
        f"| Top issue correct (shown explanation) | {sum(r['named_ok'] for r in rows)}/{n} | ≥ 9/{n} |",
        f"| Top issue correct, AI-written only | {sum(r['ai_named_ok'] for r in rows)}/{n} | — |",
        f"| Ungrounded numbers shown | {sum(r['ungrounded'] for r in rows)} | 0 |",
        f"| Verifier pass on first try (LLM calls) | {sum(r['first_try'] for r in llm_rows)}/{len(llm_rows)} | — |",
        f"| Fallback rate | {sum(r['source'] == 'template' for r in rows)}/{n} | — |",
        f"| Mean latency per explanation | {mean(r['latency'] for r in rows):.0f} ms (max {max(r['latency'] for r in rows)} ms) | < 4000 ms |",
        f"| Mean cost per explanation | ${mean(r['cost'] for r in rows):.6f} | — |",
        "",
        "## Per scenario",
        "",
        "| Scenario | Source | Top issue | Attempts | Latency | Why | Next step |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        source = r["source"] + (f" ({r['reason']})" if r["reason"] else "")
        lines.append(f"| `{r['name']}` | {source} | {'✓' if r['named_ok'] else '✗'} | {r['attempts']} | "
                     f"{r['latency']} ms | {r['why']} | {r['next']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-llm", action="store_true", help="template explanations only")
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args()
    load_dotenv()
    report = run(use_llm=not args.no_llm)
    args.out.write_text(report)
    print(f"\nwrote {args.out.relative_to(BACKEND)}")


if __name__ == "__main__":
    main()
