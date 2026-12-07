"""Project measures (D-113, proposed; docs/build/measurement-plan.md §5): how far the specification and the build have got.

    uv run tools/project_metrics.py            # Markdown table on standard output
    uv run tools/project_metrics.py --json     # the same figures as JSON

Reads the repository only (standard library, no network). Each figure says how it is counted; none of them is a target by
itself — the targets are in the measurement plan. FR traceability is approximate: an FR counts as tested when a test file of
that module (tests/**/test_<module>_*.py) names it."""
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("ACC", "HLT", "ALR", "CLI", "TML", "BOT", "APT")
ALIASES = {"APT": ("appointment",)}      # test file names that do not start with the module id
CLOSED = re.compile(r"^\s*\**\s*(Decided|Answered|Closed|Resolved|Done|Won't|Superseded)", re.I)


def open_questions(text: str) -> tuple[int, int]:
    """(open, total) rows of §10 Open questions: a row is closed when its last column starts with Decided / Answered / …"""
    part = re.split(r"\n## 10\b", "\n" + text, maxsplit=1)
    if len(part) < 2:
        return 0, 0
    section = re.split(r"\n## (?!10\b)", part[1], maxsplit=1)[0]
    rows = [line for line in section.splitlines() if re.match(r"^\|\s*\d+[a-z]?\s*\|", line)]
    closed = sum(1 for line in rows if CLOSED.match(line.rstrip(" |").rsplit("|", 1)[-1]))
    return len(rows) - closed, len(rows)


def functional_requirements(text: str) -> set[str]:
    return set(re.findall(r"^\|\s*(FR-\d{3})\s*\|", text, flags=re.M))


def tested(module: str) -> set[str]:
    found = set()
    for prefix in (module.lower(),) + ALIASES.get(module, ()):
        for f in (ROOT / "tests").rglob(f"test_{prefix}*.py"):
            found |= set(re.findall(r"FR-\d{3}", f.read_text(encoding="utf-8")))
    return found


def decisions() -> dict:
    counts = {"decided": 0, "proposed": 0, "pending": 0, "other": 0}
    for line in (ROOT / "docs" / "decisions.md").read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| D-\d+[a-z]? \|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        status = (cells[-2] if len(cells) >= 4 else "").lower()
        key = ("pending" if "pending" in status else "proposed" if "proposed" in status
               else "decided" if "decided" in status else "other")
        counts[key] += 1
    return counts


def chatbot_eval() -> dict:
    """Offline routing accuracy of tests/unit/bot_eval_set.json (known gaps left out)."""
    sys.path.insert(0, str(ROOT / "app"))
    from mb360.bot import classify       # noqa: E402 - the app is not a package on the path by default
    cases = json.loads((ROOT / "tests" / "unit" / "bot_eval_set.json").read_text(encoding="utf-8"))["questions"]
    scored = [c for c in cases if not c.get("known_gap")]

    def label(text):
        k = classify.classify(text)
        return "danger" if k["danger"] else k["category"]
    right = sum(1 for c in scored if label(c["text"]) == c["expect"])
    dangers = [c for c in scored if c["expect"] == "danger"]
    return {"questions": len(scored), "routed_as_expected": right, "danger_caught": sum(1 for c in dangers if label(c["text"]) == "danger"),
            "danger_questions": len(dangers), "known_gaps": len(cases) - len(scored)}


def git_activity(days: int = 30) -> dict:
    since = (date.today() - timedelta(days=days)).isoformat()
    def count(*args):
        try:
            out = subprocess.run(["git", "-C", str(ROOT), "log", "--oneline", f"--since={since}", *args],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
            return len((out or "").splitlines())
        except (OSError, subprocess.CalledProcessError):
            return None
    return {"days": days, "commits": count("--no-merges"), "merged_pull_requests": count("--merges", "--grep=Merge pull request")}


def collect() -> dict:
    specs = {}
    for m in MODULES:
        text = (ROOT / "specs" / f"spec-{m}.md").read_text(encoding="utf-8")
        frs = functional_requirements(text)
        open_q, total_q = open_questions(text)
        specs[m] = {"fr": len(frs), "fr_tested": len(frs & tested(m)), "open_questions": open_q, "questions": total_q,
                    "needs_clarification_markers": text.count("[NEEDS CLARIFICATION"), "pending_client_markers": text.count("[PENDING CLIENT")}
    tests = sum(len(re.findall(r"^def test_", f.read_text(encoding="utf-8"), flags=re.M)) for f in (ROOT / "tests").rglob("test_*.py"))
    log = (ROOT / "docs" / "build" / "build-log.md").read_text(encoding="utf-8")
    labels = sum(1 for line in (ROOT / "docs" / "ui-label-reference.md").read_text(encoding="utf-8").splitlines()
                 if line.startswith("| ") and line.count("|") >= 4 and not set(line) <= set("|- "))
    return {"specs": specs, "decisions": decisions(), "test_functions": tests, "build_log_entries": len(re.findall(r"^## ", log, flags=re.M)),
            "ui_labels": labels, "chatbot_eval": chatbot_eval(), "git": git_activity()}


def markdown(d: dict) -> str:
    out = ["| Module | FRs | FRs named by a test of the module | Open §10 questions | [NEEDS CLARIFICATION] markers | [PENDING CLIENT] markers |",
           "|---|---|---|---|---|---|"]
    for m, s in d["specs"].items():
        pct = f" ({s['fr_tested'] * 100 // s['fr']}%)" if s["fr"] else ""
        out.append(f"| {m} | {s['fr']} | {s['fr_tested']}{pct} | {s['open_questions']} of {s['questions']} | "
                   f"{s['needs_clarification_markers']} | {s['pending_client_markers']} |")
    e, dec, g = d["chatbot_eval"], d["decisions"], d["git"]
    out += ["", "| Measure | Value |", "|---|---|",
            f"| Decisions: decided / proposed / pending SME / other | {dec['decided']} / {dec['proposed']} / {dec['pending']} / {dec['other']} |",
            f"| Chatbot eval set routed as expected (offline) | {e['routed_as_expected']} of {e['questions']} ({e['routed_as_expected'] * 100 // max(e['questions'], 1)}%); known gaps {e['known_gaps']} |",
            f"| Danger questions caught (must be 100%) | {e['danger_caught']} of {e['danger_questions']} |",
            f"| Test functions | {d['test_functions']} |",
            f"| Build-log entries | {d['build_log_entries']} |",
            f"| UI labels in the reference table | {d['ui_labels']} |",
            f"| Last {g['days']} days: commits / merged pull requests | {g['commits']} / {g['merged_pull_requests']} |"]
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")         # Windows consoles default to cp1252
    data = collect()
    print(json.dumps(data, ensure_ascii=False, indent=2) if "--json" in sys.argv else markdown(data))
