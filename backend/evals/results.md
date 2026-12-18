# Eval results

Run: 2026-12-18 15:51 · model `claude-haiku-5-5` · mode: live LLM

| Metric | Result | Target |
|---|---|---|
| Class status matches planted story | 10/10 | 10/10 |
| Top issue correct (shown explanation) | 10/10 | ≥ 9/10 |
| Top issue correct, AI-written only | 10/10 | — |
| Ungrounded numbers shown | 0 | 0 |
| Verifier pass on first try (LLM calls) | 9/10 | — |
| Fallback rate | 0/10 | — |
| Mean latency per explanation | 2112 ms (max 3433 ms) | < 4000 ms |
| Mean cost per explanation | $0.000380 | — |

## Per scenario

| Scenario | Source | Top issue | Attempts | Latency | Why | Next step |
|---|---|---|---|---|---|---|
| `fractions_slide` | ai | ✓ | 1 | 3205 ms | Fractions is the top issue: the class average on adding and subtracting fractions with like denominators fell 21 points over the last 2 weeks, to 61% (target 80%), and 28 scholars are below target. Math and reading overall are still on target. | Tomorrow, reteach adding and subtracting fractions with like denominators to the whole class, starting with a short visual model lesson before the math block. |
| `absence_cluster` | ai | ✓ | 1 | 1905 ms | Chronic absence is the top issue: scholars missing 3+ days have fallen to 58% attendance (target 95%), down 42 points since 2 weeks ago, with 4 scholars affected. Overall attendance also dipped to 92% (target 95%). | Tomorrow, call home for the 4 scholars missing 3+ days to check on the cause and agree on a plan to get them back in class. |
| `homework_mondays` | ai | ✓ | 1 | 1696 ms | Monday homework has fallen 19 points over the last 10 days, now at 54% against an 85% target, while homework on other days is at 93%. Everything else in the class is on target. | Tomorrow, Monday, check in with the scholars missing Monday homework and ask what gets in the way on that day, then set up a clear Monday checklist before they leave. |
| `all_green` | ai | ✓ | 1 | 1525 ms | Class 4B is on target across math, reading, attendance, and homework, with every measure above its goal over the last 10 days. Scores have dipped only slightly, with math at 86% (target 80%) and reading at 85% (target 80%). | No fix is needed, so keep the current plan and continue the existing math and reading lessons as they are. |
| `reading_inference` | ai | ✓ | 1 | 1891 ms | Inference from stories is the top issue: class mastery sits at 62% (target 80%) and fell 2 points over the last 2 weeks, with 28 scholars below target. Math and the other reading skills are on or above target. | Tomorrow, start reading block with a short guided lesson on drawing inferences from a story, using the 2 reading-class scholars' own text evidence to model the RL.4.1 skill for all 28 scholars below target. |
| `multiplication_watch` | ai | ✓ | 1 | 1853 ms | Multiplication with multi-digit whole numbers (4.NBT.B.5) fell 13 points over the last 10 days, from 86% to 73% (target 80%), and 22 scholars are below target. Everything else in Class 4B is on or above target. | Tomorrow, reteach multi-digit multiplication to the 22 scholars below target in a small group, using area models and step-by-step partial products. |
| `two_yellows` | ai | ✓ | 1 | 1755 ms | Measurement is the top issue: the class average is 70% (target 80%), and it has barely moved over the last 10 days, rising only 2 points. Math and reading otherwise hold at or above target. | Tomorrow, reteach the 4.MD.A.2 measurement word problems in a small group with the 25 scholars below target before the next quiz. |
| `homework_and_attendance_slip` | ai | ✓ | 2 | 3433 ms | Homework completion has dropped from 84% to 75% (target 85%) over the last 10 days, and 21 scholars are below target. Attendance also slipped from 98% to 92%. | Tomorrow, send a short homework reminder home and check in with the 21 scholars who are below target before the next assignment is due. |
| `fractions_and_absence` | ai | ✓ | 1 | 1572 ms | Fractions dropped from 82% to 62% (target 80%) over the last 2 weeks, with 26 scholars below target, while the rest of math and reading is on track. | Tomorrow, pull the 26 scholars below target on 4.NF.B.3 (adding and subtracting fractions with like denominators) into a small-group reteach block during math. |
| `mondays_and_word_problems` | ai | ✓ | 1 | 2282 ms | Monday homework completion fell 21 points over the last 10 days, dropping to 50% (target 85%) while other days stayed at 93%. Overall the class is still meeting most targets, and word problems at 72% (target 80%) need attention too. | Tomorrow, check Monday's homework assignment and deadline with the class, and reach out to the 25 scholars who are below target before Monday. |
