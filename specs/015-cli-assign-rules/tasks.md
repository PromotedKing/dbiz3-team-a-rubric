---
description: "Tasks: CLI case assignment rules after the flow review (D-169, part A)"
---

# Tasks: CLI case assignment rules after the flow review (D-169, part A)

**Input**: `specs/015-cli-assign-rules/` — plan.md, spec.md (v1.15.0: FR-044 amended, FR-045, BR-023 – BR-027 notes),
research.md (R1 – R20), data-model.md, contracts/http-routes.md, quickstart.md

**Tests**: required — constitution II (every business rule test-first). Each test task comes before the code task that
makes it pass; run it and see it fail first.

**Readings**: R1 – R20 of research.md, for Trung to review at the end of the run (his instruction of 20/12/2026).

**Fixed clock**: `tests/cli_helpers.py` NOW = Sunday 27/09/2026 10:00. Seed (phase 2): B, the head nurse Yến and S06
started the day shift at 07:00; S06 is Away; Hạnh works 19:00 – 07:00; grace 10; RESPONSE_RULE Urgent 5 / 15 (doctor
15), High 10 / 30, Routine 10 / 30, weights 3 / 2 / 1; `max_load` 16. C9 / C10 (Urgent, Lan) were given back to B by the
head nurse at 09:56 / 09:57 after the doctor steps.

**Labels**: `[US7]` = spec US-7 (start of shift, as amended), `[US6]` = spec US-6 (roster page); the rules that have no
user story are labelled by their BR / FR.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Run `uv run tools/start_feature.py --check`, `uv run data/seed/generate_seed.py --check`, `uv run tools/check_data_model.py` and the full suite; record the state after phase 2 (17 failures encoding the old limits, grace, cap and seed history) for the build-log entry
- [X] T002 [P] Add helpers to tests/cli_helpers.py: `on_roster(db, name, at)` (a nurse on shift with no On row), `give_to_doctor(db, case_id, doctor_id, at, reason)`, `rows_of(db, case_id)` (reason, staff, time, by) and `doctor(db, name)` — done without new helpers: the existing `add_nurse`, `assignments`, `start_shift`, `new_case`, `case_row` and the `staff_id` fixture cover every set-up

---

## Phase 2: Start of shift at the first request [US7] (FR-044, BR-025 as amended; R1, R19)

- [X] T003 [US7] Write failing unit tests in tests/unit/test_cli_assign_rules.py: `assign.check_in` writes one On row for a nurse on shift who has not started (since = now, until = the end of her time on shift); a second call writes nothing; nothing for a doctor, a nurse off shift, a nurse who ended her shift (Off), or during `actions.replaying()`; moves due before her start are written first (her case already moved "Absent" stays moved, L2); an action by a nurse who has not started (take, acknowledge, guidance, away, end shift) starts her shift and is not refused
- [X] T004 [US7] Write failing integration tests in tests/integration/test_cli_assign_rules.py: any clinical-web page (cases list, roster page) and the sign-in POST start a nurse's shift; the staff picker does not; the header has no "Start shift" button or notice; POST `/presence` `action=start` → 422
- [X] T005 [US7] Implement `check_in` in app/mb360/cli/assign.py; call it from `staff()` and the roster route in app/mb360/cli/routes.py, from `_check`, `take`, `acknowledge`, `hand_back`, `assign` in app/mb360/cli/actions.py and from `away`, `back`, `end_shift` in assign.py; remove `START_FIRST`, the "not_started" block, `start_shift`'s route action and the header button and notice in app/mb360/templates/staff_base.html and case.html / cases.html (R19); make T003 – T004 pass

## Phase 3: Load in points and the roster [BR-026, BR-023] (R9, R14)

