# Implementation Plan: CLI case assignment rules after the flow review (D-162, part A)

**Branch**: `trung/auto-assign` | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-CLI.md` v1.15.0)

**Input**: Feature specification from `specs/015-cli-assign-rules/spec.md`; the decisions A1 – A9 and readings R1 – R13 of
`docs/build/prompt-assign-rules.md`

## Summary

Change the automatic assignment of D-160 / D-161 to the rules the team chose in its flow review of 20/12/2026 (D-162,
proposed): the start of shift is recorded at a nurse's first clinical-web request or action (FR-044 as amended — no
"Start shift" button, never refused); with no nurse present a case that is not Urgent goes to a nurse on the roster, an
Urgent one to the doctor on duty, then the responsible doctor or every doctor, with "Pass to another doctor" (BR-023,
BR-024, FR-045); the load of a nurse counts in points by level against `max_load` (BR-026); an acknowledged case nobody
handles still moves; the head nurse has a window too, and the system reassigns when she is not there or lets it pass;
the clock starts again for a nurse who gets a case from the head nurse, the system, a shift end or an absence; the
doctor on duty backs up a lone nurse; End shift is refused only when nobody can take her cases (BR-025). Technical
approach: same project and stack as `specs/013-cli-auto-assign/plan.md` and `specs/014-cli-roster-checkin/plan.md`; every
rule stays in `app/mb360/cli/assign.py` as lazy, idempotent steps of `assign.settle` (no background job — part B); one new
doctor action in `cli/actions.py`; no new package, table or service.

## Technical Context

**Language/Version**: Python 3.11+ (uv) — unchanged

**Primary Dependencies**: FastAPI, Jinja2, python-multipart, Uvicorn; tests pytest, httpx — unchanged, no new package

**Storage**: SQLite built from `data/schema/schema-MB360.sql` + `data/seed/*.csv`. Phase 2 (commit `72457fe`) already
added RESPONSE_RULE.`load_weight`, STAFF.`max_load` (replacing `max_open_cases`), the reasons "Reassigned", "Doctor on
duty", "Responsible doctor", "All doctors", the grace 10 and the new seed history of C9 / C10 (30 tables, 211 columns,
186 rows). This slice adds no table or column

**Testing**: pytest — unit tests for `assign.py`, `actions.py`, `queue.py`, `roster.py` with the fixed clock of
`tests/cli_helpers.py` (NOW = Sunday 27/09/2026 10:00); integration tests through the HTTP layer

**Target Platform**: local laptop (Windows, macOS) and the hosted demo (`mb360.server`, live Vietnam time)

**Project Type**: web application (same single project)

**Performance Goals**: demo scale (5 seed nurses, 3 doctors, the demo nurse and doctor, about 10 open cases); the extra
steps of `settle` and the load in points stay well under 50 ms a request

**Constraints**: limits and weights only from RESPONSE_RULE, the cap from STAFF.`max_load`, the grace from
STAFF_SHIFT.`checkin_grace_min`, thresholds from THRESHOLD_RULE — never a number in the code (AGENTS.md rule 7, BR-017);
no background job (part B); "Alert" is not used; no `[NEEDS CLARIFICATION]` of spec §10 (Q29, Q32, Q36 – Q39) is
resolved; labels only from `docs/ui-label-reference.md` (group "Assignment rules 20/12 (proposed D-162)" and earlier);
`data/` is read-only in this slice

**Scale/Scope**: FR-044 amended, new FR-045, BR-023 – BR-027 amended (BR-017, BR-020 notes); pages touched: the shared
clinical header and banner, the case page (doctor: "Pass to another doctor"; history: four new reasons), the head nurse's
"Assign cases" page (points), the roster page (points, lateness), End shift (refusal)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Status |
|---|---|---|
| I. The spec is the source of truth | Requirements only from `specs/015-cli-assign-rules/spec.md` (snapshot checked with `start_feature.py --check`) and the decisions A1 – A9 of the prompt; where the spec leaves a choice open, research.md records the reading chosen (R1 – R13 of the prompt, refined, and R14 – R20 new), for Trung to review at the end (his instruction of 20/12/2026: one run, one review) | PASS |
| II. Business rules are test-first | Every amended rule gets a test written and seen failing before the code (tasks.md orders each test task before its code task) | PASS (to enforce in tasks.md) |
| III. Thin vertical slices | US-A1 (start of shift) first, end to end; then load in points, the nurse-side windows, the doctor steps, End shift and the pages; the full suite passes at the end of each | PASS |
| IV. Synthetic data and no secrets | Seed staff and the demo persona only; no password, no key | PASS |
| V. Humans approve every change | Branch `trung/auto-assign`; commits stay in the container; the full diff and the list of readings go to Trung before any patch or push (his instruction of 20/12/2026) | PASS |

Post-design re-check: PASS — no table, column, package or service added; one new action and route (FR-045).

## Project Structure

### Documentation (this feature)

```text
specs/015-cli-assign-rules/
├── spec.md              # snapshot of specs/spec-CLI.md v1.15.0 (never edited by hand)
├── plan.md              # this file
├── research.md          # R1 – R20: how each rule is built
├── data-model.md        # what this slice reads and writes; the moves of a case, as a table
├── quickstart.md        # run and validate
├── contracts/http-routes.md
└── tasks.md
```

### Source Code (repository root)

```text
app/mb360/
├── cli/
│   ├── assign.py          # check_in (R1); expected nurses and the roster fallback (R14); load in points (R9);
│   │                      #   place a case: nurse present, nurse on the roster, doctor on duty, every doctor (R5);
│   │                      #   _due rewritten: anchor and windows (R2 – R4, R15), head nurse window (R16), system
│   │                      #   reassignment (R7, R17), doctor steps and the nurse who comes (R5, R18); End shift (R11)
│   ├── actions.py         # START_FIRST removed; every action checks the nurse in first; pass_on (FR-045, R6);
│   │                      #   take over by the doctor a case is given to (R5); accountable without doctor_answers
│   ├── queue.py           # given_to(): cases given to a doctor (R5); takeover_due without doctor_answers; workload and
│   │                      #   over-cap in points (R9); the backup countdown follows the new windows
│   ├── roster.py          # points; "Present, {n} min late" (R10)
│   ├── notices.py         # a doctor's notifications include the cases given to him
│   └── routes.py          # staff(): check-in before the due moves (R1); roster page checks in too (R1); POST
│                          #   /presence action=start removed; POST /cases/{id}/pass-on (FR-045)
└── templates/
    ├── staff_base.html    # no "Start shift" button or notice; over-cap in points
    ├── case.html          # "Pass to another doctor"; doctor's caption; history reasons (phase 2)
    ├── staff_assign.html  # points per nurse
    └── staff_roster.html  # points; lateness of a nurse who started late
tests/
├── cli_helpers.py                         # helpers: give a case to a doctor; a nurse on shift without a start
├── unit/test_cli_assign_rules.py          # NEW — D-162 rules with a fixed clock
├── integration/test_cli_assign_rules.py   # NEW — pages and routes (check-in, pass on, points, End shift)
└── existing CLI tests (D-160, D-161) rewritten where they encode the old limits, the click, the cap 8 or the
    old seed history (research R20)
```

**Structure Decision**: every rule about who holds a case stays in `assign.py` (`_due` and the functions it calls), so
pages and actions keep reading `CARE_CASE.claimed_by` and the latest CASE_ASSIGNMENT row; `actions.py` only adds the
check-in, the doctor's pass-on and the take-over by the doctor a case is given to.

## Complexity Tracking

| Item | Why it matters | What the plan does until it is answered |
|---|---|---|
| §10 Q29, Q32, Q39 every number (limits, weights, cap) | Team draft from the flow review, Pending SME | Read from RESPONSE_RULE and STAFF only; the seed says Pending SME |
| §10 Q39 (3) a channel outside the system | Nobody may take an Urgent case over | The case stays with "All doctors" and in every doctor's banner; nothing outside the system is called |
| Part B — reminders every 5 / 10 min, a background timer, the mother's message | The lazy moves fall due only when someone opens the clinical web | Out of this slice (A9); the moves are written with the time they fell due, as before |
| Part C — roster editing, doctors' roster and "Busy", backup head nurse, 3 × 8 h, two nurses per shift | Scope change for Trung | Out of this slice (A9) |
| A doctor who never opens the clinical web | A case given to him waits in his banner only | His limit moves it on (R5); step 3 waits for the hospital |
