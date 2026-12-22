# Research: CLI roster page and start of shift (D-168)

Every decision below reads the spec snapshot (`spec.md`, spec-CLI v1.14.0) and the data of phase 2. Q1 – Q7 of
`docs/build/prompt-roster-checkin.md` were approved by the user on 20/12/2026 and are built as the spec states them.
R9 was confirmed by the user on 20/12/2026 (head nurse only). No `[NEEDS CLARIFICATION]` of spec §10 is resolved here.

## R1 — Who is present (BR-025 as amended)

- **Decision**: `assign.present(conn, staff_id, when)` = a nurse, on shift at `when` (`duty.on_shift`, BR-019), with an
  STAFF_PRESENCE row `On` covering `when` (`since <= when` and `until` empty or after `when`), and no `Away` or `Off`
  row covering `when`. `assign.presence()` keeps returning the covering Away / Off row (header, Away / back), and a new
  `assign.started(conn, staff_id, when)` returns the covering On row.
- **Rationale**: one function decides presence, so BR-023 (choose), BR-024 (backup, head nurse), BR-026 (cap),
  `actions.assign` (target must be present), `queue.workload` and `queue.takeover_due` ("no nurse present") follow the
  amended rule without their own change. Phase 2 made `presence()` read only Away / Off rows for this reason.
- **Alternatives considered**: a `started` flag on STAFF (rejected in Q2: one row per start keeps the history and needs no
  reset at the end of a shift); counting a nurse present until the grace ends (rejected: the spec says present only from
  "Start shift").

## R2 — Her time on shift: start, end and grace

- **Decision**: `duty.shift_start(conn, staff_id, when)` mirrors `duty.shift_end`: the start of the stretch of her shifts
  that covers `when` (a day shift followed at once by a night shift is one stretch, BR-025), with the
  `checkin_grace_min` of the STAFF_SHIFT row that begins it; None when she is not on shift or her shifts never begin
  within a week (the demo nurse). The grace is read from that row only.
- **Rationale**: the On row must last "until the end of her time on shift" (spec §6), and BR-027 counts the grace "after
  the start of her time on shift"; both ends of the same stretch come from one walk over STAFF_SHIFT.
- **Alternatives considered**: per STAFF_SHIFT row (a nurse working day + night would have to start twice, and the demo
  nurse on the live demo would lose her start at 19:00).

## R3 — "Start shift" (FR-044)

- **Decision**: `assign.start_shift(conn, staff_id, now)`: 404 unknown staff; 403 a doctor ("Only a nurse can do this");
  403 not on shift ("You are not on shift: you can only view cases"); 409 an On row already covers now ("You have already
  started your shift") or an Off row covers now ("You have already ended this shift"). Otherwise one On row: `since` =
  now, `until` = `duty.shift_end(now)` (empty when None). Then `settle_all(now)`, so a case nobody holds reaches her at
  once (BR-023). Route: the existing `POST /staff/{id}/presence` with `action=start` (contract), redirect 303 to the page
  she came from.
- **Rationale**: the presence route already carries Away / back and the redirect rule; one more action keeps the
  contract small.
- **Alternatives considered**: a separate route `/start-shift` (one more route for the same form); writing the On row on
  sign-in (rejected by D-168: signing in to look is not starting work).

## R4 — Before the start she can only look (BR-025, BR-014, BR-015)

- **Decision**: `actions._on_shift()` (the gate of take, acknowledge, view, guidance, escalate, close, hand back) =
  on shift and started and not Off; before the start the action is refused 403 "Start your shift first". Away keeps
  acting as today. `staff_info()` adds `started` (bool), `shift_began` (datetime) and `late_min` (int or None); `on_duty`
  stays "on shift" so the header can show "Start shift"; the end-shift reminder of D-134 shows only once she started.
- **Rationale**: BR-025 "treated as off shift for every action"; the head nurse's target check already uses `present`
  (R1).
- **Alternatives considered**: letting her act before the start (then a case she takes could move away at the grace,
  BR-027).

## R5 — Away and End shift need a start (FR-041 note)

- **Decision**: `assign.away()` and `assign.end_shift()` refuse with 409 "Start your shift first" when no On row covers
  now; "I'm back" is unchanged (an Away row implies a start). The header shows "Step away" / "End shift" only once she
  started.
- **Rationale**: spec §5.1 FR-041 "409 before she has started her shift".

## R6 — End shift ends the start

- **Decision**: in the same transaction as the Off row, `end_shift` sets the covering On row's `until` to now (at least
  one minute after its `since`, as `back()` does for `ck_presence_order`). The demo nurse keeps the D-167 answer: End
  shift 409, her shifts never end within a week.
- **Rationale**: spec §6 Staff Presence ("set to the time of End shift when she ends it"); the seed checks the same.

## R7 — Absent past the grace (BR-027)

- **Decision**: one more step in `assign._due` for a case held by a nurse: at `t = max(since, shift_start + grace)`,
  where `since` is the case's latest assignment and `shift_start` / `grace` come from R2 at that time, if she is on shift
  at `t` within the same stretch and no On or Off row covers `t`, the case moves at `t` to a nurse present by BR-023
  (excluding her; the head nurse only when alone), or to nobody (`staff_id` empty) when no nurse is present — reason
  "Absent". It sorts with the other due steps of the case by time and is written once (after the move she no longer
  holds it). A nurse who starts later keeps nothing back.
