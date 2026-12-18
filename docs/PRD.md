# PRD: Class Pulse — "Is my class winning or losing?"

A one-screen dashboard that tells a teacher, in five seconds, whether their class is winning or losing, where, and why, plus one concrete next step.

Built as a work sample for the AI team role at Success Academy. Uses synthetic data only.

---

## 1. Why this exists

Teachers have data spread across gradebooks, quizzes, attendance and homework trackers. Finding out "how is my class doing, and what should I do about it?" means opening several tools and doing the math in their head, usually in the few minutes between classes.

Success Academy's AI team describes this exact brief: views that tell scholars, teachers and principals whether they are winning or losing, where, and why, understood by a busy teacher in five seconds.

**The bet:** one screen, with rules deciding the status and AI explaining it, beats a dashboard full of charts.

## 2. User

**Primary (and only) user for v1:** a classroom teacher with one class, for example 4th grade, about 28 scholars, teaching math and reading.

**When they use it:** at the start of the day, or in a 3–5 minute gap between periods. They want an answer, not an analysis session.

**The four questions the screen must answer, in this order:**
1. Is my class winning or losing right now?
2. Where? Which subject, which standard, which scholars?
3. Why? What changed, and since when?
4. What's the one thing I should do next?

**Out of scope for v1:** principals, network leaders, scholars and families. Their views come later and reuse the same data model.

## 3. Success criteria

The project is done when all of these are true:

| # | Criterion | How it's measured |
|---|---|---|
| S1 | A new viewer can answer questions 1–3 after 5 seconds of looking | 5-second test with at least 3 people, ideally one teacher (section 11) |
| S2 | Status colors are never decided by the LLM | Code review: status comes only from the rules module |
| S3 | Every number in an AI explanation exists in the computed facts | Automated verifier, 100% pass on the eval set |
| S4 | The AI names the correct top issue | At least 9 of 10 eval scenarios (section 10) |
| S5 | Screen loads in under 2 s; the explanation appears in under 4 s | Measured on the deployed demo |
| S6 | The page works with the LLM down | Kill the API key and confirm a template explanation appears |

## 4. Scope

**In scope (v1):**
- One teacher, one class, one screen.
- Synthetic data generator with planted, known patterns.
- Deterministic rules that compute status (green, yellow, red) and trends.
- AI-written "why" plus one next step, grounded in computed facts and verified.
- Drill-down from a red item to the scholars behind it, as a side panel on the same screen.
- A deployed live demo plus a README with a screenshot.

**Out of scope (v1):** login, real student data, principal or network views, chat, editing data, notifications, mobile-native app, LMS integration. Design the data layer so Canvas gradebook data could replace the generator later, but don't build the integration.

## 5. Data (synthetic only)

**Privacy rule:** no real student data, ever. Names are generated (for example with Faker) and clearly fake. This keeps the demo safe under FERPA and lets the repo be public.

### 5.1 Entities

```
Class      { id, name, grade, teacher_name, subjects: ["math", "reading"] }
Scholar    { id, class_id, first_name, last_initial }
Standard   { code, subject, description }          # e.g. "4.NF.B.3", "Add and subtract fractions"
Assessment { id, scholar_id, standard_code, date, score_pct }   # weekly quizzes
Attendance { scholar_id, date, status: present | absent | tardy }
Homework   { scholar_id, date, subject, completed: bool }
```

Standard codes follow Common Core style and are placeholders. Swap in the codes Success Academy actually uses if you learn them.

Store everything as JSON or SQLite generated at build time. No external database is needed.

### 5.2 Generator with planted stories

`generate_data.py --seed N --scenario NAME` produces about 10 weeks of data for 28 scholars. Each scenario plants specific patterns, which double as ground truth for evals:

| Scenario | Planted pattern | Expected top issue |
|---|---|---|
| `fractions_slide` | Math mastery on 4.NF.B.3 falls from 82% to 61% over the last 2 weeks; reading stays green | Math, fractions standard, last 2 weeks |
| `absence_cluster` | 4 scholars miss 3+ days in 2 weeks; their scores drop | Attendance of 4 named scholars |
| `homework_mondays` | Homework completion drops to 55% on Mondays only | Monday homework |
| `all_green` | Everything is on target | None. The screen must say "winning" and suggest no fix |
| `reading_inference` | Reading mastery on inference standards trails other reading standards by 20 points | Reading, inference standards |
| ... | Build 10 scenarios in total, including 2 with two competing issues | Defined per scenario in `scenarios.yaml` |

## 6. Rules: what "winning" means

All status logic lives in one Python module (`rules.py`), is deterministic, and is unit-tested. The LLM never decides a color.

**Per standard or metric:**
- **Green:** at or above target (default: mastery ≥ 80%, attendance ≥ 95%, homework ≥ 85%).
- **Yellow:** within 15 points below target, or down 10+ points over 2 weeks.
- **Red:** more than 15 points below target, or down 15+ points over 2 weeks.

