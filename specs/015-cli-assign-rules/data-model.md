# Data model: CLI case assignment rules (D-169, part A)

No table or column is added by this slice: phase 2 (commit `72457fe`) changed `data/schema/schema-MB360.sql`,
`data/seed/generate_seed.py` and the seed. Source: `data/data-model-MB360.md` §6 (STAFF, STAFF_SHIFT, STAFF_PRESENCE,
CASE_ASSIGNMENT, RESPONSE_RULE) and §8.

## Read and written

| Table | Read | Written | Rule |
|---|---|---|---|
| RESPONSE_RULE | `take_within_min`, `act_within_min`, `doctor_after_min`, `load_weight` | — | BR-017, BR-024, BR-026 |
| STAFF | `role`, `is_head_nurse`, `max_load`, `on_duty`, `availability` | — | BR-023, BR-024, BR-026 |
| STAFF_SHIFT | shifts, `checkin_grace_min` | — | BR-019, BR-023 (roster), BR-027 |
| STAFF_PRESENCE | On / Away / Off rows | On row at the first request (R1) | FR-044, BR-025 |
| PATIENT_ASSIGNMENT | the mother's active responsible doctor | — | BR-024, FR-045 |
| STAFF_RESPONSE | sent at or after the anchor ("handled") | — | BR-024 (R4) |
| CASE_ASSIGNMENT | the rows of the case | one row per move, the four new reasons | BR-023, BR-024, FR-045 |
| CARE_CASE | status, level inputs, `claimed_by` / `claimed_at` | `claimed_by` / `claimed_at` = latest row (a doctor included) | N8 |

## The moves of an open case (Not viewed, Viewed)

| Latest row | Moves due (earliest first) | To |
|---|---|---|
| nobody (New case, Shift end, Absent) | a nurse present, or (not Urgent) on the roster, at the first moment one is | that nurse, same reason (the note kept) |
| nobody, Urgent | at once | Doctor on duty, else All doctors |
| a nurse, anchor = creation | her shift ends (Shift end), she is absent (Absent), (a) not acknowledged after `take_within_min` (once), (b) not handled after `act_within_min` from creation | backup nurse or doctor on duty (lone nurse); then R17 |
| a nurse, anchor = a restart (R3) | shift end, absence, not acknowledged after `take_within_min` (latest row = anchor), not handled after `act_within_min` | R17 |
| Late to the head nurse | not given on or handled after `take_within_min` | the system (R17) |
| Doctor on duty / Responsible doctor | not taken over after `take_within_min`; "Pass to another doctor"; a nurse comes (R18) | Responsible doctor / All doctors; the nurse (New case) |
| All doctors | a nurse comes (R18) | the nurse (New case) |

Every move is written at the time it fell due, once (FR-040); reading again writes nothing.