- [X] T006 [BR-026] Write failing unit tests: `assign.load` sums `load_weight` of her open cases (B at NOW: C9 + C10 Urgent = 6); `choose` skips a nurse at or above `max_load` (set B's `max_load` to 6) and takes the least loaded in points (a nurse with two Routine cases = 2 beats one with one Urgent = 3); `over_cap` lists a nurse above her cap with her points
- [X] T007 [BR-023] Write failing unit tests: with no nurse present, a High case goes to a nurse on the roster within the grace (reason New case), and stays hers when she arrives; past the grace she is not on the roster; an Urgent case with no nurse present goes to the doctor on duty ("Doctor on duty"), or to "All doctors" with no doctor on duty; a nurse present always comes before a nurse on the roster; a case that waits with nobody goes to the first nurse on the roster at her shift start
- [X] T008 Implement `load`, `nurses_expected`, the roster fallback in `choose`, `place` (nurse present → roster → doctor) and `assign_new` in app/mb360/cli/assign.py; points in `queue.workload`, `assign.over_cap`, app/mb360/cli/roster.py; make T006 – T007 pass

## Phase 4: The nurse's windows, the head nurse, the system [BR-024] (R2 – R4, R7, R8, R15 – R17)

- [X] T009 [BR-024] Write failing unit tests: (a) a backup `take_within_min` after the assignment, once; a lone present nurse's backup is the doctor on duty; (b) an acknowledged case not handled `act_within_min` after creation goes to the head nurse, a handled one does not; the head nurse who does not give it on or handle it within `take_within_min` → "Reassigned" to the least loaded nurse present other than the head nurse, the holder and the previous holder (not Urgent) or "Doctor on duty" (Urgent); with no head nurse present (b) does the same; after "Head nurse" / "Reassigned" the new holder must acknowledge within `take_within_min` and handle within `act_within_min`, else back to the head nurse; "Handed back" keeps the clock; "Taken" starts it again; seed C9 / C10 do not move at NOW and move back to the head nurse at 10:01 / 10:02
- [X] T010 Rewrite `_due` in app/mb360/cli/assign.py with the anchor, the windows, the head nurse's window and the system's choice; remove `_head_decides` and `doctor_answers` (callers in actions.py, queue.py); `left_to_backup` follows step (a); make T009 pass

## Phase 5: The doctor steps and "Pass to another doctor" [BR-024, FR-045, BR-020] (R5, R6, R18)

- [X] T011 [FR-045] Write failing unit tests: a "Doctor on duty" row not taken over within `take_within_min` → "Responsible doctor" (Available) → "All doctors"; an Away responsible doctor is skipped; `pass_on` by the named doctor moves it at once with `assigned_by`; by another doctor → 403; a nurse who starts her shift before a doctor took it over gets it ("New case") when the chain began with no nurse present, not otherwise; the named doctor, or any Available doctor at "All doctors", may take it over (escalated to him)
- [X] T012 [FR-045] Write failing integration tests: the doctor's case page shows "Take over" and "Pass to another doctor"; POST `/pass-on` → 303 with "Passed to another doctor"; the case history lists the doctor steps; the doctor's banner lists the case given to him
- [X] T013 Implement the doctor steps in `_due`, `pass_on` in app/mb360/cli/actions.py (allowed "pass_on"), `queue.given_to`, `takeover_due` / `_takeover_due` / list visibility / notices for the doctor a case is given to, the route in app/mb360/cli/routes.py and the button in app/mb360/templates/case.html; make T011 – T012 pass

## Phase 6: End shift and the roster page [BR-025, US6] (R10, R11)

- [X] T014 [BR-025] Write failing tests: End shift with open cases is refused (409, "Nobody can take over your cases now. Tell the head nurse.") when no other nurse is present or on shift now and none is on shift when her time on shift ends; allowed when a nurse of the next shift is on the roster at that time (the case waits with the note and reaches her); allowed with no open case
- [X] T015 [US6] Write failing tests: the roster page shows "{n}/{max} points" and "Present, {n} min late" for a nurse who started after the grace
- [X] T016 Implement in app/mb360/cli/assign.py (`end_shift`), app/mb360/cli/roster.py and app/mb360/templates/staff_roster.html, staff_assign.html, staff_base.html (over-cap points); make T014 – T015 pass

## Phase 7: Polish

- [X] T017 Rewrite the existing tests that encode the old limits, the click, the cap of 8, the old C9 / C10 history or `doctor_answers` (research R20); list them in the build log
- [X] T018 Run the full suite, `start_feature.py --check`, `generate_seed.py --check`, `check_data_model.py`; walk quickstart.md on the app; build-log entry (docs/build/build-log.md)

## Dependencies

Phase 2 before every other phase (every action checks in). Phases 3 – 6 in order (each reads the functions of the one
before). Phase 7 last.
