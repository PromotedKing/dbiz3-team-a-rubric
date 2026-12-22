# Quickstart: CLI automatic case assignment (D-160)

Same install as `specs/001-alr-core/quickstart.md`: `git clone …`, `uv sync`, then:

```bash
uv run tools/start_feature.py --use specs/013-cli-auto-assign
uv run tools/start_feature.py --check
uv run data/seed/generate_seed.py --check
uv run tools/check_data_model.py
uv run python -m pytest
uv run python -m uvicorn mb360.main:app --app-dir app --reload
```

Open http://127.0.0.1:8000/staff. The local app runs on the seed clock (Sunday 27/09/2026 10:00): Trần Thị B,
the head nurse Hoàng Thị Yến and the boundary nurse (Away) are on the day shift; Lê Thị Hạnh works the night.

## Validation scenarios

| # | Steps | Expected |
|---|---|---|
| 1 | Choose nurse **Trần Thị B** → Cases | Lan's two Urgent cases (C9, C10) show "Assigned to you"; the Urgent pop-up asks her to acknowledge them |
| 2 | Open C9 → "Assignment history" | New case 09:05 → Trần Thị B; Late 09:15 → Hoàng Thị Yến; By the head nurse 09:50 → Trần Thị B |
| 3 | "Acknowledge" on C9 | status Viewed, the pop-up keeps only C10; the head nurse's banner no longer lists C9 |
| 4 | Choose **Hoàng Thị Yến** (head nurse) → open C10 | read-only for her except "Assign"; the assign form lists Trần Thị B first (BR-022) |
| 5 | Mother side: report a symptom for Lan, refresh Trần Thị B's list | the new case is assigned to her at once (BR-023 step 1: she holds Lan's open cases) |
| 6 | Report a symptom for another mother (e.g. U04) | assigned to the least loaded nurse present who is not the head nurse; never the boundary nurse (Away) |
| 7 | As Trần Thị B: "Step away", report a new case for U04 | the case goes to another nurse present, or to the head nurse when she is the only one left |
| 8 | "I'm back", then "End shift" with one note missing | 422, nothing written; with all three notes → her open cases go to the nurses present with reason "Shift end" and the note shows on the case page |
| 9 | Choose doctor **Nguyễn Văn A** → Board | still only "Escalated to doctor" and "Resolved" (D-114) |
| 10 | Run the tests | `tests/unit/test_cli_assign.py` and `tests/integration/test_cli_auto_assign.py` pass with the rest of the suite (only the known `test_profile_page` failure of `main` remains) |
