---
description: "Tasks: a case a doctor does not answer in time (D-163, part A)"
---

# Tasks: a case a doctor does not answer in time (D-163, part A)

**Input**: `specs/016-cli-doctor-overdue/` — plan.md, spec.md (v1.16.0), research.md (R1 – R9), data-model.md,
contracts/http-routes.md, quickstart.md. **Tests**: required, each before its code.

## Phase 1: Setup

- [X] T001 Run `start_feature.py --check`, `generate_seed.py --check`, `check_data_model.py` and the full suite after the data change

## Phase 2: BR-028 — the move to the head nurse and on to another doctor

- [X] T002 [BR-028] Write failing unit tests in tests/unit/test_cli_doctor_overdue.py: handled in time (a doctor's response, or closing) → no move; not handled `act_within_min` after the escalation → "Doctor overdue" to the head nurse, `assigned_doctor_id` unchanged; a nurse's response does not count; a take-over restarts the clock; the head nurse does not act within `take_within_min` → the system gives it to the doctor on duty; no head nurse present → at once; the doctor on duty late → the backup doctor; no backup → the responsible doctor; nobody → every doctor (assigned empty, every doctor receives it); the new doctor has `act_within_min` again; the late doctor's answer during the head window stops it; reading twice writes nothing more
- [X] T003 Implement the escalated branch of `_due`, `other_doctor`, `left_to_give`, `settle_all` over escalated cases and the doctor rows setting `assigned_doctor_id` in app/mb360/cli/assign.py; `receivers` in app/mb360/cli/actions.py; make T002 pass

## Phase 3: FR-046 — "Give to another doctor"

- [X] T004 [FR-046] Write failing tests: the head nurse gives it (row with `assigned_by` her, the doctor by R4); another nurse → 403; a case not waiting for her → 409; integration: banner line, button and minutes left on the case page, POST `/give-doctor` → 303 with "Given to another doctor", history labels, roster page names the backup doctor
- [X] T005 Implement `give_doctor` and allowed in app/mb360/cli/actions.py, the banner list in app/mb360/cli/queue.py, the route in app/mb360/cli/routes.py, app/mb360/cli/roster.py, templates case.html, staff_base.html, staff_roster.html; make T004 pass

## Phase 4: Polish

- [X] T006 Rewrite existing tests that encode the old behaviour (R9), list them in the build log — none needed: the full suite passed unchanged
- [X] T007 Full suite, the three checks, a walk on the app, build-log entry — the walk is the HTTP integration tests at the fixed clock (the seed-clock app cannot move its clock); no live walk
