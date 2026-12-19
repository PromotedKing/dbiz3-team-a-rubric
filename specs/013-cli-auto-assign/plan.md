# Implementation Plan: CLI automatic case assignment (D-139)

**Branch**: `trung/auto-assign` | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-CLI.md` v1.13.0)

**Input**: Feature specification from `specs/013-cli-auto-assign/spec.md`

## Summary

Build **US-5** of spec-CLI v1.13.0: every new case is given at once to one nurse who is present (BR-023, BR-026), she
acknowledges it ("Acknowledge", FR-039), and a case nobody acknowledges moves by itself — once to a backup nurse after
`take_within_min`, then to the head nurse (or the doctor on duty answers for it) after `act_within_min` from creation
(BR-024, FR-040). Nurses mark themselves Away / back and end their shift with a three-part handover note per open case
(BR-025, FR-041); the case page lists every assignment (FR-042). Amended rules BR-014, BR-015, BR-017 – BR-020 and
BR-022 change the existing "Take case" / "Assign" / "Hand back" / doctor take-over code so that each of them writes a
CASE_ASSIGNMENT row. Technical approach: same project and stack as `specs/001-alr-core/plan.md` and
`specs/002-cli-core/plan.md`; one new module `app/mb360/cli/assign.py` holds the rules; moves are worked out lazily and
idempotently when a page or an action reads a case — no background job, no new package.

## Technical Context

**Language/Version**: Python 3.11+ (uv) — unchanged

**Primary Dependencies**: FastAPI, Jinja2, python-multipart, Uvicorn; tests pytest, httpx — unchanged, no new package

**Storage**: SQLite built from `data/schema/schema-MB360.sql` + `data/seed/*.csv`. Tables STAFF_PRESENCE and
CASE_ASSIGNMENT and column STAFF.`max_open_cases` already exist (phase 2, commit `3db4ece`: 30 tables, 175 rows); this
slice adds no table or column

**Testing**: pytest — unit tests for `assign.py` with a fixed clock (`tests/cli_helpers.py` NOW = Sunday 27/09/2026
10:00), integration tests through the HTTP layer, seed tests already updated in phase 2

**Target Platform**: local laptop (Windows, macOS) and the hosted demo (`mb360.server`, live Vietnam time)

**Project Type**: web application (same single project)

**Performance Goals**: demo scale (7 seed staff + 2 demo staff, about 10 open cases); working out the moves of every open
case on each clinical-web request stays well under 50 ms

**Constraints**: limits only from RESPONSE_RULE (BR-017, never in the code); thresholds only from THRESHOLD_RULE; the
word "Alert" stays on the mother's S-028 only; no background job (BR-024); doctor board stays "Escalated to doctor" and
"Resolved" only (D-114); `data/` is read-only in this slice; no `[NEEDS CLARIFICATION]` of spec §10 (Q28 – Q35) is
resolved here — the team's working assumptions G1 – G7 are built as written in the spec

**Scale/Scope**: 1 user story (US-5, 5 scenarios), 5 new FRs (FR-038 – FR-042), 4 new BRs, 7 amended BRs; pages
touched: S-061 list, S-064 case page, the shared clinical header and banner, the head nurse's "Assign cases" page

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Status |
|---|---|---|
| I. The spec is the source of truth | Requirements only from `specs/013-cli-auto-assign/spec.md` (snapshot checked with `start_feature.py --check`); data from `data/` as committed in phase 2. Where the spec leaves a choice open, research.md records the reading chosen; the three readings R6, R7, R8 were confirmed by the user on 19/12/2026 | PASS |
| II. Business rules are test-first | Every rule BR-023 – BR-026, the amended BR-014, BR-015, BR-017 – BR-020, BR-022 and the 5 scenarios of US-5 get a test written and seen failing before the code (tasks.md marks each test task before its code task) | PASS (to enforce in tasks.md) |
| III. Thin vertical slices | One story (US-5) end to end: rules, pages, demo data; done when the full suite passes and quickstart.md runs from a clean clone | PASS |
| IV. Synthetic data and no secrets | Seed staff and the demo persona only; no password, no key | PASS |
| V. Humans approve every change | Branch `trung/auto-assign`; the agent stops after each phase and shows the diff; push and pull request only when the user says so | PASS |

Post-design re-check: PASS — no table, column, package or service added; one new module and four new routes.

## Project Structure

### Documentation (this feature)

```text
specs/013-cli-auto-assign/
├── spec.md              # snapshot of specs/spec-CLI.md v1.13.0 (never edited by hand)
├── plan.md              # this file
├── research.md          # R1 – R12: how each rule is built (R6 – R8 confirmed by the user)
├── data-model.md        # the tables this slice reads and writes, the derived "holder", state of an assignment
├── quickstart.md        # run and validate
├── contracts/http-routes.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
app/mb360/
├── cli/
│   ├── assign.py          # NEW — BR-023 – BR-026, FR-038 – FR-042: present, choose, record, settle (lazy moves),
│   │                      #       acknowledge, away / back / end shift, history
│   ├── actions.py         # holder() = claimed_by after settle; take / assign / hand_back / take_over write
│   │                      #   CASE_ASSIGNMENT through assign.record; first action = acknowledge (BR-024)
│   ├── duty.py            # unchanged API; `present` lives in assign.py (BR-025 adds STAFF_PRESENCE to BR-019)
│   ├── queue.py           # open = Not viewed / Viewed; banner: assigned-to-me not acknowledged, over the cap,
│   │                      #   step (b) cases; takeover_due reads "not acknowledged" (BR-020)
│   ├── case_detail.py     # timeline and assignment history (FR-042)
│   └── routes.py          # settle on every request; acknowledge, away, back, end-shift routes
├── alr/cases.py           # open_case / open_chatbot_case call assign.assign_new in the same transaction (FR-038)
├── kpi.py                 # "time to take" = first acknowledgement or Viewed (claimed_at is now the assignment time)
├── persona.py, demo_clinical.py   # demo cases get their CASE_ASSIGNMENT rows
└── templates/
    ├── staff_base.html    # header: Away / I'm back / End shift; Urgent pop-up with "Acknowledge" (FR-039)
    ├── staff_end_shift.html   # NEW — one handover form per open case (FR-041)
    ├── case.html          # "Assigned to: {name}", Acknowledge, "Take case" only when nobody holds it, history
    ├── cases.html, staff_assign.html   # names, "over the cap"
tests/
├── unit/test_cli_assign.py            # NEW — rules with a fixed clock
├── integration/test_cli_auto_assign.py  # NEW — pages and routes (US-5 scenarios)
└── existing CLI tests updated where they assumed free seed cases (test_cli_claim.py, test_cli_duty.py,
    test_display_name_s06.py, test_cli_queue_page.py, …)
```

**Structure Decision**: one module `cli/assign.py` next to `duty.py`, called by `alr/cases.py` on creation and by
`routes.py` / `actions.py` before every read or write of a case. `actions.py` keeps the status machine; assignment rows
are written only through `assign.record`, so CARE_CASE.`claimed_by` / `claimed_at` always copy the latest
CASE_ASSIGNMENT row (data model N8).

## Complexity Tracking

| Item | Why it matters | What the plan does until it is answered |
|---|---|---|
| R6 — "Hand back" when no other nurse is present | BR-019 (D-139) says hand back assigns "to another nurse present"; the schema allows a row with no nurse only for New case and Shift end | **Confirmed 19/12/2026:** "Hand back" is shown and accepted only when another nurse is present; otherwise 409 "No other nurse is present to take this case" and she keeps it |
| R7 — which assignments step (b) of BR-024 applies to | Read literally, a case reassigned at a shift end long after its creation would move to the head nurse at once | **Confirmed 19/12/2026:** step (a) once per case; step (b) only while no assignment of the case was ever acknowledged |
| R8 — "open cases" of a nurse | BR-023 (fewest), BR-026 (cap) and BR-025 (End shift) count "open cases" | **Confirmed 19/12/2026:** Not viewed and Viewed only — escalated cases are the doctor's (D-122, the existing `queue.late`), as the end-of-shift reminder of D-134 already counts |
| §10 Q28 – Q35 (G1 – G7) | Working assumptions, not answers from nurses | Built as the spec states them; every limit read from RESPONSE_RULE (Pending SME) |
| Items of `docs/build/prompt-auto-assign.md` that predate the 9 decisions | "clocked-in nurse", "not started 15 min after shift start" | Not built: decision 1 removed "Start shift" (BR-025: on the roster = present) |
| Mobile push / SMS for the Urgent pop-up | Out of the MVP (ALR-03) | The pop-up lives in the clinical web only |