- **Rationale**: lazy and idempotent like BR-024 (no background job, the hosted demo sleeps); a case assigned to her
  while she was not started cannot happen any more (R4), so this step is the safety net of BR-027 — for a case from her
  previous stretch that no page read, or data written before D-168.
- **Alternatives considered**: moving at read time instead of at `t` (the history would show the reading time, not when
  she became absent).

## R8 — A case nobody holds reaches the first nurse who starts

- **Decision**: `_first_present` also tries the `since` of every On row in the window, next to shift starts and the
  ends of Away / Off rows.
- **Rationale**: with BR-025 amended, the first moment a nurse is present is her start, not the start of her shift.

## R9 — Who sees the absent nurse in the banner — **confirmed by the user 20/12/2026**

- **Decision**: BR-027 as written — the head nurse present sees one banner line per absent
  nurse; everybody sees it on the roster page (R12). At night (no head nurse) nobody gets the banner line.
- **Alternative rejected by the user**: also the doctor on duty when no head nurse is present, as BR-018 / BR-026 do
  for "over the cap".

## R10 — Banner line

- **Decision**: `assign.absent_nurses(conn, now)` → for each nurse on shift with no On and no Off row covering now and
  `now >= shift_start + grace`: `{staff_id, full_name, late_min}` with `late_min` = minutes since the start of her time
  on shift. `queue.urgent_summary` adds `absent` for the head nurse present; `staff_base.html` shows
  "{name} has not started the shift ({n} min late)". The banner shows when this list is not empty, like "over the cap".
- **Rationale**: BR-027, US-7 scenario 4; the label exists in the group of D-168.

## R11 — Roster page route and access (FR-043, Q1)

- **Decision**: `GET /staff/{id}/roster`, every staff member (nurse, head nurse, doctor), the D-107 session check as
  every `/staff/{id}/…` page; nav item "Roster" in `staff_base.html` (`nav="roster"`). The page runs no action and writes
  nothing — not even `settle_all`, so opening it twice changes no row.
- **Rationale**: Q1 (every staff member); FR-043 "writes nothing".
- **Alternatives considered**: nurses only (Q1 rejected it); settling before display (would write on a read-only page).

## R12 — Roster content (FR-043, US-6)

- **Decision**: `roster.week(conn, now)` → the Monday – Sunday of the week containing `now`; rows = the distinct
  (start_time, end_time) pairs of STAFF_SHIFT ordered by start time ("07:00 – 19:00", "19:00 – 07:00"); each cell lists
  the nurses whose row has that ISO weekday and those times, by name, the head nurse marked ("Head nurse"); today's column
  marked ("Today"); a night shift sits under the weekday it starts; an empty cell says "No nurse on this shift".
  `roster.now(conn, now)` → each nurse on shift now (`duty.nurses_on_shift`) with her state: Off covers now → "Ended the
  shift"; no On row covers now → "Not started", or "Not started, {n} min late" once past the grace; Away covers now →
  "Away since {time}"; else "Present"; her open cases "{n}/{max} open cases" (`assign.open_cases`, Not viewed + Viewed,
  R8 of D-167); and "Doctor on duty: Dr. {name}" or "No doctor on duty" (`duty.doctor_on_duty`). No mother's name, id or
  case on the page.
- **Rationale**: US-6 scenarios 1 – 3; labels of the D-168 group and the weekday labels of D-80.

## R13 — Demo and seed (Q6)

- **Decision**: no code writes a start for anybody. At the seed NOW (27/09 10:00) B, the head nurse and S06 started at
  07:00 (seed, phase 2), so every demo and test at NOW keeps its nurses present. The demo nurse of `persona.py` has no
  start: on the live demo she clicks "Start shift"; until then new cases have no holder and BR-018 names who answers.
  Her persona cases ("Taken") stay with her: BR-027 never applies to her (R2).
- **Rationale**: Q6 approved; D-168 "on the live demo the demo nurse clicks".

## R14 — Existing tests

- **Decision**: a set-up that needs a nurse present other than B, the head nurse or S06 at NOW (a nurse put on the day
  shift by a test, Lê Thị Hạnh at night, the demo nurse) calls a new helper `tests/cli_helpers.start_shift(db, staff,
  at)` that inserts the On row as FR-044 does; the purpose and the assertions of each test stay the same. Tests that
  check the absence of a start (header button, 403 / 409) are new.
- **Rationale**: Phase 4 rule of the prompt: "every existing D-167 test still passes (update set-ups to check nurses in
  where the rule now needs it, keeping each test's purpose)".

## R15 — A database file kept by the demo server before phase 2

- **Decision**: `mb360.server` keeps its data in `.local/mb360-app.sqlite` and builds it again only when the schema has
  a table the file lacks (`db.schema_tables()`). D-168 adds a column and changes two CHECKs but no table, so a file built
  before phase 2 would be kept and fail on the first "Start shift". The check compares the schema's text of each table
  (`sqlite_master.sql`) instead of the table names only, and sets an old file aside as today (`.old`).
- **Rationale**: the hosted demo starts from fresh data at every deploy, but a teammate's local server would break
  silently; the same guard then covers any later column change.
- **Alternatives considered**: telling the team to delete the file by hand (easy to forget).
