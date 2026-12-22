---
description: "Tasks: CLI automatic case assignment (D-167)"
---

# Tasks: CLI automatic case assignment (D-167)

**Input**: `specs/013-cli-auto-assign/` — plan.md, spec.md (US-5), research.md (R1 – R12), data-model.md,
contracts/http-routes.md, quickstart.md

**Tests**: required — constitution II (every business rule test-first). Each test task comes before the code task that
makes it pass; run it and see it fail first.

**Readings confirmed by the user on 19/12/2026** (research.md): **R6** hand back with no other nurse present is refused
(409); **R7** step (a) once per case, step (b) only while the case was never acknowledged; **R8** "open cases" = Not
viewed and Viewed. Tasks that depend on them are marked *(R6)*, *(R7)*, *(R8)*.

**Fixed clock**: `tests/cli_helpers.py` NOW = Sunday 27/09/2026 10:00; the seed (phase 2) has C9 / C10 assigned to
Trần Thị B at 09:50 by the head nurse, S06 Away, Lê Thị Hạnh on nights. RESPONSE_RULE draft: Urgent 5 / 10 / 15 min.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Run `uv run tools/start_feature.py --check`, `uv run data/seed/generate_seed.py --check`, `uv run tools/check_data_model.py` and the full suite; record the baseline (1181 passed, 11 failed: `test_profile_page` + the 10 CLI tests listed in T040) in the build log draft
- [X] T002 [P] Add test helpers `present_nurses(db, at)`, `assignments(db, case_id)` (rows oldest first) and `set_now(at)` (wraps `mb360.clock.set`) to tests/cli_helpers.py

---

## Phase 2: Foundational (blocks every US-5 task)

**Purpose**: the rule engine of `app/mb360/cli/assign.py` — present, choose, record (research R2 – R4).

- [X] T003 [P] Write failing unit tests in tests/unit/test_cli_assign.py for `present()`: on shift and no STAFF_PRESENCE row → present; Away row open (`until` empty) → not present; Off row covering the time → not present; Away row ended (`until` past) → present; a doctor is never present; S06 is not present at NOW (seed)
- [X] T004 [P] Write failing unit tests in tests/unit/test_cli_assign.py for `choose()` *(R8)*: (1) the nurse holding an open case of the same mother wins; (2) else fewest open cases (US-5 scenario 1: 1 vs 3 → the one with 1); tie → the nurse who most recently held a case of this mother, then by name; head nurse only when she is the only nurse present; a nurse at `max_open_cases` skipped unless all are at it, then the least loaded with `over_cap` True; `exclude` honoured; nobody present → None
- [X] T005 [P] Write failing unit tests in tests/unit/test_cli_assign.py for `record()`: inserts one CASE_ASSIGNMENT row and sets CARE_CASE `claimed_by` / `claimed_at` to it; staff None → both empty; reason / `assigned_by` / handover notes stored; the schema refuses a "Late" row with no nurse
- [X] T006 Create app/mb360/cli/assign.py with `present`, `nurses_present`, `open_cases(conn, staff_id)` (Not viewed / Viewed held, R8), `choose`, `record`, `latest(conn, case_id)`; every limit read through `duty.rules` (never a number in the code); make T003 – T005 pass

**Checkpoint**: `uv run python -m pytest tests/unit/test_cli_assign.py` green for T003 – T005.

---

## Phase 3: User Story 5 — A new case reaches one nurse at once (P1)

**Goal**: FR-038 – FR-042 and the amended BR-014, BR-015, BR-017 – BR-020, BR-022 built end to end.

**Independent test**: quickstart.md scenarios 1 – 9 on a fresh database; tests/unit/test_cli_assign.py and
tests/integration/test_cli_auto_assign.py green.

### Assignment at creation (FR-038, BR-023, BR-026)

- [X] T007 [P] [US5] Write failing tests in tests/integration/test_cli_auto_assign.py: a report through the mother's form creates a case already assigned (one "New case" row, `claimed_by` set) — scenario 1 (least loaded) and scenario 2 (same mother → her nurse, seed: Trần Thị B); a chatbot hand-off case is assigned the same way; with every nurse Away the case has a "New case" row with no nurse
- [X] T008 [US5] Call `assign.assign_new(conn, case_id, now)` from `open_case` and `open_chatbot_case` in app/mb360/alr/cases.py, inside the caller's transaction, before `notifications.notify`; implement `assign_new` in app/mb360/cli/assign.py; make T007 pass

