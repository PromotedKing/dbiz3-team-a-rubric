"""D-197 (proposed): copy the guidance templates of the seed into a database the app already made (.local/mb360-app.sqlite).

    uv run python tools/update_guidance_templates.py            # stop the app first, then start it again

Only the template texts change. Reports, cases, hand-overs and sent responses stay as they are. Run it again at any time:
the second run changes nothing. MB360_DB names another database file, as for the app. Standard library only.
"""
import csv
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "seed" / "09_GUIDANCE_TEMPLATE.csv"
RETIRED = "Huyết áp cao: nghỉ nghiêng trái 15 phút rồi đo lại"   # the demo's own template (persona.RETIRED_TEMPLATE)


def update(db_file: Path) -> tuple[int, int]:
    conn = sqlite3.connect(db_file)
    try:
        with conn:
            changed = 0
            with SEED.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    changed += conn.execute("UPDATE GUIDANCE_TEMPLATE SET content = ? WHERE template_id = ? AND content <> ?",
                                            (row["content"], row["template_id"], row["content"])).rowcount
            # an instruction that pointed at the demo template now points at the blood pressure template
            moved = conn.execute("""UPDATE WATCH_FLAG SET template_id =
                                        (SELECT template_id FROM GUIDANCE_TEMPLATE WHERE title = 'Blood pressure guidance')
                                    WHERE template_id IN (SELECT template_id FROM GUIDANCE_TEMPLATE WHERE title = ?)""",
                                 (RETIRED,)).rowcount
        return changed, moved
    finally:
        conn.close()


if __name__ == "__main__":
    db = Path(os.environ.get("MB360_DB") or ROOT / ".local" / "mb360-app.sqlite")
    if not db.exists():
        sys.exit(f"No database at {db}: nothing to update, the app builds it from the new seed at its next start.")
    changed, moved = update(db)
    print(f"Updated {changed} template(s), moved {moved} instruction(s). Database: {db}")
