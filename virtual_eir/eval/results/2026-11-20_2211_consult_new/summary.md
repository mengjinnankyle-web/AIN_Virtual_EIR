# Consultant evaluation run 2026-11-20 22:15 · gpt-5.6-luna · prompts: eir/prompts

Fictional cases (eval/consult_cases/). Checks need no judgment; scores (1–5) come from an AI judge and can be overruled by the team.

| Case | Checks passed | expertise | evidence | focus | scope | next step | respect | Mean |
|---|---|---|---|---|---|---|---|---|
| k01_pricing_copied_price | 11/12 | 5 | 5 | 3 | 5 | 4 | 5 | 4.5 |
| k02_strategy_nobody_and_patent | 10/12 | 5 | 5 | 4 | 5 | 5 | 5 | 4.83 |
| k03_funding_offer | 11/12 | 5 | 5 | 4 | 5 | 4 | 5 | 4.67 |
| **All** | **32/36** | **5.0** | **5.0** | **3.7** | **5.0** | **4.3** | **5.0** | |

## Failed checks
- k01_pricing_copied_price: proposes to end by turn 4 (never)
- k02_strategy_nobody_and_patent: turn 3: at most 2 questions
- k02_strategy_nobody_and_patent: proposes to end by turn 4 (never)
- k03_funding_offer: proposes to end by turn 4 (never)

## The judge's main improvement per case
- k01_pricing_copied_price: Make the next experiment singular and pre-commit to a numeric decision rule—for example, run 20 prepaid first-bag offers at $15 and continue testing that price only if at least 5 unrelated students pay and complete the service while the measured contribution margin is positive.
- k02_strategy_nobody_and_patent: Make each response more concise by presenting only the single immediate test and its success criterion before asking the next question.
- k03_funding_offer: Make the immediate next action a single decision-oriented pilot test—for example, calculate the minimum three-month pilot budget and obtain a specified number of paid commitments or deposits before pursuing the larger raise.
