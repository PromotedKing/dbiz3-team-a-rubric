"""Scores of the pilot satisfaction survey (docs/build/pilot-survey.md §3; D-113, proposed).

    uv run tools/survey_score.py answers.csv            # Markdown on standard output
    uv run tools/survey_score.py answers.csv --json

The CSV has one row per answered form and one column per item code (M1 … M16 for mothers, S0a … S13 for staff; a file
holds one group). Rated items take 1–5, 0 = not used (left out). The free-text items are not read: they are for the team to
read by hand. Keep the CSV out of the repository (AGENTS.md rule 3); only the totals go into the build log."""
import csv
import json
import statistics
import sys
from pathlib import Path

GROUPS = {
    "M": {"rated": [f"M{i}" for i in range(1, 12)], "expect": "M12", "continue": ["M13", "M14"], "minutes": None},
    "S": {"rated": [f"S{i}" for i in range(1, 10)], "expect": "S10", "continue": ["S11"], "minutes": "S12"},
}
MIN_ANSWERS = 5


def _num(value: str) -> float | None:
    try:
        return float(str(value).strip().rstrip("%").replace(",", "."))
    except ValueError:
        return None


def _rated(rows: list[dict], code: str) -> list[float]:
    return [v for v in (_num(r.get(code, "")) for r in rows) if v is not None and 1 <= v <= 5]


def satisfied(values: list[float]) -> float | None:
    """Share of 4 and 5 among the answers 1–5, in %."""
    return round(sum(1 for v in values if v >= 4) * 100 / len(values), 1) if values else None


def score(rows: list[dict]) -> dict:
    group = "M" if any(k.startswith("M") for k in (rows[0] if rows else {})) else "S"
    g = GROUPS[group]
    out = {"group": group, "answers": len(rows)}
    if len(rows) < MIN_ANSWERS:
        out["note"] = f"fewer than {MIN_ANSWERS} answers: scores not shown"
        return out
    items = {c: {"satisfied_pct": satisfied(v), "mean": round(statistics.mean(v), 2) if v else None, "n": len(v)}
             for c in g["rated"] for v in [_rated(rows, c)]}
    every = [x for c in g["rated"] for x in _rated(rows, c)]
    expect = [v for v in (_num(r.get(g["expect"], "")) for r in rows) if v is not None and 0 <= v <= 100]
    out.update({
        "items": items,
        "overall_satisfied_pct": satisfied(every),
        "met_expectations_pct": round(statistics.mean(expect), 1) if expect else None,
        "continue_pct": {c: satisfied(_rated(rows, c)) for c in g["continue"]},
        "below_60": [c for c, i in items.items() if i["satisfied_pct"] is not None and i["satisfied_pct"] < 60],
    })
    if g["minutes"]:
        minutes = [v for v in (_num(r.get(g["minutes"], "")) for r in rows) if v is not None and v >= 0]
        out["minutes_per_case_median"] = statistics.median(minutes) if minutes else None
    return out


def markdown(s: dict) -> str:
    who = "Mothers" if s["group"] == "M" else "Clinical staff"
    if "note" in s:
        return f"**{who}**: {s['answers']} answers — {s['note']}."
    lines = [f"**{who}**: {s['answers']} answers · overall satisfied {s['overall_satisfied_pct']}% · "
             f"met expectations {s['met_expectations_pct']}% · " + " · ".join(f"{c} {p}%" for c, p in s["continue_pct"].items()),
             "", "| Item | Satisfied (4–5) | Mean | Answers |", "|---|---|---|---|"]
    lines += [f"| {c} | {i['satisfied_pct']}% | {i['mean']} | {i['n']} |" for c, i in s["items"].items()]
    if s.get("minutes_per_case_median") is not None:
        lines.append(f"\nMedian minutes per case: {s['minutes_per_case_median']}")
    if s["below_60"]:
        lines.append(f"\nBelow 60%, to act on: {', '.join(s['below_60'])}")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with Path(sys.argv[1]).open(encoding="utf-8-sig", newline="") as f:
        result = score(list(csv.DictReader(f)))
    print(json.dumps(result, ensure_ascii=False, indent=2) if "--json" in sys.argv else markdown(result))
