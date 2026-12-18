# Changelog

What changed after each round of testing. The protocol is in [docs/USER_TEST.md](docs/USER_TEST.md).

## Round 0: design self-review (not a user test)

Done by the builder before showing anyone the screen, at 1366×768, across all 10 scenarios.
It doesn't count toward S1; it removes the obvious problems first so real testers find real ones.

| What looked confusing | Change |
|---|---|
| The heatmap and the explanation stacked vertically didn't fit at 768 px tall. | Put them side by side under the tiles. The screen fits without scrolling. |
| "WINNING in Math" (one yellow standard) reads as "only winning in Math". | When the class is winning, the banner shows the word alone and the line says "One thing to watch: …". |
| The Math tile showed **80% (target 80%)** next to an **Off track** chip and looked like a contradiction. The class average is on target, but one standard isn't. | The chip now says why: "1 standard off track". |
| Tile flags showed numbers without targets ("Fractions: 61%"). | Every flag now carries its target: "Fractions (4.NF.B.3): 61% (target 80%)". |
| The Attendance & Homework tile repeated "Attendance: 92%" as a flag right under the same big number. | Flags only show what the tile's numbers don't, such as "4 scholars missing 3+ days". |
| Problem tiles didn't stand out from on-track ones at a glance. | Off-track and watch tiles get a red or amber outline. |
| Long standard names were cut off in the heatmap ("Multiplicat…"). | Widened the label column. |

Open questions to test in Round 1:
- Do testers read "LOSING" as blaming the teacher? (PRD risk: red feels like blame.)
- Does "Watch" read as a status, or as an instruction?
- Do testers notice the "See scholars" drill-down without being told?

## Round 1: _not run yet_

| Tester (role) | Scenario | Q1 | Q2 | Q3 | Q4 | Confusion |
|---|---|---|---|---|---|---|

Changes made after Round 1:

## Round 2: _not run yet_

| Tester (role) | Scenario | Q1 | Q2 | Q3 | Q4 | Confusion |
|---|---|---|---|---|---|---|

Did Round 2 improve on Round 1?
