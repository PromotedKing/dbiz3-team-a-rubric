# HTTP routes: CLI automatic case assignment (D-167)

`{staff_id}` = the staff member chosen on `/staff` (shared password, D-82, D-107). Every clinical-web request first works
out the due moves of the open cases (`assign.settle_all`, BR-024, BR-025); a second request writes nothing more.

## Changed

| Method | Path | Change | Spec |
|---|---|---|---|
| GET | `/staff/{staff_id}/cases` | each row shows "Assigned to: {name}" or "Nobody assigned"; "Mine and free" = assigned to her + nobody holds; the nurse's banner lists the cases assigned to her and not acknowledged, then the free ones; head nurse / doctor on duty banner adds "over the cap" | FR-038, BR-014, BR-026 |
| GET | `/staff/{staff_id}/cases/{case_id}` | "Assigned to: {name}" ("Assigned to you" for her); "Acknowledge" for the assigned nurse while not acknowledged, with "{t} left before it moves to a backup"; "Take case" only when nobody holds the case; "Hand back" only when another nurse is present (R6); "Assignment history" (to whom, when, why, acknowledged at, handover note or "no handover note") | FR-039, FR-042, BR-014, BR-019 |
| GET | every clinical-web page | header: "Step away" / "I'm back" and "End shift" for a nurse on shift; an Urgent case assigned to her and not acknowledged opens a pop-up "New urgent case assigned to you" that closes only with "Acknowledge" | FR-039, FR-041, BR-021 |
| POST | `/staff/{staff_id}/cases/{case_id}/take` | only when nobody holds the case → "Taken" row, acknowledged; otherwise 409 | FR-029 (amended) |
| POST | `/staff/{staff_id}/cases/{case_id}/assign` | head nurse → "Head nurse" row with `assigned_by`; target must be present | FR-030, BR-015 |
| POST | `/staff/{staff_id}/cases/{case_id}/hand-back` | → "Handed back" row to another nurse present (BR-023, excluding her); none present → 409 (R6) | FR-033, BR-019 |
| POST | `/staff/{staff_id}/cases/{case_id}/take-over` | allowed by BR-020 as amended ("not acknowledged") | FR-035, BR-020 |
| POST | `/staff/{staff_id}/cases/{case_id}/view`, `/guidance`, `/escalate`, `/close` | by the assigned nurse they also acknowledge the case | BR-024 |

## New

| Method | Path | Behaviour | Errors | Spec |
|---|---|---|---|---|
| POST | `/staff/{staff_id}/cases/{case_id}/acknowledge` | sets `acknowledged_at`; Not viewed → Viewed with its history row and the mother's notification | 403 not assigned to her or not a nurse; 409 escalated or resolved | FR-039 |
| POST | `/staff/{staff_id}/presence` | field `action` = `away` (STAFF_PRESENCE Away from now) or `back` (sets `until` = now); redirect to the page she came from (`back` field) | 403 doctor; 409 already Away / not Away | FR-041, BR-025 |
| GET | `/staff/{staff_id}/end-shift` | one block per open case she holds: mother, level, status, fields "Current status", "What was done", "What is next" (≤ 500 each) | 403 doctor or not on shift | FR-041 |
| POST | `/staff/{staff_id}/end-shift` | fields `status_{case_id}`, `done_{case_id}`, `next_{case_id}` for every open case; writes the Off row and one "Shift end" row per case (to the nurses present by BR-023, or nobody), then shows the list | 422 a note missing or longer than 500 (nothing written); 403 doctor | FR-041, BR-025 |

Every POST: success → 303; nothing is written when the answer is not 303.
