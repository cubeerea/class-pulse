# Class Pulse: is my class winning or losing?

Teachers' data is spread across gradebooks, quizzes, attendance and homework trackers, so "how is my class doing, and what do I do about it?" means opening several tools between periods. Class Pulse answers it on one screen in five seconds: winning or losing, where, why, and one thing to do tomorrow.

![Class Pulse screenshot: LOSING in Math. Fractions mastery fell 21 points in 2 weeks.](docs/screenshot.png)

**Live API:** `https://k6z11azfad.execute-api.us-east-1.amazonaws.com/api/classes/4B/summary` (AWS Lambda). **Live screen:** _frontend deploy pending, see [docs/DEPLOY.md](docs/DEPLOY.md)._ Use the **Demo** menu (top right) to switch between 10 planted stories.

> All data is synthetic. Names come from Faker. No real student data is used anywhere, so the repo can be public under FERPA.

## How it works

```
generate_data.py ─▶ ClassData ─▶ rules.py ─▶ facts (F1…Fn, status, top issue)
  (10 planted       (Canvas could     │                 │
   scenarios)        replace this)    │                 ├─▶ verdict, tiles, heatmap (deterministic)
                                      │                 └─▶ explain.py ─▶ Claude Haiku 5.5 ─▶ verify.py
                                      │                                    │ fail / no key / cap
                                      │                                    └─▶ template from top fact
                                      └─▶ drill-down (scholars behind a fact)
```

### How status is decided (rules, never the AI)

All color logic lives in [`backend/app/rules.py`](backend/app/rules.py). Every threshold is in [`backend/app/config.yaml`](backend/app/config.yaml), with a comment on why it was chosen.

| | Rule |
|---|---|
| **Green** | At or above target. Targets: mastery 80%, attendance 95%, homework 85%. |
| **Yellow** | Up to 15 points below target, **or** down 10+ points over 2 weeks. |
| **Red** | More than 15 points below target, **or** down 15+ points over 2 weeks. |
| **Class** | **Losing** if anything is red. **Winning** if nothing is red and at most 1 item is yellow. **Watch** otherwise. |
| **Top issue** | The red or yellow item with the largest (gap to target × scholars affected). Ties go to the more recent drop. |

Two extra rules, both in the config file:
- **Chronic absence:** 3+ absences in 10 days flags a scholar. 1 flagged scholar is yellow, 3+ is red.
- **Weekday homework:** a single weekday is called out only if it's below target **and** 10+ points below the other days. A class-wide slide doesn't show up as five weekday problems.

The rules module outputs a list of **facts**, each with an ID. That list is the only thing the AI sees.

### How the AI is kept honest

1. **Facts only.** The model gets the public facts JSON: no names, no raw records, no scholar IDs.
2. **Strict JSON.** Output is `{why, next_step, cited_facts, top_issue}`, enforced with a JSON schema (`output_config.format`).
3. **Verifier in code** ([`verify.py`](backend/app/verify.py)) rejects any output that:
   - uses a number not found in a cited fact (spelled-out numbers like "fifteen" and "half" count too);
   - cites a fact ID that doesn't exist;
   - names a different top issue than the rules module, or doesn't mention it at all;
   - is longer than 2 sentences of why plus 1 next step.
4. **One retry, then a template.** A rejected answer gets one retry with the verifier's errors attached. If that also fails, or the API is down, the key is missing, or the **daily cost cap** is hit, the page shows a template built from the top fact. Unverified AI text never reaches the screen.
5. **Traceable numbers.** Every number in the explanation is underlined. Hovering or focusing it shows the fact it came from.
6. **Cache.** Explanations are cached per (facts, model, prompt version), so reloads don't call the model again.

The verdict banner, tiles and heatmap are entirely deterministic. The AI writes only the "Why, and what next" panel.

## Eval results

`uv run python evals/run_evals.py` runs all 10 scenarios through the full pipeline and writes [`backend/evals/results.md`](backend/evals/results.md).

