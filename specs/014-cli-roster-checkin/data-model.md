# Data model: CLI roster page and start of shift (D-161)

No table or column is added in this slice. The physical model is `data/data-model-MB360.md` §6 (STAFF_SHIFT,
STAFF_PRESENCE, CASE_ASSIGNMENT as amended in phase 2) and `data/schema/schema-MB360.sql`.

## What the slice reads and writes

| Table | Read | Written | By |
|---|---|---|---|
| STAFF | role, full_name, is_head_nurse, max_open_cases, on_duty, availability | — | FR-043 (grid, panel, doctor on duty), R1 |
| STAFF_SHIFT | weekdays, start_time, end_time, `checkin_grace_min` | — | FR-043 grid; R2 start / end of her time on shift and the grace |
| STAFF_PRESENCE | On / Away / Off rows covering a time | **C** On row (FR-044); **U** On `until` at End shift (FR-041) | R1, R3, R5, R6 |
| CASE_ASSIGNMENT | latest row of a case | **C** reason `Absent` (BR-027) | R7, through `assign.record` |
| CARE_CASE | open cases per nurse (Not viewed + Viewed) | **U** `claimed_by`, `claimed_at` (copy of the latest assignment, N8) | FR-043 panel; R7 |
| RESPONSE_RULE | unchanged (BR-024) | — | — |

## States of a nurse during her time on shift (derived, not stored)

```text
            (shift begins)                      "Start shift" (FR-044)
off shift ────────────────▶ Not started ──────────────────────────────▶ Present ◀──┐
                              │  │                                          │      │ "I'm back"
                              │  └─ now ≥ start + checkin_grace_min ──▶ Not started, n min late   │
                              │       (absent: her open cases move, BR-027; she may still start)   │
                              │                                          "Step away"│      │
                              │                                             ▼      │
                              │                                           Away ────┘
                              │                                     "End shift" (Present or Away)
                              │                                             ▼
                              └──────────── (shift ends) ◀────────────── Ended ──▶ off shift
```

- **Not started**: on shift, no On row and no Off row covers now. Gets no case, is not a backup, cannot act, cannot be
  assigned by the head nurse, cannot go Away or end her shift (BR-025).
- **Present**: on shift, an On row covers now, no Away / Off row does.
- **Away**: an Away row covers now (she started before it — the seed checks it).
- **Ended**: an Off row covers now; her On row ended at the same time (R6). "Start shift" → 409 until her next shift.

## Rows written

| Event | Row |
|---|---|
| "Start shift" at `t` | STAFF_PRESENCE (status On, since `t`, until = end of her time on shift, empty for the demo nurse) |
| "End shift" at `t` | On row `until` = `t` (≥ since + 1 min); STAFF_PRESENCE Off (since `t`, until = end of her time on shift); one CASE_ASSIGNMENT "Shift end" per open case (unchanged, D-160) |
| A case of an absent nurse read at `now` | one CASE_ASSIGNMENT "Absent" at `t = max(assigned_at, start + grace)` to a nurse present at `t`, or to nobody; CARE_CASE `claimed_by` / `claimed_at` copy it |
