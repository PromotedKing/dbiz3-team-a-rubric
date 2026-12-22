# Research: CLI case assignment rules after the flow review (D-169, part A)

Decisions A1 – A9 are Trung's (20/12/2026, `docs/build/prompt-assign-rules.md`) and are not reopened here. Each reading
below says how a rule is built where the spec leaves a choice; R1 – R13 come from the prompt (refined where marked),
R14 – R20 are new. Trung reviews them all at the end of the run.

## R1 — The start of shift is recorded at the first request (A1)

- **Decision**: `assign.check_in(conn, staff_id, now)` writes the STAFF_PRESENCE On row of a nurse who is on shift and has
  neither started nor ended this time on shift (no On or Off row covering now), from now to the end of her time on shift
  (empty `until` for the demo nurse, as in D-168). It first writes every move that fell due before her start
  (`settle_all`), then the On row, then the moves her arrival makes due (a waiting case reaches her). It is called by the
  `staff()` helper of the routes (every clinical-web page and action, the sign-in POST), by the roster page, and at the
  start of every nurse action in `actions.py` and `assign.py` (so a direct call behaves as a request). It does nothing
  for a doctor, off shift, after End shift, or while the demo build replays past events (`actions.replaying`). The staff
  picker (`GET /staff`) does not check anyone in.
- **Rationale**: the app has no separate login event: the URL names the staff member (D-107). A past-the-grace nurse who
  arrives is present at once (L1); the "Absent" moves already written stay (L2).
- **Alternatives**: a check-in inside `actions.staff_info` — rejected: the staff picker calls it for every staff member.
- **Supersedes**: 014 R3 (the button) and, for the nurse herself, 014 R11 (the roster page now writes her start).

## R2 — Which time each limit counts from (prompt R2, refined by R15)

- **Decision**: every limit counts from an **anchor**: the creation of the case while its first assignment holds, else the
  latest move that starts the clock again (R3). Step (a), the backup, counts from the current assignment, once per case,
  and only while the anchor is the creation. Step (b) counts `act_within_min` from the anchor.

## R3 — The moves that start the clock again (prompt R3, refined)

- **Decision**: "Head nurse", "Reassigned", "Shift end", "Absent" (prompt R3), and also "Taken" and a "New case" row that
  is not the first row of the case (the case waited with nobody, or with a doctor, until a nurse came). Not "Handed back"
  and not the backup move ("Late" to a nurse who is not the head nurse).
- **Rationale**: a nurse who takes a waiting case herself, or gets it when she arrives, did not cause the delay; with the
  clock of the creation the case would go to the head nurse the minute she took it.

## R4 — "Handled" (prompt R4)

- **Decision**: a STAFF_RESPONSE of the case sent at or after the anchor. Escalating or closing ends the nurse's part
  (the case leaves Not viewed / Viewed), so they need no check. "Acknowledge" alone never counts (4b).

## R5 — The doctor steps (A3, prompt R5, refined)

- **Decision**: CASE_ASSIGNMENT rows "Doctor on duty" (staff = the doctor on duty: `on_duty`, Available), "Responsible
  doctor" (staff = the mother's active responsible doctor when Available and not the same doctor), "All doctors" (no
  staff). The doctor named on the latest row, or any Available doctor at "All doctors", may take it over with the
  existing "Take over" (BR-020: escalated to him, the skipped "Viewed" recorded under his name). Not taken over within
  `take_within_min` of the case's level after the row: "Doctor on duty" → "Responsible doctor" when there is one, else
  "All doctors"; "Responsible doctor" → "All doctors"; "All doctors" stays (step 3 is outside the system, §10 Q39).
- **Refinement**: the prompt names the Urgent take limit; the build reads the take limit of the case's level — the same
  for an Urgent case, and a case that is not Urgent reaches a doctor only as a lone nurse's backup (R8) or when the system
  finds no nurse (R17).
- **Kept**: the doctor on duty's take-over of D-131 / D-167 (an Urgent case not acknowledged `doctor_after_min` after
  creation, or while no nurse is present) still applies.

## R6 — "Pass to another doctor" (FR-045, prompt R6)

- **Decision**: only the doctor named on a "Doctor on duty" or "Responsible doctor" row, before he takes it over; the
  case moves at once to the next doctor step of R5 with his name as `assigned_by`; no free-text reason. 403 when the case
  is not given to him, 409 when it is no longer Not viewed / Viewed.

## R7 — Who the system reassigns to (prompt R7)

- **Decision**: the nurse present with the lowest load (BR-023 order) other than the head nurses, the nurse holding the
  case and the nurse who held it before; reason "Reassigned".

## R8 — A lone nurse (A7 c, prompt R8, refined)

