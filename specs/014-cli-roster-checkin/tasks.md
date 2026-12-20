---
description: "Tasks: CLI roster page and start of shift (D-140)"
---

# Tasks: CLI roster page and start of shift (D-140)

**Input**: `specs/014-cli-roster-checkin/` — plan.md, spec.md (US-6, US-7), research.md (R1 – R15), data-model.md,
contracts/http-routes.md, quickstart.md

**Tests**: required — constitution II (every business rule test-first). Each test task comes before the code task that
makes it pass; run it and see it fail first.

**Readings**: Q1 – Q7 of `docs/build/prompt-roster-checkin.md` approved by the user on 20/12/2026. **R9 confirmed by the
user on 20/12/2026**: the absent nurse's banner line goes to the head nurse present only, as BR-027 is written (marked
*(R9)*).

**Fixed clock**: `tests/cli_helpers.py` NOW = Sunday 27/09/2026 10:00. Seed (phase 2): Trần Thị B, the head nurse Hoàng
Thị Yến and the boundary nurse S06 started the day shift at 07:00 (STAFF_PRESENCE On until 19:00); S06 is Away from
07:00; Lê Thị Hạnh works 19:00 – 07:00 and is not on shift; `checkin_grace_min` = 15 in every STAFF_SHIFT row
(Pending SME). C9 / C10 are assigned to B. RESPONSE_RULE draft: Urgent 5 / 10 / 15 min.

**Story labels**: `[US7]` = spec US-7 (P1, start of shift), `[US6]` = spec US-6 (P2, roster page).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Run `uv run tools/start_feature.py --check`, `uv run data/seed/generate_seed.py --check`, `uv run tools/check_data_model.py` and the full suite (`uv run python -m pytest -q`); record the baseline (1243 passed, 1 failed `test_profile_page`, 1 xfailed) for the build-log entry
- [X] T002 [P] Add test helpers to tests/cli_helpers.py: `start_shift(db, staff_id, at)` inserts the STAFF_PRESENCE On row FR-044 writes (`since` = at, `until` = `duty.shift_end(db, staff_id, at)` or empty) and commits; `presence_rows(db, staff_id)` returns her rows oldest first

---

## Phase 2: Foundational — who is present (BR-025 as amended; blocks every story)

**Purpose**: research R1, R2 — one `present()` for every rule, the start and grace of a time on shift.

- [X] T003 [P] Write failing unit tests in tests/unit/test_cli_checkin.py for `duty.shift_start(conn, staff_id, when)`: B at NOW → (27/09 07:00, grace 15); Hạnh at 28/09 02:00 → (27/09 19:00, 15) (night shift past midnight); a nurse given day 07:00 – 19:00 and night 19:00 – 07:00 every day → None (her stretch never begins within a week); Hạnh at NOW (not on shift) → None; the grace is the `checkin_grace_min` of the row that begins the stretch (set it to 30 in the test → 30)
- [X] T004 [P] Write failing unit tests in tests/unit/test_cli_checkin.py for `assign.started()` and the amended `assign.present()`: B and Yến present at NOW (seed On rows); a nurse on shift with no On row is not present; On row + Away row → not present; On row + Off row → not present; an On row whose `until` has passed → not present; a doctor is never present; S06 not present (Away); `assign.presence()` still returns only the Away / Off row (header)
- [X] T005 Implement `shift_start` in app/mb360/cli/duty.py (mirror of `shift_end`, returning the start and the grace read from STAFF_SHIFT — never a number in the code) and `started` plus the amended `present` in app/mb360/cli/assign.py (present = on shift + an On row covering the time + no Away / Off row); make T003 – T004 pass
- [X] T006 Run the full suite; for every existing test that now fails only because a nurse other than B, Yến or S06 must be present (a nurse put on the day shift by `day_shift` in tests/unit/test_cli_claim.py, Lê Thị Hạnh at night in tests/unit/test_cli_assign.py and tests/unit/test_cli_duty.py, nurses in tests/integration/test_cli_auto_assign.py, the demo nurse in tests/integration/test_app_v1.py or test_server_restart.py), add `cli_helpers.start_shift(...)` to its set-up — never change what it asserts (research R14); list each test changed for the build log

**Checkpoint**: full suite back to the T001 baseline; tests/unit/test_cli_checkin.py T003 – T004 green.

---

## Phase 3: User Story 7 — A nurse is given cases only once she has started her shift (P1) 🎯 MVP

**Goal**: FR-044, BR-025 (amended), BR-027, the D-140 notes of FR-034, FR-040, FR-041, end to end.

**Independent test**: tests/unit/test_cli_checkin.py and the US-7 tests of tests/integration/test_cli_roster_checkin.py
green; quickstart.md scenarios 5 – 9.

### Start shift (FR-044, research R3, R8)

