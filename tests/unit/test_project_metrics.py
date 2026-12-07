"""D-113 (proposed): tools/project_metrics.py reads the repository and gives the project measures of the plan (§5)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("project_metrics", ROOT / "tools" / "project_metrics.py")
pm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pm)


def test_open_questions_reads_the_last_column():
    text = "## 10. Open questions\n| # | Q | B | Owner | Status |\n|---|---|---|---|---|\n| 1 | a | No | X | Open |\n| 2 | b | No | X | Decided 15/11 |\n## 11. Next\n| 3 | c | d |"
    assert pm.open_questions(text) == (1, 2)


def test_every_module_is_measured_and_danger_questions_are_all_caught():
    data = pm.collect()
    assert set(data["specs"]) == set(pm.MODULES)
    for m, s in data["specs"].items():
        assert s["fr"] > 0 and 0 <= s["fr_tested"] <= s["fr"] and 0 <= s["open_questions"] <= s["questions"], m
    e = data["chatbot_eval"]
    assert e["danger_caught"] == e["danger_questions"] > 0
    assert "| Module | FRs |" in pm.markdown(data)


def test_the_plan_and_the_rules_exist():
    plan = (ROOT / "docs" / "build" / "measurement-plan.md").read_text(encoding="utf-8")
    rules = (ROOT / "ops" / "prometheus-rules.yml").read_text(encoding="utf-8")
    for anchor in ("runbook-high-error-rate", "runbook-slow-pages", "runbook-down", "runbook-case-unanswered", "runbook-answers-held"):
        assert f'id="{anchor}"' in plan and f"#{anchor}" in rules
    assert rules.count("severity: page") >= 2 and "severity: ticket" in rules
