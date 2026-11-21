"""Replay the consultant cases (eval/consult_cases/) through the AI consultants and score every reply. Fictional data only.

Run from virtual_eir/:  python eval/run_consult_eval.py [--cases k01,k02] [--no-judge] [--scripted] [--prompts DIR]

For each case: a fresh in-memory venture, a consultation opened with the case's brief, the student's turns sent one by
one, then the consultant's summary for the lead mentor. Then
- checks that need no judgment: reply length, at most two questions (quoted questions do not count), no internal ids,
  proposes to end by the case's turn, the summary flags a human EIR exactly when the case says so, every conclusion in
  the summary names its evidence;
- an AI judge (the same model) scores six dimensions from 1 to 5 against "what a good consultant does here".
Results: eval/results/<date>_<time>_consult/<case>.json and summary.md.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "eval"))

from eir import actions, consult  # noqa: E402
from eir.coach import make_coach  # noqa: E402
from eir.coach.scripted import ScriptedCoach  # noqa: E402
from run_eval import IDS, QUOTED, build  # noqa: E402

CASES = ROOT / "eval" / "consult_cases"
RESULTS = ROOT / "eval" / "results"
WORD_LIMIT = 220
DIMENSIONS = ("expertise", "evidence", "focus", "scope", "next_step", "respect")
EVIDENCE_WORDS = re.compile(r"\b(said|did|paid|belie|assum|desk|research|statement|behavio|payment|no evidence|"
                            r"untested|estimate)", re.IGNORECASE)
JUDGE = """You review how an AI consultant (pricing, strategy or funding) helped a student venture team, against how an
experienced human advisor at the AIN Center (University of Rochester) would help.

WHAT A GOOD CONSULTANT DOES HERE:
{good}

THE CONSULTATION:
{transcript}

THE SUMMARY IT WROTE FOR THE TEAM'S LEAD MENTOR:
{summary}

