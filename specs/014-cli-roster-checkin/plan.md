# Implementation Plan: CLI roster page and start of shift (D-161)

**Branch**: `trung/roster-checkin` | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-CLI.md` v1.14.0)

**Input**: Feature specification from `specs/014-cli-roster-checkin/spec.md`

## Summary

Build **US-7** (P1) and **US-6** (P2) of spec-CLI v1.14.0. US-7: a nurse whose shift has begun clicks "Start shift"
(FR-044); she is present — given new cases, a backup, allowed to act — only from then on (BR-025 as amended). A nurse who
has not started her shift `checkin_grace_min` after it began is absent: each open case she holds moves to a nurse present
with reason "Absent", and the head nurse sees her in the banner (BR-027). Away and End shift need a started shift; End
shift ends it. US-6: a read-only roster page (FR-043) — the week grid of STAFF_SHIFT and a "Working now" panel with each
nurse's state, her open cases against her cap, and the doctor on duty. Technical approach: same project and stack as
`specs/013-cli-auto-assign/plan.md`; the presence rules stay in `app/mb360/cli/assign.py`, the time-on-shift helpers in
`cli/duty.py`, one new read-only module `cli/roster.py`; the move of BR-027 is one more lazy, idempotent step of
`assign.settle` — no background job, no new package.

## Technical Context

**Language/Version**: Python 3.11+ (uv) — unchanged

**Primary Dependencies**: FastAPI, Jinja2, python-multipart, Uvicorn; tests pytest, httpx — unchanged, no new package

**Storage**: SQLite built from `data/schema/schema-MB360.sql` + `data/seed/*.csv`. STAFF_SHIFT.`checkin_grace_min`,
STAFF_PRESENCE status `On` and CASE_ASSIGNMENT reason `Absent` already exist (phase 2, commit `53ade8d`: 30 tables,
210 columns, 180 rows; the seed starts B, the head nurse and S06 at 07:00 on 27/09). This slice adds no table or column

**Testing**: pytest — unit tests for `assign.py`, `duty.py`, `roster.py` with the fixed clock of `tests/cli_helpers.py`
(NOW = Sunday 27/09/2026 10:00); integration tests through the HTTP layer; seed tests already updated in phase 2

**Target Platform**: local laptop (Windows, macOS) and the hosted demo (`mb360.server`, live Vietnam time)

**Project Type**: web application (same single project)

**Performance Goals**: demo scale (5 seed nurses and 1 demo nurse, about 10 open cases); the roster page and the extra
step of `settle` stay well under 50 ms a request

**Constraints**: the grace only from STAFF_SHIFT.`checkin_grace_min`, limits only from RESPONSE_RULE, thresholds only from
THRESHOLD_RULE — never a number in the code; no background job (BR-024, BR-027); the roster page writes nothing and
shows no mother's data (FR-043); `data/` is read-only in this slice; no `[NEEDS CLARIFICATION]` of spec §10 (Q36 – Q38)
is resolved here; labels only from `docs/ui-label-reference.md` group "Roster and check-in 20/12 (proposed D-161)" and
earlier groups

**Scale/Scope**: 2 user stories (US-7 5 scenarios, US-6 3 scenarios), 2 new FRs (FR-043, FR-044), 1 new BR (BR-027),
BR-025 amended, notes on FR-034, FR-040, FR-041; pages touched: the shared clinical header and banner, a new roster page,
the head nurse's "Assign cases" page, S-064 assignment history (reason "Absent")

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Status |
|---|---|---|
| I. The spec is the source of truth | Requirements only from `specs/014-cli-roster-checkin/spec.md` (snapshot checked with `start_feature.py --check`); data from `data/` as committed in phase 2. Where the spec leaves a choice open, research.md records the reading chosen; the readings Q1 – Q7 were approved by the user on 20/12/2026, and R9 was confirmed by the user the same day | PASS |
| II. Business rules are test-first | BR-025 (amended), BR-027, FR-043, FR-044 and the 8 scenarios of US-6 / US-7 get a test written and seen failing before the code (tasks.md marks each test task before its code task) | PASS (to enforce in tasks.md) |
| III. Thin vertical slices | US-7 first, end to end (rule, header button, banner, demo), then US-6 (roster page); each is done when the full suite passes and quickstart.md runs from a clean clone | PASS |
| IV. Synthetic data and no secrets | Seed staff and the demo persona only; no password, no key | PASS |
| V. Humans approve every change | Branch `trung/roster-checkin`; the agent stops after each phase and shows the diff; push and pull request only when the user says so | PASS |

Post-design re-check: PASS — no table, column, package or service added; one new module (`cli/roster.py`), one new
page route, one new action on the existing presence route.

## Project Structure

### Documentation (this feature)

```text
specs/014-cli-roster-checkin/
├── spec.md              # snapshot of specs/spec-CLI.md v1.14.0 (never edited by hand)
├── plan.md              # this file
├── research.md          # R1 – R15: how each rule is built (R9 confirmed by the user)
├── data-model.md        # what this slice reads and writes; the states of a nurse in her time on shift
├── quickstart.md        # run and validate
├── contracts/http-routes.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
app/mb360/
├── cli/
│   ├── duty.py            # + shift_start(): when her time on shift began, and the grace of that shift (R2)
│   ├── assign.py          # present() = on shift + On row + no Away / Off (R1); start_shift (R3); away / end_shift
│   │                      #   need a start, end_shift closes the On row (R5, R6); _due: step "Absent" (R7);
│   │                      #   _first_present also tries each start of shift (R8); absent_nurses() (R10)
│   ├── actions.py         # _on_shift (the action gate) needs a start (R4); staff_info: started, shift_began
│   ├── queue.py           # urgent_summary: head nurse's line per absent nurse (R10)
│   ├── roster.py          # NEW — week grid and "Working now" panel, read-only (R11, R12)
│   └── routes.py          # POST /presence action=start (R3); GET /roster (R11)
├── persona.py             # demo nurse: no start row; on the live demo she clicks "Start shift" (R13)
├── db.py, server.py       # the demo server rebuilds a file whose tables differ from the schema, columns included (R15)
└── templates/
    ├── staff_base.html    # header "Start shift" + one-line notice; Away / End shift only once started; nav "Roster";
    │                      #   banner line "{name} has not started the shift ({n} min late)"
    ├── staff_roster.html  # NEW — the roster page (FR-043)
    └── case.html          # assignment history shows reason "Absent" (label exists)
tests/
├── cli_helpers.py                       # + start_shift(db, staff, at) for set-ups that need another nurse present
├── unit/test_cli_checkin.py             # NEW — BR-025 as amended, BR-027, FR-044 with a fixed clock
├── unit/test_cli_roster.py              # NEW — grid and panel (FR-043)
├── integration/test_cli_roster_checkin.py  # NEW — pages and routes (US-6, US-7 scenarios)
└── existing CLI tests updated only where a nurse other than the seed's started ones must be present (R14)
```

**Structure Decision**: who counts as present stays in one place, `assign.present()`, so BR-023, BR-024, BR-026, the
head nurse's form and `queue.takeover_due` follow the amended BR-025 without their own change; the action gate
`actions._on_shift` reads the same start. `roster.py` only reads, through `duty`, `assign` and `queue`.

## Complexity Tracking

| Item | Why it matters | What the plan does until it is answered |
|---|---|---|
| R9 — who sees "{name} has not started the shift" when no head nurse is present (the night shift) | BR-027 names only the head nurse present; at night the doctor on duty answers for cases with no holder (BR-018) but would not learn that the night nurse did not come | **Confirmed by the user 20/12/2026:** build as written (head nurse only; the roster page shows it to everyone). Not built: the doctor on duty when no head nurse is present |
| §10 Q36 grace minutes, early start | Team draft 15 min, Pending SME; "Start shift" only once the shift has begun | Read from STAFF_SHIFT; the button appears only on shift (FR-044: 403 before) |
| §10 Q37 Screen ID of the roster page | No mockup, no ID | Route and template named "roster"; the build log asks Chi for the ID |
| §10 Q38 an existing attendance record at Thu Cuc | Could replace the button | Built as a button (D-161) |
| The demo nurse works day and night every day | Her time on shift never begins or ends within a week | Her On row has an empty `until`; BR-027 never applies to her; End shift stays refused for her (as in D-160) |
| Mobile push / SMS | Out of the MVP (ALR-03) | The notice and the banner live in the clinical web only |
