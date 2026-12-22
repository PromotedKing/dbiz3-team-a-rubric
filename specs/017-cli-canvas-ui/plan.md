# Implementation Plan: CLI — the rest of the design canvas and the screens of D-163 (D-164)

**Branch**: `trung/main-merge` (to `main`, allowed by the members for this change) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-CLI.md` v1.17.0)

**Input**: spec-CLI v1.17.0 FR-033 (amended), FR-047, BR-029, §7.6; the team's design canvas "Ref UI màn Y tá v8 / BS v1 /
ĐDT v2" (29 frames, read 22/12/2026); the team's answer of 22/12/2026: reminders on the open page, from RESPONSE_RULE, no
background job.

## Summary

Screens only: the menu by role, the nurse's list of her own cases with "Due soonest" order and a time-left bar, in-page
reminders from RESPONSE_RULE (BR-029), the head nurse's Assign cases page and Overview line, the roster by day, the D-163
screens (the doctor who has an escalated case, the page for a case given to another doctor), the nurse's Notifications,
the sound prompt, no "Hand back" button, and the demo replay fix. Technical approach: the reminder schedule and the time
left are worked out on the server from RESPONSE_RULE and CASE_ASSIGNMENT and written into the page as data attributes;
`staff.js` shows each reminder when its time comes on the page she has open (no push, nothing stored). No new package,
table, column or service.

## Technical Context

**Language/Version**: Python 3.11+ (uv) — unchanged. **Primary Dependencies**: unchanged, no new package.

**Storage**: no change (30 tables, 213 columns, 186 rows).

**Testing**: pytest + httpx, fixed clock of `tests/cli_helpers.py` (NOW = Sunday 27/09/2026 10:00); the page script is
checked with `node --check` and once in Chromium (pre-installed Playwright) by hand, recorded in the build log.

## Constitution Check

- Repository is the source of truth: every limit and interval from RESPONSE_RULE; the canvas items that change ALR
  (guidance without templates) are not taken. PASS
- Test-first: each screen rule has a failing test before its code. PASS
- Chain: spec → function list → labels → screens note, in this change; no data model change. PASS
- No new framework, package or service. PASS

## Project Structure (files touched)

`app/mb360/cli/assign.py` (`reminders`, `limit`, `settle` skipped while replaying), `cli/queue.py` (sort "Due soonest",
time left, `needs_head`), `cli/notices.py` (nurse notifications); the roster cards and markers are drawn by the template from `cli/roster.py` as it is,
`cli/routes.py` (menu data, filters, assign page, given-away page), templates `staff_base.html`, `cases.html`,
`case.html`, `staff_assign.html`, `staff_dashboard.html`, `staff_roster.html`, `staff_notices.html`, new
`staff_given.html`; `static/staff.js`, `static/staff.css`; `docs/ui-label-reference.md`; tests
`tests/unit/test_cli_canvas_ui.py`, `tests/integration/test_cli_canvas_ui.py`.
