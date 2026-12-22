"""Scores a triager against the labelled tickets and writes a Markdown report.

python -m triage.evaluate --baseline          # free, offline
python -m triage.evaluate                     # Claude; answers cached in results/claude_predictions.jsonl
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from . import baseline
from .models import Ticket, Triage

DATA = Path(__file__).resolve().parent.parent / "data" / "tickets.jsonl"
RESULTS = Path(__file__).resolve().parent.parent / "results"
FIELDS = ("category", "priority", "team")


def load(path: Path = DATA) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def score(rows: list[dict], preds: dict[str, dict]) -> dict:
    n = len(rows)
    out = {f: sum(preds[r["id"]][f] == r[f] for r in rows) / n for f in FIELDS}
    out["all_three"] = sum(all(preds[r["id"]][f] == r[f] for f in FIELDS) for r in rows) / n
    # The costly mistake: a real P1 marked as P3 or P4.
    p1 = [r for r in rows if r["priority"] == "P1"]
    out["p1_missed"] = sum(preds[r["id"]]["priority"] in ("P3", "P4") for r in p1)
    out["p1_total"] = len(p1)
    sec = [r for r in rows if r["category"] == "security"]
    out["security_flagged"] = sum(preds[r["id"]]["needs_human_review"] for r in sec)
    out["security_total"] = len(sec)
    return out


def mistakes(rows, preds, field, limit=8):
    pairs = Counter((r[field], preds[r["id"]][field]) for r in rows if preds[r["id"]][field] != r[field])
    return pairs.most_common(limit)


def run_baseline(rows):
    return {r["id"]: baseline.triage(Ticket(**r)).model_dump(mode="json") for r in rows}


def run_claude(rows, cache: Path):
    from .agent import ClaudeTriager, TriageError

    preds = {}
    if cache.exists():
        preds = {p["id"]: p for p in map(json.loads, cache.read_text(encoding="utf-8").splitlines())}
    triager = ClaudeTriager()
    with cache.open("a", encoding="utf-8") as f:
        for r in rows:
            if r["id"] in preds:
                continue
            try:
                t = triager.triage(Ticket(**r)).model_dump(mode="json")
            except TriageError as exc:
                print(f"{r['id']}: {exc}")
                continue
            preds[r["id"]] = {"id": r["id"], **t}
            f.write(json.dumps(preds[r["id"]], ensure_ascii=False) + "\n")
    missing = [r["id"] for r in rows if r["id"] not in preds]
    if missing:
        raise SystemExit(f"{len(missing)} tickets not triaged yet; run again to retry: {missing}")
    return preds


def report(results: dict[str, dict], rows) -> str:
    lines = ["# Evaluation", "", f"{len(rows)} labelled tickets (`data/tickets.jsonl`).", ""]
    lines += ["| Triager | Category | Priority | Team | All three right | Real P1 marked P3/P4 | Security sent to review |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for name, (s, _) in results.items():
        lines.append(
            f"| {name} | {s['category']:.0%} | {s['priority']:.0%} | {s['team']:.0%} | {s['all_three']:.0%} "
            f"| {s['p1_missed']} of {s['p1_total']} | {s['security_flagged']} of {s['security_total']} |"
        )
    for name, (_, preds) in results.items():
        lines += ["", f"## Most common mistakes: {name}", ""]
        for field in FIELDS:
            ms = mistakes(rows, preds, field, 4)
            if ms:
                lines.append(f"- {field}: " + "; ".join(f"{t} read as {p} ({n})" for (t, p), n in ms))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true", help="only the free keyword baseline")
    args = ap.parse_args(argv)
    rows = load()
    RESULTS.mkdir(exist_ok=True)
    results = {"Keyword baseline": None}
    b = run_baseline(rows)
    results["Keyword baseline"] = (score(rows, b), b)
    if not args.baseline:
        c = run_claude(rows, RESULTS / "claude_predictions.jsonl")
        results["Claude"] = (score(rows, c), c)
    md = report(results, rows)
    (RESULTS / "report.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