- [X] T007 [P] [US7] Write failing unit tests in tests/unit/test_cli_checkin.py for `assign.start_shift(conn, staff_id, now)` (US-7 scenarios 2, 3): a nurse on shift with no start (Hạnh at 28/09 02:00 after removing her seed rows, or a test nurse on the day shift) → one On row, `since` = now, `until` = the end of her time on shift; again → 409 "You have already started your shift"; after "End shift" (Off row covers now) → 409 "You have already ended this shift"; Hạnh at NOW (not on shift) → 403; a doctor → 403; unknown id → 404; a nurse whose shifts never end within a week → `until` empty; a case created while no nurse was present ("New case" row with no nurse) gets a "New case" row to her dated at her start
- [X] T008 [US7] Implement `start_shift` in app/mb360/cli/assign.py (then `settle_all(now)`) and add the `since` of every On row to the moments tried by `_first_present`; make T007 pass

### Before the start she can only look (research R4, BR-014, BR-015, BR-023, BR-024 (a))

- [X] T009 [P] [US7] Write failing unit tests in tests/unit/test_cli_checkin.py (US-7 scenarios 1, 5): a nurse on shift who has not started is never chosen by `assign.choose` for a new case nor as a backup at step (a) of BR-024; `actions.take`, `acknowledge`, `mark_viewed`, `send_guidance`, `escalate`, `close_case`, `hand_back` by her → 403 "Start your shift first" and nothing written (`take_over` stays the doctor's); the head nurse's `actions.assign` to her → 422 "Choose a nurse who is present"; a nurse who started and is Away still acts (unchanged); `actions.staff_info` returns `started`, `shift_began` and `late_min`
- [X] T010 [US7] In app/mb360/cli/actions.py add the start to the action gate (on shift, started, not Off → else 403 "Start your shift first"; off shift keeps "You are not on shift: you can only view cases") and the fields `started`, `shift_began`, `late_min` to `staff_info`; `on_duty` still means on shift (the header keeps "On shift until {time}" before the start); make T009 pass

### Away and End shift need a start; End shift ends it (research R5, R6)

- [X] T011 [P] [US7] Write failing unit tests in tests/unit/test_cli_checkin.py: `assign.away` before the start → 409 "Start your shift first"; `assign.end_shift` before the start → 409 and nothing written; `end_shift` after the start sets the On row's `until` to now (at least one minute after its `since`) and writes the Off row in the same transaction; `start_shift` after it → 409 "You have already ended this shift"
- [X] T012 [US7] Update `away` and `end_shift` in app/mb360/cli/assign.py; make T011 pass

### Absent past the grace (BR-027, research R7, R10)

- [X] T013 [P] [US7] Write failing unit tests in tests/unit/test_cli_checkin.py (US-7 scenario 4): give a test nurse the day shift with no start and an open, acknowledged case through `assign.record` at 07:05 (as data written before D-140); `assign.settle` at 07:14 writes nothing; at NOW it writes one "Absent" row dated 07:15 to a nurse present by BR-023 (B, not the head nurse while B is present), and CARE_CASE `claimed_by` / `claimed_at` copy it; a second `settle` writes nothing; with `checkin_grace_min` = 30 the row is dated 07:30; with no nurse present the row has no nurse; when she started at 07:10 nothing moves; a nurse whose shifts never begin within a week never gets the step; `assign.absent_nurses(conn, now)` lists her with `late_min` = minutes since 07:00 only from 07:15, and not once she started or ended her shift
- [X] T014 [US7] Add the constant `ABSENT = "Absent"`, the "Absent" step of `_due` (sorted by time with the other due steps) and `absent_nurses` in app/mb360/cli/assign.py; grace read through `duty.shift_start` only; make T013 pass

### Header, banner, routes (contracts/http-routes.md)

- [X] T015 [P] [US7] Write failing integration tests in tests/integration/test_cli_roster_checkin.py: a nurse on shift with no start sees "Bắt đầu ca" and "Ca trực của bạn bắt đầu lúc 07:00. Bấm "Bắt đầu ca" để bắt đầu nhận ca." and no "Tạm vắng" / "Kết thúc ca"; `POST /staff/{id}/presence` `action=start` → 303 and the header shows "Đang trực đến 19:00"; again → 409; a doctor → 403; B at NOW sees no "Bắt đầu ca"; `POST /cases/{id}/take` before the start → 403; `GET /end-shift` before the start → 409; the head nurse's banner shows "{name} chưa bắt đầu ca (trễ {n} phút)" for an absent nurse, the doctor on duty's does not *(R9)*; the case page "Assignment history" shows "Vắng mặt" for an "Absent" row
- [X] T016 [US7] In app/mb360/cli/routes.py add `action=start` to `POST /presence` and refuse `GET` / `POST /end-shift` before the start (409); in app/mb360/cli/queue.py add `absent` to `urgent_summary` for the head nurse present *(R9)*; in app/mb360/templates/staff_base.html add the "Start shift" form and notice, show "Step away" / "End shift" only once started, and the banner line per absent nurse; app/mb360/templates/case.html shows the "Absent" reason label; every text from `docs/ui-label-reference.md` group "Roster and check-in 20/12 (proposed D-140)" or older groups; make T015 pass

**Checkpoint**: US-7 complete — tests green, quickstart.md scenarios 5 – 9 by hand on `mb360.server`.

---

## Phase 4: User Story 6 — The ward sees who works which shift (P2)

**Goal**: FR-043 — a read-only roster page for every staff member (Q1).

**Independent test**: tests/unit/test_cli_roster.py and the US-6 tests of tests/integration/test_cli_roster_checkin.py
green; quickstart.md scenarios 1 – 4.

- [X] T017 [P] [US6] Write failing unit tests in tests/unit/test_cli_roster.py for `roster.week(conn, NOW)` (US-6 scenario 1): the week runs Monday 21/09 – Sunday 27/09; rows "07:00 – 19:00" then "19:00 – 07:00"; every day B, Yến (marked head nurse) and S06 on the day row, Hạnh on the night row (the night shift under the weekday it starts); Sunday is today; a test nurse with weekdays "135" only on Monday, Wednesday, Friday; a cell with no nurse is empty
- [X] T018 [P] [US6] Write failing unit tests in tests/unit/test_cli_roster.py for `roster.now(conn, NOW)` (US-6 scenario 2): B Present with 2 open cases of 8; Yến Present 0 / 8; S06 Away since 07:00; a test nurse on shift with no start → Not started, then with `late_min` past the grace; after "End shift" → Ended; doctor on duty Vũ Minh Hải, none when no doctor is on duty; Hạnh not listed at NOW (off shift)
- [X] T019 [US6] Create app/mb360/cli/roster.py with `week` and `now`, reading only through `duty` and `assign` (no SQL that repeats their rules, nothing written); make T017 – T018 pass
- [X] T020 [P] [US6] Write failing integration tests in tests/integration/test_cli_roster_checkin.py (US-6 scenario 3): `GET /staff/{id}/roster` → 200 for B, Yến and the doctor Nguyễn Văn A, with "Lịch trực", the week label, both shift rows, "Hôm nay", "Đang trong ca", "2/8 ca đang mở", "Bác sĩ trực: BS. Vũ Minh Hải"; a wrong `{id}` is refused as on every staff page (D-107); no seed mother's name on the page; the row count of every table is the same after two GETs; the nav of every clinical page has "Lịch trực"
- [X] T021 [US6] Add `GET /staff/{staff_id}/roster` to app/mb360/cli/routes.py without `settle_all` (research R11), the new template app/mb360/templates/staff_roster.html, the nav item "Roster" in app/mb360/templates/staff_base.html (`nav="roster"`) and any style in app/mb360/static/staff.css; labels from group D-140 and the weekday labels of D-80; make T020 pass

**Checkpoint**: US-6 complete — tests green, quickstart.md scenarios 1 – 4 by hand on `mb360.main`.

---

## Phase 5: Polish and cross-cutting

- [X] T022 [P] Write a failing test in tests/integration/test_server_restart.py: a database file whose STAFF_SHIFT lacks `checkin_grace_min` is set aside (`.old`) and built again; then compare each table's SQL (not only the table names) in app/mb360/db.py and `_open` of app/mb360/server.py (research R15)
- [X] T023 [P] Demo nurse (research R13): confirm app/mb360/persona.py writes no On row and her "Taken" cases stay with her (BR-027 never applies to her); fix only set-ups of demo tests that expect her to receive a new case (add `start_shift`)
- [X] T024 [P] Add a proposed line for the roster page to docs/screen-list.md for Chi: `/staff/{id}/roster`, "Roster" (Lịch trực), Screen ID `[NEEDS CLARIFICATION: Screen ID — CLI §10 Q37]`, D-140 proposed
- [X] T025 Check that every new on-screen text is a label of `docs/ui-label-reference.md` (the `ui.MISSING` check of tests/unit/test_ui_labels.py) and that no number of the grace or of RESPONSE_RULE is written in app/mb360/
- [X] T026 Run the full suite, `generate_seed.py --check`, `check_data_model.py`, `start_feature.py --check`; compare with the T001 baseline (only `test_profile_page` may still fail)
- [X] T027 Add the build-log entry "Roster page and shift check-in, phase 4 — code and tests" to docs/build/build-log.md (files, tests, tests whose set-up changed, R9 as built, what was not built)

## Dependencies

- Phase 1 → Phase 2 → Phase 3 (US-7) → Phase 4 (US-6) → Phase 5. US-6 only reads what US-7 writes, but its "Not
  started" / "Ended" states need T005, T012 and T014.
- In Phase 3: T008 needs T005; T010 needs T008; T012 needs T008; T014 needs T005; T016 needs T010, T012, T014.
- In Phase 4: T019 needs T014 (`absent_nurses` / late minutes); T021 needs T019.
- T022 – T024 can start once T005 is done; T025 – T027 come last.

## Parallel examples

- Phase 2: T003 with T004 (same new test file, separate test functions — write them together, then T005).
- Phase 3: T007 with T009; T011 with T013; T015 once T014 is done.
- Phase 4: T017 with T018, then T019; T020 with T019.
- Phase 5: T022, T023, T024.

## Implementation strategy

MVP = US-7 (P1): presence first (Phase 2, the existing suite kept green), then Start shift → the action gate → Away /
End shift → the Absent step → header and banner. Then US-6 (P2), the read-only page. The slice is done when the suite is
green except the known `test_profile_page`, quickstart.md runs from a clean clone, and the user has approved the diff.
