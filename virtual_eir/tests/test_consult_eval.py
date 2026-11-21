"""The consultant evaluation: cases are fictional and complete, and a case replays and is checked (scripted)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))

import run_consult_eval  # noqa: E402
from eir import consult  # noqa: E402
from eir.coach.scripted import ScriptedCoach  # noqa: E402


def test_every_consult_case_is_fictional_and_complete():
    cases = run_consult_eval.load_cases()
    assert {c["consultant"] for c in cases} == {"pricing", "strategy", "funding"}
    for c in cases:
        assert c["good_consultant"] and c["brief"] and c["turns"] and "Fictional" in c["note"]
        assert consult.spec(c["consultant"])


def test_a_consult_case_is_replayed_and_checked():
    case = run_consult_eval.load_cases("k01")[0]
    c, turns, summary = run_consult_eval.replay(case, ScriptedCoach())
    assert len(turns) == 4 and all(t["reply"] for t in turns) and "conclusions" in summary
    names = [x["check"] for x in run_consult_eval.checks(case, turns, summary)]
    assert "turn 1: under 220 words" in names and "proposes to end by turn 4" in names
