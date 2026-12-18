# The 5-second test (PRD section 11)

Goal (S1): a new viewer answers questions 1–3 after looking for 5 seconds.

## Setup (2 minutes)

1. Run the app (`make dev` in `backend/`, `npm run dev` in `frontend/`) or open the live URL.
2. Browser window at 1366×768 or larger. Close the Demo menu.
3. Pick a scenario the tester hasn't seen. Rotate them so each round covers different stories:
   - Round A: `fractions_slide`, `absence_cluster`, `all_green`
   - Round B: `homework_mondays`, `two_yellows`, `multiplication_watch`
4. Have a timer and the recording sheet below ready.

## Script (per tester, per scenario)

1. "I'll show you a screen for 5 seconds, then hide it. Just look."
2. Show the screen for 5 seconds. Hide it (switch tabs or close the lid).
3. Ask, in order, and write the answers down word for word:
   - Q1 "Is the class winning or losing?"
   - Q2 "Where is the problem? Subject, standard, or which scholars?"
   - Q3 "Why? What changed?"
   - Q4 "What would you do next?"
4. Show the screen again: "Was anything confusing or hard to read?"

Score each answer ✓ (matches the planted story), ~ (partly), ✗ (wrong or "don't know").
S1 is met when, across at least 3 testers (ideally one a teacher), Q1–Q3 are ✓ for most tests
and no question is ✗ for more than one tester.

## Recording sheet

| Round | Tester (role, no names) | Scenario | Q1 | Q2 | Q3 | Q4 | What confused them |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

Copy findings into `CHANGELOG.md`: what confused people, what changed, and whether the next round improved.
