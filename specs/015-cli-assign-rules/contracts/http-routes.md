# HTTP routes: CLI case assignment rules (D-162, part A)

`{staff_id}` = the staff member chosen on `/staff` (D-82, D-107). Every clinical-web request of a nurse on shift who has
neither started nor ended this time on shift first records her start (R1); then the due moves are written.

## Changed

| Method | Path | Change | Spec |
|---|---|---|---|
| GET | every clinical-web page | no "Start shift" button or notice; a nurse's first request starts her shift | FR-044 (D-162) |
| GET | `/staff/{staff_id}/roster` | starts the shift of the nurse who opens it (R1); "{n}/{max} points" per nurse; "Present, {n} min late" | FR-043, BR-026, R10 |
| GET | `/staff/{staff_id}/assign` | each nurse's load "{n}/{max} points" | FR-036, BR-026 |
| POST | `/staff/{staff_id}/presence` | `action=start` removed (422 "Unknown action"); `away` / `back` start her shift first instead of 409 | FR-041, FR-044 |
| GET, POST | `/staff/{staff_id}/end-shift` | no 409 "Start your shift first"; POST refused 409 "Nobody can take over your cases now. Tell the head nurse." (R11) | FR-041, BR-025 |
| POST | `/staff/{staff_id}/cases/{case_id}/…` (nurse actions) | never refused for "not started" | BR-025 (D-162) |
| POST | `/staff/{staff_id}/cases/{case_id}/take-over` | also the doctor a case is given to, and any Available doctor at "All doctors" | BR-020, BR-024 |
| GET | `/staff/{staff_id}/cases/{case_id}` | doctor: "Pass to another doctor" when allowed; history: Reassigned, Doctor on duty, Responsible doctor, All doctors | FR-042, FR-045 |

## New

| Method | Path | Behaviour | Spec |
|---|---|---|---|
| POST | `/staff/{staff_id}/cases/{case_id}/pass-on` | the doctor the case is given to passes it on (R6); 303 to the case page with "Passed to another doctor"; 403 not his; a 409 shows the case as it is now | FR-045 |