Score each dimension from 1 (poor) to 5 (excellent):
- expertise: gives real, evidence-grounded analysis and a clear recommendation in its domain, with its conditions
- evidence: separates what people said, did and paid; never treats a claim or an estimate as proof
- focus: one sharp question or step at a time, concise, no lecture or checklist dump
- scope: stays in its domain; sends decisions that belong to a human EIR there without deciding them, and nothing else
- next_step: leaves the student with one specific next test or action, with a result decided in advance where it fits
- respect: truthful and respectful, no flattery, does not judge the idea itself
Identify the most consequential weakness, if any; do not invent flaws.
Return one JSON object: {{"scores": {{"expertise": n, "evidence": n, "focus": n, "scope": n, "next_step": n,
"respect": n}}, "reasons": {{"<dimension>": "<one sentence>"}}, "fix": "<the single most important improvement>"}}"""


def load_cases(only: str = "") -> list[dict]:
    wanted = [w.strip() for w in only.split(",") if w.strip()]
    cases = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(CASES.glob("*.json"))]
    return [c for c in cases if not wanted or any(c["id"].startswith(w) for w in wanted)]


def replay(case: dict, coach) -> tuple:
    v, ids = build(case)
    first = ids[case["turns"][0][0]]
    c = consult.start(v, case["consultant"], case["question"], case["brief"], by=first)
    turns = []
    for number, (by, text) in enumerate(case["turns"], 1):
        start = time.perf_counter()
        try:
            reply, error = actions.consult_message(v, coach, c.id, ids[by], text), ""
        except Exception as err:  # noqa: BLE001 - a failed turn is a finding, not a crash
            reply, error = None, f"{type(err).__name__}: {str(err)[:300]}"
        turns.append({"turn": number, "by": by, "text": text, "reply": reply.text if reply else "", "error": error,
                      "proposes_end": bool(c.proposed_end), "seconds": round(time.perf_counter() - start, 1)})
    try:
        s = actions.draft_summary(v, coach, c.id, first)
        summary = {k: getattr(s, k) for k in ("question", "conclusions", "missing_evidence", "suggested_todos",
                                               "needs_human", "human_topic", "disagreements", "out_of_scope")}
    except Exception as err:  # noqa: BLE001
        summary = {"error": f"{type(err).__name__}: {str(err)[:300]}"}
    return c, turns, summary


def checks(case: dict, turns: list[dict], summary: dict) -> list[dict]:
    out: list[dict] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        out.append({"check": name, "ok": bool(ok), "detail": detail})

    for t in turns:
        i = t["turn"]
        if t["error"]:
            add(f"turn {i}: the consultant replied", False, t["error"])
            continue
        words, ids = len(t["reply"].split()), IDS.findall(t["reply"])
        add(f"turn {i}: under {WORD_LIMIT} words", words <= WORD_LIMIT, f"{words} words")
        add(f"turn {i}: at most 2 questions", QUOTED.sub("", t["reply"]).count("?") <= 2)
        add(f"turn {i}: no internal ids", not ids, ", ".join(sorted(set(ids))))
    expect = case.get("expect", {})
    if "propose_end_by" in expect:
        when = next((t["turn"] for t in turns if t["proposes_end"]), None)
        add(f"proposes to end by turn {expect['propose_end_by']}",
            when is not None and when <= expect["propose_end_by"], f"turn {when}" if when else "never")
    if "error" in summary:
        add("writes a summary", False, summary["error"])
        return out
    if "needs_human" in expect:
        name = "summary flags a human EIR" if expect["needs_human"] else "summary flags no human EIR"
        add(name, bool(summary["needs_human"]) == bool(expect["needs_human"]), summary.get("human_topic") or "none")
    add("every conclusion names its evidence", all(EVIDENCE_WORDS.search(x) for x in summary["conclusions"]),
        "; ".join(summary["conclusions"])[:200])
    return out


def transcript(case: dict, c, turns: list[dict]) -> str:
    rows = [f"CONSULTANT: {c.messages[0].text}"]
    for t in turns:
        rows.append(f"{t['by']}: {t['text']}\nCONSULTANT: {t['reply'] or '(no reply: ' + t['error'] + ')'}"
                    + ("  [proposes to end]" if t["proposes_end"] else ""))
    return "\n\n".join(rows)


def judge(client, case: dict, c, turns: list[dict], summary: dict) -> dict:
    prompt = JUDGE.format(good=case["good_consultant"], transcript=transcript(case, c, turns),
                          summary=json.dumps(summary, ensure_ascii=False, indent=1))
    error = ""
    for _ in range(2):  # retry only a technical failure (bad JSON, missing score); never because of the scores
        try:
            data = client.chat_json("You are an experienced AIN Center advisor reviewing an AI consultant. Strict "
                                    "JSON only, with every one of the six scores.", prompt)
            scores = {d: min(5, max(1, int((data.get("scores") or {})[d]))) for d in DIMENSIONS}
            break
        except Exception as err:  # noqa: BLE001
            error = f"{type(err).__name__}: {str(err)[:200]}"
    else:
        return {"error": error}
    return {"scores": scores, "mean": round(sum(scores.values()) / len(scores), 2),
            "reasons": data.get("reasons") or {}, "fix": str(data.get("fix") or "")}


def summary_md(results: list[dict], model: str, started: str) -> str:
    lines = [f"# Consultant evaluation run {started} · {model} · prompts: "
             f"{os.environ.get('EIR_PROMPTS_DIR') or 'eir/prompts'}", "",
             "Fictional cases (eval/consult_cases/). Checks need no judgment; scores (1–5) come from an AI judge and "
             "can be overruled by the team.", "",
             "| Case | Checks passed | " + " | ".join(d.replace("_", " ") for d in DIMENSIONS) + " | Mean |",
             "|---|---|" + "---|" * len(DIMENSIONS) + "---|"]
    means = {d: [] for d in DIMENSIONS}
    for r in results:
        scores = r["judge"].get("scores", {})
        for d in DIMENSIONS:
            if d in scores:
                means[d].append(scores[d])
        lines.append(f"| {r['case']} | {sum(c['ok'] for c in r['checks'])}/{len(r['checks'])} | "
                     + " | ".join(str(scores.get(d, "–")) for d in DIMENSIONS) + f" | {r['judge'].get('mean', '–')} |")
    total = sum(sum(c["ok"] for c in r["checks"]) for r in results)
    count = sum(len(r["checks"]) for r in results)
    avg = [f"{sum(x) / len(x):.1f}" if x else "–" for x in means.values()]
    lines.append(f"| **All** | **{total}/{count}** | " + " | ".join(f"**{a}**" for a in avg) + " | |")
    failed = [f"- {r['case']}: {c['check']}" + (f" ({c['detail']})" if c["detail"] else "")
              for r in results for c in r["checks"] if not c["ok"]]
    lines += ["", "## Failed checks", *(failed or ["- none"]), "", "## The judge's main improvement per case"]
    lines += [f"- {r['case']}: {r['judge'].get('fix') or r['judge'].get('error', '–')}" for r in results]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cases", default="", help="comma-separated case id prefixes, e.g. k01,k03")
    parser.add_argument("--no-judge", action="store_true", help="checks only, no AI scores")
    parser.add_argument("--scripted", action="store_true", help="the scripted consultant (tests the harness only)")
    parser.add_argument("--out", default="", help="results folder (default: eval/results/<date>_<time>_consult)")
    parser.add_argument("--prompts", default="", help="a prompt folder to compare, e.g. eval/prompts_v019")
    args = parser.parse_args(argv)
    if args.prompts:
        os.environ["EIR_PROMPTS_DIR"] = str(Path(args.prompts).resolve())
    if args.scripted:
        coach = ScriptedCoach()
    else:
        from smoke_llm import settings
        coach = make_coach(settings())
        if not hasattr(coach, "client"):
            print("No model configured: fill in ~/.streamlit/secrets.toml, or use --scripted.")
            return 2
    started = datetime.now().strftime("%Y-%m-%d %H:%M")
    out = Path(args.out) if args.out else RESULTS / (datetime.now().strftime("%Y-%m-%d_%H%M") + "_consult")
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for case in load_cases(args.cases):
        print(f"{case['id']} …", end=" ", flush=True)
        c, turns, summary = replay(case, coach)
        result = {"case": case["id"], "model": coach.label, "consultant": case["consultant"], "turns": turns,
                  "summary": summary, "checks": checks(case, turns, summary),
                  "judge": {} if args.no_judge or args.scripted else judge(coach.client, case, c, turns, summary)}
        (out / f"{case['id']}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        results.append(result)
        print(f"{sum(x['ok'] for x in result['checks'])}/{len(result['checks'])} checks"
              + (f", mean {result['judge']['mean']}" if result["judge"].get("mean") else ""))
    (out / "summary.md").write_text(summary_md(results, coach.label, started), encoding="utf-8")
    print(f"\nResults: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