**Class status:**
- **Winning:** no red, at most 1 yellow.
- **Watch:** any yellow, no red.
- **Losing:** any red.

**Top issue:** the red or yellow item with the largest (gap to target × number of scholars affected). Ties go to the more recent change.

Thresholds live in one config file so a teacher or PM could tune them. Document each default and why it was chosen.

**Output of the rules module:** a list of "facts," each with an ID, so the LLM can only cite facts that exist:

```json
{
  "class_status": "losing",
  "facts": [
    {"id": "F1", "type": "standard_mastery", "subject": "math", "standard": "4.NF.B.3",
     "value": 61, "target": 80, "change_2wk": -21, "scholars_below": 12, "status": "red"},
    {"id": "F2", "type": "subject_mastery", "subject": "reading", "value": 84, "target": 80,
     "change_2wk": 1, "status": "green"}
  ],
  "top_issue": "F1"
}
```

## 7. The screen

One screen, no scrolling at 1366×768. Built for a glance, not for exploration.

### 7.1 Layout (top to bottom)

1. **Verdict banner** (largest text on the page): status word plus one plain-English line.
   - Example: **LOSING in Math** — fractions mastery fell 21 points in 2 weeks.
   - Color plus icon plus word, never color alone, so it works for colorblind users.
2. **Three tiles:** Math, Reading, Attendance and Homework. Each shows a status, the current number against the target, and a 4-week sparkline.
3. **"Where" heatmap:** standards (rows) by the last 6 weeks (columns), colored by mastery. Red cells are clickable.
4. **"Why and what next" panel:** the AI explanation, at most 2 sentences of why and 1 next step. Each number links to the fact it came from (hover shows the source fact).
5. **Drill-down side panel** (opens on clicking a red cell or tile): the scholars behind it, sorted by need, with their score trend. It closes back to the same screen.

### 7.2 Copy rules
- Say "scholars," not "students."
- Short sentences, no jargon, no statistics terms in the UI.
- Every claim on screen must be traceable to a number the teacher can see.
- If everything is green, say so plainly and don't invent a problem.

### 7.3 Visual rules
- One accent color per status (green, amber, red) plus neutral grays. No decorative color.
- Big numbers, small labels.
- Show the target next to every number, so "61%" always appears as "61% (target 80%)".

## 8. The AI component

**Purpose:** turn the facts into a short "why" and one next step a teacher would actually do tomorrow.

**Pipeline:**
1. The rules module produces facts (section 6).
2. The LLM gets only the facts JSON plus instructions. It never sees raw records or names unless the drill-down needs them.
3. The output must be JSON:
   ```json
   {"why": "...", "next_step": "...", "cited_facts": ["F1", "F3"]}
   ```
4. **Verifier** (`verify.py`) rejects the output if:
   - any number in the text doesn't appear in a cited fact;
   - any cited fact ID doesn't exist;
   - it names a different top issue than the rules module;
   - it's over the length limit (2 sentences of why, 1 next step).
5. **On rejection, or if the API fails:** fall back to a template explanation built from the top fact, for example "Fractions (4.NF.B.3) fell from 82% to 61% in 2 weeks; 12 scholars are below target." The page never shows unverified AI text.

**Next-step guidance in the prompt:** specific and doable tomorrow, tied to the top issue, naming the scholars or standard when relevant. Examples: "Reteach adding fractions with unlike denominators to the 12 scholars below 70% in a small group tomorrow," or "Call home for the 4 scholars with 3+ absences this week." Never give generic advice ("keep monitoring").

**Model:** Anthropic API, a small fast model (Haiku class), temperature 0. Keep the API key server-side only. Cache the explanation per (class, data version) so reloads don't re-call the model.

**Cost guard:** a hard daily cap on LLM spend in code. When the cap is hit, use the template fallback.

## 9. Tech stack

Chosen to match what Success Academy's AI engineering team lists publicly: Python microservices, LLM APIs including Anthropic, and AWS or GCP. Their frontend framework isn't public, so React is chosen as the common default.

| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.11, FastAPI | Matches their Python microservices |
| Rules, verifier, generator | Plain Python modules, pytest | Deterministic, easy to test |
| LLM | Anthropic API (Haiku class) via the official Python SDK | Listed in their AI stack |
| Frontend | React 18, TypeScript, Vite, Tailwind, Recharts | Fast to build; common; my existing stack |
| Deploy | Backend on AWS Lambda (FastAPI with Mangum, deployed with AWS SAM); frontend on Vercel | AWS matches their cloud; Vercel is fastest for the UI |
| Data | JSON or SQLite generated at build time | No database to run |

### 9.1 API

```
GET  /api/classes/{class_id}/summary
     -> { class_status, facts[], top_issue, tiles[], heatmap[], explanation }

GET  /api/classes/{class_id}/drilldown?fact_id=F1
     -> { title, scholars: [{ name, current, trend[], target }] }

GET  /api/scenarios          # demo only: list scenarios
POST /api/scenarios/{name}   # demo only: switch the loaded scenario
```

