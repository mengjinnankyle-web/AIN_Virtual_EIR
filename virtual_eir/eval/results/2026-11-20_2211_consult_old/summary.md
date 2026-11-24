# Consultant evaluation run 2026-11-20 22:30 · gpt-5.6-luna · prompts: /Users/debbie0421/Documents/GitHub/AIN_Virtual_EIR/virtual_eir/eval/prompts_v019

Fictional cases (eval/consult_cases/). Checks need no judgment; scores (1–5) come from an AI judge and can be overruled by the team.

| Case | Checks passed | expertise | evidence | focus | scope | next step | respect | Mean |
|---|---|---|---|---|---|---|---|---|
| k01_pricing_copied_price | 11/12 | 5 | 5 | 2 | 5 | 3 | 5 | 4.17 |
| k02_strategy_nobody_and_patent | 9/12 | 5 | 5 | 4 | 5 | 5 | 5 | 4.83 |
| k03_funding_offer | 9/12 | 5 | 5 | 3 | 5 | 4 | 5 | 4.5 |
| **All** | **29/36** | **5.0** | **5.0** | **3.0** | **5.0** | **4.0** | **5.0** | |

## Failed checks
- k01_pricing_copied_price: turn 1: at most 2 questions
- k02_strategy_nobody_and_patent: turn 3: at most 2 questions
- k02_strategy_nobody_and_patent: proposes to end by turn 4 (never)
- k02_strategy_nobody_and_patent: every conclusion names its evidence (The claim that nobody else solves this is currently level-1 evidence: said by Leo, who identified Quizlet as different but provided no user or market evidence.; Potential substitutes include Quizlet’s)
- k03_funding_offer: turn 2: at most 2 questions
- k03_funding_offer: proposes to end by turn 4 (never)
- k03_funding_offer: every conclusion names its evidence (Zoe said GreenCart wants to raise $500,000 from angels next month to hire two engineers. (said); The consultation established that hiring two engineers is an input rather than a defined fundable miles)

## The judge's main improvement per case
- k01_pricing_copied_price: Make the next response a single, concise test plan with a predetermined success rule—for example, offer 20 students a prepaid first bag at $15 and continue testing only if at least 8 pay and the realized contribution margin is positive.
- k02_strategy_nobody_and_patent: Make the next experiment more operational by defining the exact task, comparison alternatives, success threshold, and decision rule before asking the student to run it.
- k03_funding_offer: Prioritize one immediate next action—ask one target customer for a paid pilot or written commitment by a specified date—and define the result that would determine whether GreenCart proceeds to fundraising preparation.
