# Quickstart: CLI roster page and start of shift (D-161)

Same install as `specs/001-alr-core/quickstart.md`: `git clone …`, `uv sync`, then:

```bash
uv run tools/start_feature.py --use specs/014-cli-roster-checkin
uv run tools/start_feature.py --check
uv run data/seed/generate_seed.py --check
uv run tools/check_data_model.py
uv run python -m pytest
uv run python -m uvicorn mb360.main:app --app-dir app --reload
```

Open http://127.0.0.1:8000/staff. The local app runs on the seed clock (Sunday 27/09/2026 10:00): Trần Thị B, the head
nurse Hoàng Thị Yến and the boundary nurse started the day shift at 07:00 (seed); the boundary nurse is Away; Lê Thị
Hạnh works the night (19:00 – 07:00) and is not on shift.

## Validation scenarios — seed clock (`mb360.main`)

| # | Steps | Expected |
|---|---|---|
| 1 | Any staff member → "Roster" in the navigation | "Week 21/09/2026 – 27/09/2026" (dates dd/mm/yyyy, D-27); rows "07:00 – 19:00" and "19:00 – 07:00"; Sunday marked "Today"; B, Yến (marked "Head nurse") and the boundary nurse every day on the day shift, Hạnh on the night shift; no mother's name anywhere |
| 2 | Same page, "Working now" | B "Present", "2/8 open cases" (C9, C10 — Mai's escalated case is the doctor's, R8 of D-160); Yến "Present", "0/8 open cases"; the boundary nurse "Away since 07:00"; "Doctor on duty: Dr. Vũ Minh Hải" |
| 3 | Open the roster page twice | nothing written (row counts unchanged — the integration test checks it) |
| 4 | Choose doctor **Nguyễn Văn A** → Roster | the same page (Q1: every staff member) |
| 5 | Choose **Trần Thị B** | no "Start shift" (she started at 07:00); "Step away" and "End shift" as before; C9 / C10 still assigned to her |

## Validation scenarios — live clock (`mb360.server`, demo nurse)

```bash
uv run python -m uvicorn mb360.server:app --app-dir app
```

| # | Steps | Expected |
|---|---|---|
| 6 | Choose nurse **Phạm Thị Lan** (demo nurse, on shift day and night) | header "Start shift" and "Your shift began at {time}. Start your shift to receive cases."; no "Step away" / "End shift" |
| 7 | Mother side: report a symptom; back to the demo nurse's list | the new case shows "Nobody assigned"; "Take case" and "Acknowledge" answer "Start your shift first" |
| 8 | "Start shift" | the header shows "On shift until …" (or nothing to end, her shifts never end); the case nobody held is now "Assigned to you" |
| 9 | "Start shift" again (second tab, old form) | 409 "You have already started your shift" |

## Validation by test only

| # | Rule | Test |
|---|---|---|
| 10 | BR-027: a nurse not started 15 min after her shift began loses her open cases (reason "Absent", once), the head nurse's banner shows "{name} has not started the shift ({n} min late)" | `tests/unit/test_cli_checkin.py`, `tests/integration/test_cli_roster_checkin.py` |
| 11 | End shift closes the start; "Start shift" after it → 409 "You have already ended this shift" | same |
| 12 | The full suite | only the known `test_profile_page` failure remains |