- **Decision**: at step (a), when no backup nurse is found, the holder is present and no other nurse is present (the head
  nurse counts as another nurse), the doctor on duty is the backup (reason "Doctor on duty"). When the holder herself is
  not present yet (a nurse on the roster, R14), there is no backup: her absence past the grace moves the case (BR-027).

## R9 — Load in points and the cap (A4, prompt R9)

- **Decision**: load = the sum of RESPONSE_RULE.`load_weight` of the levels of her open cases (Not viewed and Viewed, as
  D-167 R8). A nurse whose load is at or above STAFF.`max_load` is skipped; "over the cap" (banner, assign form) when it
  is above. The level is the one every list shows (`queue.level_of`).

## R10 — Lateness on the roster page (L4, prompt R10)

- **Decision**: a nurse who started after `checkin_grace_min` shows "Present, {n} min late" ({n} = minutes from the start
  of her time on shift to her On row). Nothing new is stored.

## R11 — End shift (A8, prompt R11, refined)

- **Decision**: her open cases go, by BR-023, to a nurse present, else (not Urgent) to a nurse on the roster (R14), else
  to nobody with her note — the first nurse present or on the roster gets it with the note; an Urgent case goes on to
  the doctor on duty at once (its "Shift end" row keeps the note in the history). Refused (409, "Nobody can take over your
  cases now. Tell the head nurse.") only when she holds an open case **and** no other nurse is present or on shift now
  **and** none is on shift at the end of her time on shift.
- **Refinement**: "she holds an open case" — with none there is nothing to hand over.

## R12 — Seed (prompt R12, changed in phase 2)

- See `docs/build/build-log.md`, phase 2: the head nurse gives C9 / C10 back to B at 09:56 / 09:57, after the doctor
  steps, so the seed history keeps every new limit and B holds both at 10:00 inside her 5 minutes.

## R13 — `max_load` (prompt R13)

- **Decision**: STAFF.`max_open_cases` is renamed `max_load` (phase 2). The code reads only `max_load`.

## R14 — A nurse on the roster (A2)

- **Decision**: "on the roster" = on shift at that time, has not started this time on shift, not Away or Off, and not yet
  past `checkin_grace_min`. Only when no nurse is present, a case that is **not Urgent** goes to one of them by the same
  order as BR-023 (her nurse, least loaded, most recent, name; the head nurse only when she is the only one). A case that
  waits with nobody goes to the first nurse present, or (not Urgent) on the roster, at the first moment one is — a shift
  start, the end of an Away / Off row, a start of shift.

## R15 — The nurse's windows

- **Decision**: while the anchor is the creation: (a) not acknowledged `take_within_min` after the current assignment →
  a backup (R8), once per case; (b) not handled `act_within_min` after the creation → back to the head nurse (R17). After
  a restart (R3): the nurse the move gave it to must acknowledge it within `take_within_min` and handle it within
  `act_within_min` of the move, else it goes back to the head nurse (R17). A later "Handed back" keeps the anchor (no
  new clock, prompt R3).

## R16 — The head nurse's window (A6)

- **Decision**: a case that reached the head nurse ("Late" to her) must be given on (a "Head nurse" row) or handled within
  `take_within_min` of that row, else the system reassigns it (R17). Acknowledging does not count. A case she gives to
  herself starts her clock like any other nurse's (R15); when it runs out, the system reassigns it.

## R17 — "Back to the head nurse", and the system

- **Decision**: back to the head nurse present ("Late") when she is not the nurse holding it; otherwise, and when her own
  window passes, the system decides: an Urgent case goes to the doctor on duty ("Doctor on duty"), else to every doctor
  ("All doctors"); a case that is not Urgent is reassigned by R7 ("Reassigned"), else goes to the doctor on duty, else to
  every doctor.
- **Replaces**: `assign.doctor_answers` of D-167 (the doctor on duty answered without a row); `accountable` now names the
  holder, a doctor included.

## R18 — A nurse who comes while a doctor has the case (A3)

- **Decision**: when the doctor steps of a case began while no nurse was present (an Urgent case created, handed over at
  a shift end or left by an absence with nobody there), the first nurse present before a doctor takes it over gets it
  ("New case", a restart — R3). When they began while nurses were present (R8, R17), the case stays with the doctors; the
  head nurse can still assign it and, at "All doctors", a nurse can take it.

## R19 — What goes

- **Decision**: `actions.START_FIRST`, the "not started" block, POST `/presence` `action=start`, the header button and its
  notice, and `assign.doctor_answers`. The D-168 labels stay in the label reference (owner Chi) unused, with a build-log
  note.

## R20 — Existing tests

- **Decision**: tests of D-167 / D-168 that encode the old limits (Urgent 10, High 15 / 30, Routine 30 / 120), the click,
  the cap of 8 open cases, the old seed history of C9 / C10 or `doctor_answers` are rewritten to the new rules, with the
  rule they test kept; each is listed in the build log.