### Acknowledge (FR-039, BR-024, BR-014)

- [X] T009 [P] [US5] Write failing unit tests in tests/unit/test_cli_assign.py for `acknowledge()`: the assigned nurse sets `acknowledged_at` and a Not viewed case becomes Viewed with its history row and the mother's notification; another nurse → 403; escalated or resolved → 409; already Viewed → only `acknowledged_at`; her first guidance / escalation / closing also acknowledges
- [X] T010 [US5] Implement `assign.acknowledge` in app/mb360/cli/assign.py and call it from `mark_viewed`, `send_guidance`, `escalate`, `close_case` in app/mb360/cli/actions.py when the acting nurse is the holder; replace `_claim` by `assign.record(..., "Taken")` only for a case nobody holds; make T009 pass

### Lazy moves (FR-040, BR-024, BR-025, BR-017)

- [X] T011 [P] [US5] Write failing unit tests in tests/unit/test_cli_assign.py for `settle()` with a fixed clock *(R7)*: Urgent, not acknowledged — at assigned + 5 min a backup (not the head nurse) gets a "Late" row written at the due time; at created + 10 min the head nurse present gets a "Late" row; no backup present → step (a) skipped; no head nurse present (night: 23:00) → no row, `accountable()` = the doctor on duty and `takeover_due` is True; once the head nurse held or assigned the case nothing moves; an acknowledged case does not move; calling `settle` twice writes one row (idempotent); the seed C9 / C10 write nothing at NOW
- [X] T012 [P] [US5] Write failing unit tests in tests/unit/test_cli_assign.py for shift end without "End shift": the holder's shift ends 19:00 → at the next read a "Shift end" row (no note) dated 19:00 to the night nurse; a night shift 19:00 – 07:00 crossing midnight keeps the holder present at 23:00 and 06:59, not at 07:00; a case with no holder is assigned ("New case") as soon as a nurse is present
- [X] T013 [US5] Implement `settle(conn, case_id, now)` and `settle_all(conn, now)` in app/mb360/cli/assign.py (research R5); make T011 – T012 pass

### Amended actions (BR-014, BR-015, BR-019, BR-020)

- [X] T014 [P] [US5] Write failing tests in tests/unit/test_cli_assign.py: "Take case" only when nobody holds the case ("Taken" row, acknowledged), else 409; head nurse assign writes a "Head nurse" row with `assigned_by` and the target must be present (an Away nurse → 422); hand back writes a "Handed back" row to another nurse present, none present → 409 *(R6)*; the doctor on duty may take over an Urgent case not acknowledged 15 min after creation, a case at step (b) with no head nurse present, any Urgent case with no nurse present — and not an acknowledged one
- [X] T015 [US5] Update `holder`, `nurse_blocked`, `allowed`, `take`, `assign`, `hand_back`, `_takeover_due` / `take_over`, `accountable`, `last_holder_left` in app/mb360/cli/actions.py and `takeover_due`, `late`, `workload` *(R8)*, `her_nurse` in app/mb360/cli/queue.py to read the settled holder and acknowledgement; make T014 pass

### Away, I'm back, End shift (FR-041, BR-025)

- [X] T016 [P] [US5] Write failing unit tests in tests/unit/test_cli_assign.py: `away` opens a STAFF_PRESENCE Away row and she gets no new case while her held cases and their limits stay; `back` closes it; Away twice / back when not Away → 409; a doctor → 403; `end_shift` with a note missing or over 500 characters → 422 and nothing written *(R8: notes for Not viewed / Viewed cases only)*; with all notes → Off row until her shift end and one "Shift end" row per case with the three notes, to the nurses present or to nobody
- [X] T017 [US5] Implement `away`, `back`, `end_shift` in app/mb360/cli/assign.py; make T016 pass

### Pages and routes (contracts/http-routes.md, FR-042, BR-021, BR-026)

