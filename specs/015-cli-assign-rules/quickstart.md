# Quickstart: CLI case assignment rules (D-141, part A)

## Prerequisites

Branch `trung/auto-assign`; `uv sync`.

## Checks

```bash
uv run tools/start_feature.py --check
uv run data/seed/generate_seed.py --check
uv run tools/check_data_model.py
uv run python -m pytest -q
```

Expected: the snapshot matches `specs/spec-CLI.md` v1.15.0; the seed is unchanged (30 tables, 186 rows); 30 tables,
211 columns, 46 relationships; the suite passes except the known `test_profile_page` failure.

## Walk-through (fixed seed clock, `tests/cli_helpers.py` NOW = 27/09/2026 10:00)

1. Open `/staff`, pick Trần Thị B: no "Start shift" button; she acts at once. The case page of Lan's symptom case (C9)
   lists New case → Late (head nurse) → Doctor on duty → Responsible doctor → All doctors → By the head nurse.
2. Pick the head nurse, open "Assign cases": each nurse shows "{n}/16 points" (Urgent 3, High 2, Routine 1).
3. Open "Roster": the load in points; a nurse who started after the grace shows "Present, {n} min late".
4. A doctor named on a "Doctor on duty" row (a test sets one up) sees "Take over" and "Pass to another doctor".
5. With no other nurse present or on the roster now or at the end of her shift, "End shift" with open cases is refused
   with "Nobody can take over your cases now. Tell the head nurse."

## Live demo

```bash
uv run python -m uvicorn mb360.main:app --app-dir app
```

The moves are lazy (no background job — part B): they are written when someone opens the clinical web.
