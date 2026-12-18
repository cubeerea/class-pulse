# Eval results

Run: 2026-12-18 15:43 · model `claude-haiku-5-5` · mode: live LLM

| Metric | Result | Target |
|---|---|---|
| Class status matches planted story | 10/10 | 10/10 |
| Top issue correct (shown explanation) | 10/10 | ≥ 9/10 |
| Top issue correct, AI-written only | 10/10 | — |
| Ungrounded numbers shown | 0 | 0 |
| Verifier pass on first try (LLM calls) | 9/10 | — |
| Fallback rate | 0/10 | — |
| Mean latency per explanation | 2152 ms (max 4131 ms) | < 4000 ms |
| Mean cost per explanation | $0.000369 | — |

## Per scenario

| Scenario | Source | Top issue | Attempts | Latency | Why | Next step |
|---|---|---|---|---|---|---|
| `fractions_slide` | ai | ✓ | 1 | 4131 ms | Fractions is the problem: adding and subtracting fractions with like denominators has fallen 21 points over the last 2 weeks, now at 61% against an 80% target, and 28 scholars are below target. Math and reading overall are still on track. | Tomorrow, reteach 4.NF.B.3 to the whole class with a short fraction-strips lesson before the regular math block, then check exit tickets on like-denominator addition and subtraction. |
| `absence_cluster` | ai | ✓ | 1 | 1826 ms | Chronic absence is the top issue: only 58% of scholars missed fewer than 3 days, below the 95% target, down 42 points from 100% over the last 2 weeks. Overall attendance also slipped from 98% to 92%. | Tomorrow, call home for the 4 scholars below the attendance line to check on the reasons they have been missing school and set a plan to get them back. |
| `homework_mondays` | ai | ✓ | 1 | 1589 ms | Monday homework completion has fallen 19 points over the last 2 weeks, now at 54% against an 85% target, while other days stay at 93%. Every other measure is on target. | Tomorrow, check Monday homework sign-in and contact the families of the 26 scholars who missed it, and ask whether Monday assignments need changing. |
| `all_green` | ai | ✓ | 1 | 1563 ms | Class 4B is on target across math, reading, attendance, and homework, with every measure at or above its goal. Scores have held steady over the last 2 weeks, with only small dips of 1 to 2 points. | No fix is needed, so keep the current plan and keep doing tomorrow's lessons as they are planned. |
| `reading_inference` | ai | ✓ | 1 | 1881 ms | Inference from stories is the top issue: 62% mastery (target 80%), down from 64% two weeks ago, with 28 scholars below target. Nonfiction inference is also stuck at 63%, so reading comprehension needs attention. | Tomorrow, open reading block with a whole-class inference lesson on literary text (RL.4.1), modeling how to use story clues to infer a character's feelings before scholars work in pairs. |
| `multiplication_watch` | ai | ✓ | 1 | 1909 ms | Multiplication is the one thing to watch: mastery fell 13 points over the last 2 weeks, from 86% to 73% (target 80%), and 22 scholars are below target. Everything else in Class 4B is on or above target. | Tomorrow, give a short multi-digit multiplication warm-up on 4.NBT.B.5 and regroup the 22 scholars below target into a small group for targeted practice. |
| `two_yellows` | ai | ✓ | 1 | 1744 ms | Measurement word problems (4.MD.A.2) are the top concern, with 70% of scholars meeting the 80% target and 25 scholars still below it. The number has barely moved over the last 2 weeks, rising only 2 points. | Tomorrow, pull the 25 scholars below target on 4.MD.A.2 into a small group during math and reteach solving measurement word problems with a worked example. |
| `homework_and_attendance_slip` | ai | ✓ | 1 | 2041 ms | Homework completion fell 9 points over the last 2 weeks, from 84% to 75%, now below the 85% target. Subject mastery in math and reading remains on target. | Tomorrow, check homework completion with the 21 scholars who are below target and set a short daily check-in routine to get the missing work turned in. |
| `fractions_and_absence` | ai | ✓ | 2 | 3091 ms | Fractions (adding and subtracting with like denominators) has dropped sharply, from 82% to 62% over the last 2 weeks, with 26 scholars now below the 80% target. Math overall is still on target at 81%. | Tomorrow, pull the 26 scholars below target for a small-group reteach on adding and subtracting fractions with like denominators, before the next fractions assessment. |
| `mondays_and_word_problems` | ai | ✓ | 1 | 1749 ms | Monday homework completion fell 21 points over the last 2 weeks, down to 50% (target 85%), while other days stayed at 93%. Overall the class is on track, with reading and math above target. | Tomorrow, check Monday homework with the 25 scholars who did not turn it in and ask whether the Monday assignment is clear and manageable. |