- [X] T018 [P] [US5] Write failing integration tests in tests/integration/test_cli_auto_assign.py: the list and the case page show "Assigned to: {name}" / "Assigned to you" / "Nobody assigned"; another nurse sees the case read-only (no action buttons, POST → 409 / 403); "Acknowledge" posts and redirects; the Urgent pop-up shows only to the assigned nurse and only for an Urgent case not acknowledged; "Take case" only on a case nobody holds; "Assignment history" lists every row with reason labels and "no handover note"; the doctor's board still has only "Escalated to doctor" and "Resolved" (D-114)
- [X] T019 [P] [US5] Write failing integration tests in tests/integration/test_cli_auto_assign.py for `/presence` and `/end-shift` (GET form, POST 422 with a missing note and nothing written, POST 303 with the notes and the next nurse sees the note on the case) and for "over the cap" in the head nurse's banner (BR-026)
- [X] T020 [US5] In app/mb360/cli/routes.py call `assign.settle_all(conn, clock.now())` in `staff()`; add `POST /cases/{case_id}/acknowledge`, `POST /presence`, `GET` and `POST /end-shift`; pass the assignment, the history and "over the cap" to the templates; replace the D-134 end-of-shift reminder link by "End shift"
- [X] T021 [US5] Templates: header buttons and Urgent `<dialog>` in app/mb360/templates/staff_base.html (opened by app/mb360/static/staff-urgent.js); "Assigned to", Acknowledge, "{t} left before it moves to a backup", Take / Hand back conditions and "Assignment history" in app/mb360/templates/case.html; names in app/mb360/templates/cases.html and app/mb360/templates/staff_assign.html; new app/mb360/templates/staff_end_shift.html; every text through the 23 labels of `docs/ui-label-reference.md` group "Automatic assignment 19/12 (proposed D-167)"; make T018 – T019 pass
- [X] T022 [US5] Show the assignment rows in the case timeline in app/mb360/cli/case_detail.py (FR-042: to whom, when, why, acknowledged at, handover note)

**Checkpoint**: tests/unit/test_cli_assign.py and tests/integration/test_cli_auto_assign.py green; quickstart.md
scenarios 1 – 9 by hand.

---

## Phase 4: Polish and cross-cutting

- [X] T023 [P] Update the existing tests that assumed C9 / C10 free so that they state the D-167 behaviour (use a case created with every nurse Away, or the seed assignment): tests/unit/test_cli_claim.py (3 tests), tests/unit/test_cli_duty.py (6 tests), tests/integration/test_display_name_s06.py (S06 acts on a case the head nurse assigns to her); keep each test's purpose, change only its set-up and expected holder
- [X] T024 [P] Write a failing test, then change "time to take" in app/mb360/kpi.py to the first acknowledgement or "Viewed" (research R12); tests in tests/unit/test_cli_duty.py
- [X] T025 [P] Demo data: write a "Taken" CASE_ASSIGNMENT row through `assign.record` wherever app/mb360/persona.py sets `claimed_by`; check app/mb360/demo_clinical.py replays still pass (`tests/integration/test_server_restart.py`, `test_app_v1.py`, `test_demo_diaries.py`)
- [X] T026 Check the mother side still reads the holder correctly in app/mb360/main.py (`cli_actions.holder`, line ~191) with the settled holder
- [X] T027 Run the full suite, `generate_seed.py --check`, `check_data_model.py`, `start_feature.py --check`; compare with the T001 baseline (only `test_profile_page` may still fail)
- [X] T028 Add the build-log entry "Automatic case assignment, phase 4 — implementation" to docs/build/build-log.md (files, tests, R6 – R8 as confirmed, what was not built)
- [X] T029 [US5] *(added in phase 5, found by the walk-through)* Write failing tests in tests/unit/test_cli_notices.py and tests/integration/test_cli_notices_page.py, then list the cases the doctor on duty may take over in his Notifications list (S-059) and count them on his bell, in app/mb360/cli/notices.py and app/mb360/templates/staff_notices.html — BR-020 as amended by D-167 ("shows in his banner and his Notifications list"); same cases and visibility as his take-over tab; label "Urgent, no nurse took it" (D-134)

## Dependencies

- Phase 1 → Phase 2 → Phase 3 → Phase 4.
- In Phase 3: T008 needs T006; T010 needs T008; T013 needs T010; T015 needs T013; T017 needs T013; T020 – T022 need T015 and T017.
- T023 can start once T015 is done; T024 – T026 once T020 is done.

## Parallel examples

- Phase 2: T003, T004, T005 (same new test file, separate test functions — write them together, then T006).
- Phase 3: T007 with T009; T011 with T012; T014 with T016; T018 with T019.
- Phase 4: T023, T024, T025.

## Implementation strategy

One story (US-5, P1) in small test-first steps: the rule engine first (Phase 2), then creation → acknowledge → lazy
moves → amended actions → Away / End shift → pages. The slice is done when the suite is green except the known
`test_profile_page`, quickstart.md runs from a clean clone, and the user has approved the diff.
