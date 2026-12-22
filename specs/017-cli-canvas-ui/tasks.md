---
description: "Tasks: the rest of the design canvas and the screens of D-163 (D-164)"
---

# Tasks: the rest of the design canvas and the screens of D-163 (D-164)

**Input**: `specs/017-cli-canvas-ui/` — plan.md, spec.md (v1.17.0), research.md (R1 – R9), data-model.md,
contracts/http-routes.md, quickstart.md. **Tests**: required, each before its code.

## Phase 1: Setup

- [X] T001 Run `start_feature.py --check`, `generate_seed.py --check`, `check_data_model.py` and the full suite before and after
- [X] T002 Add the D-164 labels to `docs/ui-label-reference.md`

## Phase 2: Rules (tests first)

- [X] T003 [P] Tests: reminder schedule (BR-029), deadline and "Due soonest" (R4), amber point (R5), replay writes no move (R8) in `tests/unit/test_cli_canvas_ui.py`
- [X] T004 `assign.reminders`, `assign.limit`, `settle` while replaying in `app/mb360/cli/assign.py`; sort and time left in `app/mb360/cli/queue.py`

## Phase 3: Screens (tests first)

- [X] T005 [P] Tests: menu by role, nurse list of her cases, "To handle", reminders on the page, assign page, head nurse Overview line, roster cards, doctor owner and given-away page, nurse notifications, no "Hand back" in `tests/integration/test_cli_canvas_ui.py`
- [X] T006 Routes and templates: `cli/routes.py`, `cli/notices.py`, `staff_base.html`, `cases.html`, `case.html`, `staff_assign.html`, `staff_dashboard.html`, `staff_roster.html`, `staff_notices.html`, `staff_given.html`
- [X] T007 Page script and style: reminders, Undo, sound prompt in `static/staff.js`; `static/staff.css`
- [X] T008 Adapt the earlier tests that read the old menu, tabs or "Hand back"

## Phase 4: Polish

- [X] T009 Check the script in Chromium; build-log entry in `docs/build/build-log.md`
