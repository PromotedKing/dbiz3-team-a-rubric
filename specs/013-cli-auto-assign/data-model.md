# Data model: CLI automatic case assignment (D-167)

Source of truth: `data/data-model-MB360.md` (§2, §6 STAFF, STAFF_PRESENCE, CASE_ASSIGNMENT, §7 N8, §8) and
`data/schema/schema-MB360.sql`, as committed in phase 2. This slice adds no table or column.

## Tables read and written

| Table | Read | Written | By |
|---|---|---|---|
| STAFF | role, `is_head_nurse`, `max_open_cases` (BR-023, BR-026), `on_duty` of doctors | — | — |
| STAFF_SHIFT | who is on shift (BR-019) | — | — |
| STAFF_PRESENCE | Away / Off rows covering a time (BR-025) | Away (`until` empty), I'm back (sets `until`), End shift (Off, `until` = end of her time on shift) | FR-041 |
| RESPONSE_RULE | `take_within_min`, `act_within_min`, `doctor_after_min` by level (BR-017) | — | — |
| CARE_CASE | status, level inputs, `created_at`, `claimed_by`, `claimed_at` | `claimed_by`, `claimed_at` (copy of the latest assignment, N8); status Viewed on Acknowledge | FR-038 – FR-041, FR-029, FR-030, FR-033 |
| CASE_ASSIGNMENT | latest row of a case; rows of a mother's cases (tie-break); history (FR-042) | one row per assignment; `acknowledged_at` | `assign.record`, `assign.acknowledge` |
| CASE_STATUS_HISTORY | — | "Viewed" on Acknowledge of a Not viewed case | FR-039 |

## Derived values (not stored)

| Value | Rule |
|---|---|
| present(nurse, t) | on shift at t and no STAFF_PRESENCE row covers t (BR-025) |
| holder(case) | CARE_CASE.`claimed_by` after `settle` (= staff of the latest CASE_ASSIGNMENT row) |
| open cases of a nurse | Not viewed and Viewed cases she holds (R8, confirmed) |
| over the cap | her open cases > `max_open_cases` (BR-026) |
| acknowledged(case) | the latest row has `acknowledged_at` |
| head nurse involved | some row of the case names the head nurse as `staff_id` or `assigned_by` — moves (a) and (b) stop (BR-024) |

## State of one assignment

```text
created (reason New case / Late / Handed back / Shift end / Head nurse; acknowledged_at empty)
  ├─ Acknowledge, or her first action ───────────────► acknowledged (acknowledged_at = now)
  ├─ take_within_min passed, step (a) unused ────────► superseded by a "Late" row (backup)
  ├─ act_within_min from creation, never acknowledged ► superseded by a "Late" row (head nurse) — or the doctor on duty answers
  ├─ Hand back ──────────────────────────────────────► superseded by a "Handed back" row
  ├─ End shift (with note) / shift over (no note) ───► superseded by a "Shift end" row
  └─ the head nurse reassigns ───────────────────────► superseded by a "Head nurse" row
"Taken" rows are written already acknowledged (a nurse took a case nobody held).
```

## Validation (enforced by the schema, the seed generator and `assign.py`)

- `staff_id` is a nurse; empty only for New case and Shift end, when no nurse is present (`ck_assignment_nobody`).
- `assigned_by` is set exactly for reason Head nurse, and is the head nurse (`ck_assignment_by`, BR-015).
- `acknowledged_at` ≥ `assigned_at`, only with a nurse (`ck_assignment_ack`).
- The three handover notes together, at most 500 characters each, only on Shift end (`ck_assignment_handover`);
  End shift refuses a missing note with 422 (FR-041).
- STAFF_PRESENCE: nurses only; Off has `until`; `until` > `since`.
