# Implementation Plan: CLI — Doctor's instructions reviewed after each visit (D-175)

**Branch**: `sang/build-instructions-per-visit` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-CLI.md` v1.20.0)

**Input**: spec-CLI FR-008, FR-025, FR-048, BR-030; spec-ALR FR-011, FR-020, FR-022; spec-HLT BR-010; `docs/build/adr-instructions-per-visit.md`.

## Summary

After a visit a doctor continues, edits or stops each active instruction, or adds one, with or without a case. Each save
writes a new WATCH_FLAG row for the latest visit; the mother gets one notice when something changed. A Group 2 value with
no instruction is stored as "Self-entered" and stays visible to clinical staff.

## Technical Context

Python 3.11+, FastAPI, Jinja2, SQLite: unchanged, **no new package**. **Storage**: no change (30 tables, 213 columns, 186
seed rows). **Testing**: pytest, fixed clock of `tests/cli_helpers.py`; the pages tried once on a local server.

## Constitution Check

- Repository is the source of truth: thresholds only from THRESHOLD_RULE. The three clinical choices are recorded as the team's, not a doctor's (§10 Q41). PASS
- Test-first: 20 tests failed before the code. PASS
- Chain: specs, labels, screens, data-model text and lists in the same change. PASS
- No new framework, package or service. PASS

## Files

`cli/instructions.py`, `cli/routes.py`, `cli/case_detail.py`, `alr/reports.py`, `alr/notifications.py`, `hlt/dashboard.py`,
`main.py`, `audit.py`, `visit_plan.py`; templates `staff_mothers.html` and `staff_mother.html` (new), `staff_base.html`, `case.html`,
`report_form.html`, `notif_settings.html`, `health.html`, `instructions.html`; `static/staff.css`, `static/tci.css`; `tests/integration/test_instructions_per_visit.py`.