| Metric | Live LLM (`claude-haiku-5-5`) | Template only (LLM down) | Target |
|---|---|---|---|
| Class status matches planted story | 10/10 | 10/10 | 10/10 |
| Top issue correct | **10/10** | 10/10 | ≥ 9/10 (S4) |
| Ungrounded numbers shown | **0** | 0 | 0 (S3) |
| Verifier pass on first try | 9/10 (prompt v4; v3 was 4/10) | — | — |
| Fallback to template | 0/10 | 10/10 | — |
| Explanation latency | mean 2.2 s, max 4.1 s (uncached) | instant | < 4 s (S5) |
| Cost per explanation | ~$0.0004 | $0 | — |

The page works with the LLM down (S6): with no key, every scenario shows the template explanation.

The first live run passed the checker on the first try only 4/10 times. The rejections were "Class **4**B" read as a number, the word "one", "**15** minutes" and an overlong next step. Prompt v4 rules those out, and the checker now ignores the class name; first-try passes rose to 9/10.

Unit tests: 105 backend tests (rules, verifier, explainer with a fake LLM, API) and 14 frontend tests (a smoke test for every scenario).

## User testing

The 5-second test protocol is in [docs/USER_TEST.md](docs/USER_TEST.md), and every round is logged in [CHANGELOG.md](CHANGELOG.md). Round 0 is a design self-review that fixed six readability problems; it is not a user test. Rounds 1 and 2 with real people (ideally including a teacher) haven't been run yet.

## Run it locally

```bash
# backend (Python 3.11, uv)
cd backend
cp .env.example .env            # optional: paste ANTHROPIC_API_KEY to get AI explanations
uv sync
uv run python data/generate_data.py --all     # regenerate the 10 scenarios (already committed)
uv run pytest -q
uv run uvicorn app.main:app --port 8000

# frontend (Node 22)
cd frontend
npm install
npm run dev                     # http://localhost:5173, proxies /api to :8000
npm run dev:mock                # no backend: serves frontend/fixtures
npm test && npm run build
```

### API

| Route | Returns |
|---|---|
| `GET /api/classes/4B/summary` | class_status, facts, top_issue, verdict, tiles, heatmap, explanation (or `null` while the AI is working) |
| `GET /api/classes/4B/explanation` | the verified AI explanation or the template |
| `GET /api/classes/4B/drilldown?fact_id=F3` | scholars behind a fact, sorted by need |
| `GET /api/scenarios` · `POST /api/scenarios/{name}` | demo only: list and switch scenarios |

Every GET also accepts `?scenario=`, which keeps the demo working on stateless Lambda.

## Stack

Python 3.11, FastAPI, Mangum, the Anthropic SDK (`claude-haiku-5-5`), pytest · React 18, TypeScript (strict), Vite, Tailwind, Recharts, Vitest · AWS Lambda via SAM ([`template.yaml`](template.yaml)) and Vercel ([`frontend/vercel.json`](frontend/vercel.json)).

## Where this departs from the PRD

- **No `temperature: 0`.** Claude Haiku 5.5 rejects non-default sampling parameters. Instead, thinking is off, effort is low, the output follows a strict schema, and answers are cached per data version. The verifier catches any variation that matters.
- **A separate `/explanation` endpoint.** The summary returns at once with `explanation: null` when an LLM call is needed, and the page fetches the explanation next. The screen never waits on the model (S5: screen under 2 s, explanation under 4 s).
- **"Winning" with one yellow.** The PRD's rules overlap ("Winning: at most 1 yellow" and "Watch: any yellow"). Here, 1 yellow is still winning, shown as "One thing to watch", and 2+ yellows is watch.
- **Two added fact types**, chronic absence and weekday homework, so that "4 scholars missing school" and "Monday homework" can be named as top issues.
- **Layout.** The heatmap and the explanation sit side by side so everything fits at 1366×768.

## What I'd build next

- **Principal view.** The same facts model rolled up across classes: which classes are losing and on what.
- **Canvas integration.** An adapter that builds `ClassData` from the Canvas gradebook API in place of the generator. Rules, views and AI stay unchanged.
- Real Success Academy targets, standards and assessment cadence in `config.yaml` (PRD open questions).
- Move the API key to Secrets Manager and add a shared cost ledger (DynamoDB), so the daily cap is global rather than per container.
