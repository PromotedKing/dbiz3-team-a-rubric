# Implementation Plan: CLI — a case a doctor does not answer in time (D-170, part A)

**Branch**: `trung/auto-assign` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md) (snapshot of `specs/spec-CLI.md` v1.16.0)

**Input**: spec-CLI v1.16.0 BR-028, FR-046, BR-015 note, §6 Staff `backup_on_duty`, Case Assignment reasons "Doctor
overdue" and "Backup doctor", §10 Q40; Trung's answers of 21/12/2026 (handled = a doctor's response or closing, counted
from the move; no backup doctor → the responsible doctor; a head nurse who does not act → the system; same pull request).

## Summary

An escalated case that the doctor holding it has not handled `act_within_min` after it reached him goes to the head
nurse present ("Doctor overdue"); she gives it to another doctor with one button (FR-046) — the doctor on duty, the
backup doctor on duty when the doctor on duty is the late doctor, the responsible doctor, else every doctor — and the
system does it when she does not within `take_within_min` or no head nurse is present. Technical approach: the same lazy,
idempotent steps as D-167 – D-169 — a new branch of `assign._due` for escalated cases, worked out by `assign.settle` when a
page reads the case (no background job — part B); one head-nurse action in `cli/actions.py`; one route, one button, one
banner line. No new package, table or service; one column and two reasons (phase 2 of this change).

## Technical Context

**Language/Version**: Python 3.11+ (uv) — unchanged. **Primary Dependencies**: unchanged, no new package.

**Storage**: STAFF.`backup_on_duty` (seed: Nguyễn Văn A), CASE_ASSIGNMENT reasons "Doctor overdue", "Backup doctor",
`ck_assignment_by` widened; the seed doctor's answer to the escalated case moved to 18:45 (inside 30 min of 18:22).
30 tables, 212 columns, 186 rows.

**Testing**: pytest, fixed clock of `tests/cli_helpers.py` (NOW = Sunday 27/09/2026 10:00): Vũ Minh Hải is the doctor on
duty, Nguyễn Văn A the backup doctor on duty and the responsible doctor of Lan and Mai, Hoàng Thị Yến the head nurse.

## Constitution Check

- Repository is the source of truth: every value from RESPONSE_RULE / STAFF; the open points are §10 Q40. PASS
- Test-first: each rule has a failing test before its code. PASS
- Chain: spec → data model → schema → seed (generator) → labels → screen note, in this pull request. PASS
- No new framework, package or service. PASS

## Project Structure (files touched)

`app/mb360/cli/assign.py` (doctor branch of `_due`, `settle_all` includes escalated cases, `other_doctor`,
`left_to_give`), `cli/actions.py` (`give_doctor`, allowed, `receivers` for every doctor), `cli/queue.py` (head nurse's
banner list), `cli/routes.py` (POST `/give-doctor`, DONE), `cli/roster.py` (backup doctor), templates `case.html`,
`staff_base.html`, `staff_roster.html`; tests `tests/unit/test_cli_doctor_overdue.py`,
`tests/integration/test_cli_doctor_overdue.py`.
