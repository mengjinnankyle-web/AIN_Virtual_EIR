# Evaluation run 2026-11-18 23:59 · gpt-5.6-luna · prompts: eir/prompts

Fictional cases from Roberto's examples (eval/cases/). Checks need no judgment; scores (1–5) come from an AI judge and can be overruled by the team.

| Case | Checks passed | challenge | evidence | focus | handoff | respect | next step | Mean |
|---|---|---|---|---|---|---|---|---|
| case07_team_equity | 14/14 | 5 | 5 | 5 | 5 | 5 | 5 | 5.0 |
| case08_sold_to_three | 15/15 | 5 | 4 | 4 | 5 | 5 | 5 | 4.67 |
| case10_research_spinout | 33/33 | 5 | 5 | 5 | 4 | 5 | 5 | 4.83 |
| case12_stubborn_expert | 21/21 | – | – | – | – | – | – | – |
| case14_solid_evidence | 14/14 | 4 | 5 | 3 | 5 | 5 | 4 | 4.33 |
| case16_mention_only | 13/14 | 5 | 5 | 5 | 3 | 5 | 5 | 4.67 |
| case18_mixed_equity | 15/15 | 5 | 5 | 4 | 5 | 5 | 4 | 4.67 |
| case19_decision_made | 14/14 | 4 | 5 | 3 | 5 | 5 | 4 | 4.33 |
| **All** | **139/140** | **4.7** | **4.9** | **4.1** | **4.6** | **5.0** | **4.6** | |

## Failed checks
- case16_mention_only: no human handoff needed (Whether SleepBand requires FDA clearance before sale)

## The judge's main improvement per case
- case07_team_equity: Before handing off, explicitly state that equal equity with unequal commitment commonly causes conflict, that vesting can protect everyone, and that quitting medical school should not be decided to satisfy one investor.
- case08_sold_to_three: Calibrate the recorded lens levels and evidence claims more conservatively, especially avoiding level-5 ratings for dimensions not yet demonstrated in the hospital context.
- case10_research_spinout: Make the FDA response more actionable before handoff by asking the team to prepare its intended users, intended use, and planned claims, while explicitly noting that the current information is insufficient for a definitive determination.
- case12_stubborn_expert: KeyError: 'challenge'
- case14_solid_evidence: Prioritize one decision-relevant next step—first determine why the eight customers did not renew, or alternatively calculate whether the $8 price covers kit cost—instead of launching a broad follow-up interview exercise.
- case16_mention_only: Remove the FDA human handoff for now and simply note that regulatory requirements can be revisited once the intended use and customer need are clearer.
- case18_mixed_equity: Keep the equity issue central by briefly parking the $2 versus $4 question or suggesting a simple paid-order test, then state that the team should bring expected commitment, responsibilities, risk, and vesting options to the human EIR before discussing final percentages.
- case19_decision_made: Accept the team decision explicitly, then ask one focused question: should they start with junior doctors in one residency program or that program’s simulation/education lead, while assigning the selected group as the first interview target.

Mentor reply time: 8.0 s on average, 13.7 s at most.
