"""D-113 (proposed): scores of the pilot satisfaction survey (docs/build/pilot-survey.md §3)."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("survey_score", ROOT / "tools" / "survey_score.py")
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)


def mother(**answers):
    row = {f"M{i}": "4" for i in range(1, 12)} | {"M12": "80", "M13": "5", "M14": "4", "M15": "", "M16": ""}
    return row | {k: str(v) for k, v in answers.items()}


def test_scores_follow_the_plan():
    rows = [mother(), mother(M6=2), mother(M6=1, M8=0), mother(M12="90%"), mother(M13=3, M6=2)]
    s = ss.score(rows)
    assert s["group"] == "M" and s["answers"] == 5
    assert s["items"]["M6"]["satisfied_pct"] == 40.0 and s["items"]["M6"]["n"] == 5
    assert s["items"]["M8"]["n"] == 4                         # 0 = not used, left out
    assert s["met_expectations_pct"] == 82.0
    assert s["continue_pct"] == {"M13": 80.0, "M14": 100.0}
    assert s["below_60"] == ["M6"]
    assert "| M6 | 40.0% |" in ss.markdown(s)


def test_too_few_answers_are_not_scored():
    s = ss.score([mother()] * 4)
    assert "items" not in s and "fewer than 5" in ss.markdown(s)


def test_staff_group_and_minutes():
    rows = [{**{f"S{i}": "5" for i in range(1, 10)}, "S0a": "Y tá", "S10": "70", "S11": "4", "S12": str(m)} for m in (5, 8, 10, 12, 30)]
    s = ss.score(rows)
    assert s["group"] == "S" and s["overall_satisfied_pct"] == 100.0 and s["minutes_per_case_median"] == 10


def test_every_scored_code_is_in_the_questionnaire():
    form = (ROOT / "docs" / "build" / "pilot-survey.md").read_text(encoding="utf-8")
    codes = set(re.findall(r"^\| ([MS]\d+[ab]?) \|", form, flags=re.M))
    for g in ss.GROUPS.values():
        assert set(g["rated"]) | {g["expect"], *g["continue"]} | ({g["minutes"]} if g["minutes"] else set()) <= codes
