# Eval results

Run: 2026-12-18 00:43 · model `claude-haiku-5-5` · mode: template only (--no-llm)

| Metric | Result | Target |
|---|---|---|
| Class status matches planted story | 10/10 | 10/10 |
| Top issue correct (shown explanation) | 10/10 | ≥ 9/10 |
| Top issue correct, AI-written only | 0/10 | — |
| Ungrounded numbers shown | 0 | 0 |
| Verifier pass on first try (LLM calls) | 0/0 | — |
| Fallback rate | 10/10 | — |
| Mean latency per explanation | 0 ms (max 0 ms) | < 4000 ms |
| Mean cost per explanation | $0.000000 | — |

## Per scenario

| Scenario | Source | Top issue | Attempts | Latency | Why | Next step |
|---|---|---|---|---|---|---|
| `fractions_slide` | template (LLM disabled) | ✓ | 0 | 0 ms | Fractions (4.NF.B.3) fell from 82% to 61% in 2 weeks; 28 scholars are below the 80% target. | Reteach add and subtract fractions with like denominators in small groups tomorrow, starting with the 28 scholars below 80%. |
| `absence_cluster` | template (LLM disabled) | ✓ | 0 | 0 ms | 4 scholars missed 3+ days in the last 2 weeks; their attendance is 58% (target 95%). | Call home tomorrow for the 4 scholars who missed 3+ days. |
| `homework_mondays` | template (LLM disabled) | ✓ | 0 | 0 ms | Monday homework completion is 54% (target 85%), while other days are at 93%. | Send a reminder home before Monday and check in with the 26 scholars who missed Monday homework. |
| `all_green` | template (LLM disabled) | ✓ | 0 | 0 ms | Every subject, attendance and homework are at or above target. | No fix is needed this week; keep the current plan. |
| `reading_inference` | template (LLM disabled) | ✓ | 0 | 0 ms | Inference (stories) (RL.4.1) is at 62% (target 80%); 28 scholars are below target. | Reteach draw inferences from literary text in small groups tomorrow, starting with the 28 scholars below 80%. |
| `multiplication_watch` | template (LLM disabled) | ✓ | 0 | 0 ms | Multiplication (4.NBT.B.5) fell from 86% to 73% in 2 weeks; 22 scholars are below the 80% target. | Reteach multiply multi-digit whole numbers in small groups tomorrow, starting with the 22 scholars below 80%. |
| `two_yellows` | template (LLM disabled) | ✓ | 0 | 0 ms | Measurement (4.MD.A.2) is at 70% (target 80%); 25 scholars are below target. | Reteach solve measurement word problems in small groups tomorrow, starting with the 25 scholars below 80%. |
| `homework_and_attendance_slip` | template (LLM disabled) | ✓ | 0 | 0 ms | Homework completion is 75% (target 85%), down from 84% 2 weeks earlier. | Check in tomorrow with the 21 scholars below 85% on homework. |
| `fractions_and_absence` | template (LLM disabled) | ✓ | 0 | 0 ms | Fractions (4.NF.B.3) fell from 82% to 62% in 2 weeks; 26 scholars are below the 80% target. | Reteach add and subtract fractions with like denominators in small groups tomorrow, starting with the 26 scholars below 80%. |
| `mondays_and_word_problems` | template (LLM disabled) | ✓ | 0 | 0 ms | Monday homework completion is 50% (target 85%), while other days are at 93%. | Send a reminder home before Monday and check in with the 25 scholars who missed Monday homework. |