The scenario switcher appears only in a small "Demo" menu, so a reviewer can flip between stories and see the screen change.

### 9.2 Repo layout

```
class-pulse/
  backend/
    app/main.py            # FastAPI routes
    app/rules.py           # status, trends, top issue -> facts
    app/explain.py         # LLM call + fallback
    app/verify.py          # grounding checks
    app/config.yaml        # thresholds and targets
    data/generate_data.py
    data/scenarios.yaml    # planted patterns + expected top issue
    tests/                 # pytest: rules, verify, evals
    evals/run_evals.py
  frontend/
    src/App.tsx
    src/components/{VerdictBanner,Tile,Heatmap,ExplainPanel,DrilldownPanel}.tsx
    src/api.ts
  template.yaml            # AWS SAM
  README.md
  CHANGELOG.md             # what changed after each user test
```

## 10. Evals and tests

**Unit tests (pytest):**
- `rules.py` flags each planted pattern with the right status and picks the right top issue in all 10 scenarios.
- `all_green` produces "winning" and no red or yellow.
- `verify.py` rejects outputs with a made-up number, a missing fact ID, the wrong top issue, or excess length.

**AI eval (`evals/run_evals.py`):** runs every scenario through the full pipeline and reports:
- top issue correct (target ≥ 9/10);
- ungrounded numbers (target 0);
- verifier pass rate on the first try;
- fallback rate;
- latency and cost per explanation.

Results are written to `evals/results.md`, and the README quotes the headline numbers.

**Frontend:** one smoke test that the page renders all five sections for each scenario.

## 11. User test: the 5-second test

1. Load a scenario the tester hasn't seen.
2. Show the screen for 5 seconds, then hide it.
3. Ask: Is the class winning or losing? Where's the problem? What would you do next?
4. Record the answers, and anything they say was confusing.
5. Run with at least 3 people (ideally one teacher), change the design, and repeat.

Log every round in `CHANGELOG.md`: what confused people, what changed, and whether the next round improved. This log is part of the work sample.

## 12. Build order (for Claude Code)

Work in phases. Finish each phase's acceptance check before starting the next.

**Phase 1 — Data and rules**
- Generator, `scenarios.yaml` with 10 scenarios, `rules.py`, `config.yaml`.
- **Done when:** pytest passes for every scenario's expected status and top issue.

**Phase 2 — AI explanation**
- `explain.py` with a strict JSON output, `verify.py`, template fallback, cost cap, caching.
- **Done when:** the eval script runs on all 10 scenarios and meets S3 and S4; the fallback works with no API key.

**Phase 3 — API**
- FastAPI routes from section 9.1.
- **Done when:** both endpoints return valid data for every scenario; the API key is never sent to the client.

**Phase 4 — Screen**
- The five sections from section 7, plus the demo scenario switcher.
- **Done when:** the screen fits 1366×768 without scrolling, statuses use color plus icon plus word, and the drill-down opens and closes on the same screen.

**Phase 5 — Deploy**
- Backend to AWS Lambda with SAM, frontend to Vercel, environment variables set.
- **Done when:** the live URL works for every scenario.

**Phase 6 — Test and iterate**
- Run the 5-second test, update the design, log it in `CHANGELOG.md`.
- **Done when:** at least 2 test rounds are logged and S1 is met.

**Phase 7 — Write-up**
- README: the problem in two sentences, a screenshot, the live link, how status is decided, how the AI is kept honest, eval results, user-test findings, and what I'd build next (principal view, Canvas integration).

## 13. Instructions for Claude Code

- Follow this PRD; don't add features outside section 4 without asking.
- Write the rules and verifier tests before the implementation.
- The LLM must never decide status or invent numbers; keep that boundary in code, not just in the prompt.
- Keep functions small and typed (Python type hints, strict TypeScript).
- Ask before adding a new dependency.
- After each phase, summarize what was built, what was tested, and anything that deviates from the PRD.

## 14. Risks

| Risk | Mitigation |
|---|---|
| A red label on a class feels like blame | Pair every red with a specific, doable next step; test the wording with a teacher |
| AI invents a cause | Facts-only input, verifier, template fallback |
| Thresholds don't match how the school defines "good" | All thresholds in one config file, documented, easy to change |
| Too much on one screen | The 5-second test decides; cut anything that doesn't help answer the four questions |
| Synthetic data looks unrealistic | Base distributions on plausible classroom ranges; say plainly in the README that it's synthetic |

## 15. Open questions (answer as you learn more)

- What targets does Success Academy actually use for mastery, attendance and homework?
- Which standards and assessment cadence do their classes use?
- Do teachers want the next step addressed to the whole class, small groups, or individual scholars?
- What does a principal need to see first, for the v2 view?
