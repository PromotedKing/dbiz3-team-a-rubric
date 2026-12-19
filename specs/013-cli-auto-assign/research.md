# Research: CLI automatic case assignment (D-139)

No new technology: the stack of `specs/001-alr-core` and `specs/002-cli-core` is reused. The research below settles how
each rule of spec-CLI v1.13.0 is built. R6 – R8 are readings of the spec that the user (Trung) confirmed on 19/12/2026.

## R1. Where the rules live

- **Decision**: one module `app/mb360/cli/assign.py`. `alr/cases.py` calls `assign.assign_new` after inserting the case
  and its first history row, before the caller commits (FR-038 "in the same transaction"). `actions.py` and `routes.py`
  call `assign.settle` before they read or change a case.
- **Rationale**: one place for BR-023 – BR-026; `actions.py` already holds the status machine and permissions.
- **Alternatives**: rules spread over `duty.py` and `actions.py` (harder to test as a whole); a database trigger (cannot
  read the roster and the time limits together).

## R2. Present (BR-025)

- **Decision**: `present(conn, staff_id, when)` = a nurse on shift by STAFF_SHIFT (`duty.on_shift`, BR-019) and no
  STAFF_PRESENCE row with `since <= when` and (`until` empty or `when < until`). Doctors are never "present" for BR-023.
- **Rationale**: BR-025 "A nurse is present when she is on shift, has not marked herself Away and has not ended her
  shift"; there is no "Start shift" (decision 1).

## R3. Choosing the nurse (BR-023, BR-026)

- **Decision**: `choose(conn, user_id, when, exclude)` among the nurses present, minus `exclude`:
  1. the nurse who holds an open case (R8) of the same mother;
  2. otherwise the fewest open cases; tie → the nurse who most recently held a case of this mother (latest
     CASE_ASSIGNMENT row of any case of the mother naming her), then by `full_name`.
  The head nurse is a candidate only when she is the only nurse present. A nurse at `max_open_cases` is skipped unless
  every candidate is at it; then the least loaded is chosen and the result is marked "over the cap" (derived later from
  her open count, nothing extra stored). No candidate → `None`.
- **Rationale**: BR-023 order as written; BR-026; working assumption G3, G4.

## R4. Recording an assignment (data model N8)

- **Decision**: `record(conn, case_id, staff_id, at, reason, by=None, note=None)` inserts one CASE_ASSIGNMENT row and
  sets CARE_CASE.`claimed_by` / `claimed_at` to its nurse and time (both empty when `staff_id` is None). Every writer
  (new case, late move, hand back, shift end, head nurse, take) goes through it.
- **Rationale**: the latest row and the two columns never disagree (N8, checked by the seed generator).

## R5. Lazy, idempotent moves (BR-024, BR-025, FR-040)

