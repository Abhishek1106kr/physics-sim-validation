"""Grade every reference and flawed answer and write the AI evaluation report. From the repo root:

    python scripts/run_ai_evaluation.py

Writes reports/ai_evaluation.json and reports/ai_evaluation.md. Every score is
produced by actually running the task's grader on the file (see ai_tasks/evaluate.py).
The "expected" column comes from the critiques; a mismatch is reported, not hidden.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ai_tasks"))

from evaluate import FLAWED, POINTS, REFERENCES, run_grader  # noqa: E402

from src.verification import reproducibility_metadata  # noqa: E402


def main() -> int:
    rows = []
    for task, cand in REFERENCES:
        rows.append((task, cand, "reference", set(), 10))
    for (task, cand), (fails, score) in sorted(FLAWED.items()):
        rows.append((task, cand, "flawed", fails, score))

    entries, mismatches = [], 0
    for task, cand, kind, exp_fail, exp_score in rows:
        r = run_grader(task, cand)
        match = r.failed == exp_fail and not r.errored and r.score == exp_score
        mismatches += not match
        entries.append({
            "task": task, "candidate": cand, "kind": kind,
            "score": r.score, "max_score": sum(POINTS[task].values()),
            "criteria": {c: ("ERROR" if c in r.errored else "FAIL" if c in r.failed else "PASS")
                         for c in POINTS[task]},
            "messages": r.messages,
            "expected_failures": sorted(exp_fail), "expected_score": exp_score,
            "matches_expectation": match,
        })
        print(f"{'ok ' if match else 'MISMATCH'} {task}/{cand}: {r.score}/10 fails {sorted(r.failed) or '-'}")

    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    data = {"title": "AI evaluation report", "mismatches": mismatches,
            "metadata": reproducibility_metadata(), "results": entries}
    (out / "ai_evaluation.json").write_text(json.dumps(data, indent=2) + "\n")

    md = ["# AI evaluation report", "",
          f"Graded {len(entries)} candidate files by running each task's `grader.py`. "
          f"**{len(entries) - mismatches}/{len(entries)}** results match the scores documented "
          "in the critiques.", "",
          f"- Generated (UTC): {data['metadata']['timestamp_utc']}, commit `{data['metadata']['git_commit']}`",
          "", "| Task | Candidate | Kind | Score | Criteria | Matches critique |", "|---|---|---|---|---|---|"]
    for e in entries:
        crit = " ".join(f"{c.upper()}:{s}" for c, s in e["criteria"].items())
        md.append(f"| {e['task']} | `{e['candidate']}` | {e['kind']} | {e['score']}/10 | {crit} | "
                  f"{'yes' if e['matches_expectation'] else '**NO**'} |")
    md += ["", "## Grader messages for failed criteria", ""]
    for e in entries:
        for c, msg in sorted(e["messages"].items()):
            md.append(f"- `{e['candidate']}` {c.upper()}: {msg}")
    (out / "ai_evaluation.md").write_text("\n".join(md) + "\n")
    print(f"Wrote reports/ai_evaluation.json and .md ({mismatches} mismatches)")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