- **Decision**: `settle(conn, case_id, now)` works out, from the latest CASE_ASSIGNMENT row, the next event due at or
  before `now`, writes it **with the time it became due** (not the read time), and repeats until nothing is due:
  - holder present, assignment not acknowledged:
    (a) `assigned_at + take_within_min` → once per case, a backup (`choose`, excluding the holder and the head nurse),
        reason "Late"; no backup present → step (a) is skipped;
    (b) `created_at + act_within_min` → the head nurse present, reason "Late"; no head nurse present → no row: the
        doctor on duty answers for the case (`accountable`) and may take it over (BR-020).
    (a) and (b) stop for good once the head nurse has held or assigned the case (BR-015).
  - holder no longer on shift (her time on shift ended without "End shift") → at `duty.shift_end` of her stretch,
    `choose` among the nurses present then, reason "Shift end", no note (BR-025); the case history shows
    "no handover note".
  - nobody holds the case and a nurse is present → `choose` at the first such time, reason "New case" (BR-023: "the
    system assigns it as soon as a nurse is present").
  `settle_all(conn, now)` runs `settle` for every Not viewed / Viewed case; `routes.staff()` calls it once per request.
  Reading twice writes nothing the second time, because the latest row then has nothing due (FR-040 §5.1).
- **Rationale**: BR-024 "A due move is worked out and written when a page reads the case; no background job runs".
  Writing at the due time keeps the history true whenever the page is opened, and matches the seed (C9 moved at
  exactly 09:15).
- **Alternatives**: a scheduler thread (not allowed by BR-024, and the hosted demo sleeps); writing at the read time
  (history would depend on when someone happened to look).

## R6. Hand back with no other nurse present — confirmed 19/12/2026

- **Decision** (confirmed by the user): "Hand back" assigns at once by BR-023 excluding the nurse herself, reason "Handed back"
  (BR-019 amended). When no other nurse is present the button is hidden and the request is refused with 409; she keeps
  the case.
- **Why the user decided**: the spec says "to another nurse present" and is silent when there is none; the schema
  (phase 2) allows an empty nurse only for New case and Shift end.
- **Alternative**: let the case become free (no holder) — but BR-023 would give it straight back to her, the only nurse
  present.

## R7. Which assignments step (b) applies to — confirmed 19/12/2026

- **Decision** (confirmed by the user): step (a) applies once per case; step (b) applies only while no assignment of the case was ever
  acknowledged. A case handed over at a shift end, already acknowledged earlier, does not jump to the head nurse; its
  new nurse still gets step (a) if the case never used it.
- **Why the user decided**: BR-024 says "while the current assignment is not acknowledged … (b) `act_within_min` after
  the case was created", which, read literally, moves every reassigned old case to the head nurse at once.

## R8. "Open cases" of a nurse — confirmed 19/12/2026

- **Decision** (confirmed by the user): Not viewed and Viewed cases she holds. Escalated cases are the doctor's (D-122; `queue.late`
  already says so) and are not counted for BR-023 (fewest), BR-026 (cap) or BR-025 (handover note at End shift).
  `queue.workload` changes from "not Resolved" to this definition.
- **Why the user decided**: the spec says "open case" without defining it; today `workload` counts escalated cases too.

## R9. Acknowledge (FR-039, BR-024)

- **Decision**: `acknowledge(conn, case_id, staff_id, now)` — only the nurse the case is assigned to (403 otherwise,
  409 on an escalated or resolved case); sets `acknowledged_at` on the latest row and, when the case is Not viewed,
  records "Viewed" with its history row and the mother's notification (as `mark_viewed`). Her first action on the case
  (guidance, escalation, closing) acknowledges it too. "Take case" stays only for a case that nobody holds and writes a
  "Taken" row already acknowledged.
- **Rationale**: BR-014 and BR-024 as amended.

## R10. Who may act, who sees what (BR-014, BR-015, BR-020)

- **Decision**: `actions.holder()` = CARE_CASE.`claimed_by` after `settle` (the shift test moves into `settle`). The
  holder acts; other nurses read only (409 / 403 as today). The head nurse may reassign any open case ("Head nurse"
  row, `assigned_by`). The doctor on duty may take over (BR-020 amended): an Urgent case not acknowledged
  `doctor_after_min` after creation; a case of any level at step (b) while no head nurse is present; any Urgent case while
  no nurse is present. The take-over writes no CASE_ASSIGNMENT row (doctors hold no assignment); the case becomes
  "Escalated to doctor" as today.

## R11. Pages (FR-038 – FR-042)

- **Decision**: "Assigned to: {name}" on every list row and on the case page; "Acknowledge" for the assigned nurse;
  an Urgent case assigned to her and not acknowledged opens a `<dialog>` on every clinical-web page whose only way out
  is "Acknowledge" (FR-039; the existing `static/staff-urgent.js` opens it, no new library); header buttons "Step away" /
  "I'm back" / "End shift"; End shift page with three fields per open case (422 when one is missing); "Assignment
  history" block on the case page (FR-042); "over the cap" in the banner of the head nurse present, otherwise of the
  doctor on duty (BR-026). Labels from the 23 entries of `docs/ui-label-reference.md` group "Automatic assignment 19/12".
- **Rationale**: FR-038 – FR-042 §5.1; D-114 unchanged (the doctor's board keeps two columns).

## R12. Measures and demo data

- **Decision**: `kpi.py` "time to take" = from creation to the first acknowledgement or "Viewed", whichever is first
  (CARE_CASE.`claimed_at` is now the assignment time). `persona.py` writes a "Taken" CASE_ASSIGNMENT row wherever it set
  `claimed_by`; `demo_clinical.py` cases are created through `alr.cases`, so they are assigned like real ones (the
  replay keeps its own times).
- **Rationale**: FR-032 measures the time until a nurse takes the case; D-139 makes that the acknowledgement.
