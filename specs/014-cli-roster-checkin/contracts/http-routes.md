# HTTP routes: CLI roster page and start of shift (D-168)

`{staff_id}` = the staff member chosen on `/staff` (shared password, D-82, D-107): an `{staff_id}` that is not the
session's is refused as on every `/staff/{id}/…` page. Every clinical-web request except the roster page first works out
the due moves of the open cases (`assign.settle_all`), now including the "Absent" step of BR-027; a second request writes
nothing more.

## Changed

| Method | Path | Change | Spec |
|---|---|---|---|
| GET | every clinical-web page | header, for a nurse on shift who has not started: "Start shift" and "Your shift began at {time}. Start your shift to receive cases."; "Step away" / "I'm back" and "End shift" only once she started; nav item "Roster" for every staff member; banner of the head nurse present: "{name} has not started the shift ({n} min late)" per absent nurse | FR-044, BR-025, BR-027 |
| POST | `/staff/{staff_id}/presence` | new `action=start`: STAFF_PRESENCE On from now until the end of her time on shift; then every case nobody holds is worked out (it may reach her); redirect 303 to `back` | FR-044 |
| POST | `/staff/{staff_id}/presence` | `action=away` before she started → 409 "Start your shift first" | FR-041 (D-168 note) |
| POST | `/staff/{staff_id}/end-shift` | before she started → 409 "Start your shift first"; on success also sets her On row's `until` to now | FR-041 (D-168 note) |
| GET | `/staff/{staff_id}/end-shift` | before she started → 409 "Start your shift first" | FR-041 |
| POST | `/staff/{staff_id}/cases/{case_id}/take`, `/acknowledge`, `/view`, `/guidance`, `/escalate`, `/close`, `/hand-back` | by a nurse on shift who has not started → 403 "Start your shift first" (nothing written) | BR-025, BR-014 |
| POST | `/staff/{staff_id}/cases/{case_id}/assign` | a target nurse who has not started is not present → 422 "Choose a nurse who is present" (unchanged message) | BR-015, BR-025 |
| GET | `/staff/{staff_id}/cases/{case_id}` | "Assignment history" shows reason "Absent" | FR-042, BR-027 |

## New

| Method | Path | Behaviour | Errors | Spec |
|---|---|---|---|---|
| GET | `/staff/{staff_id}/roster` | "Roster": "Week {from} – {to}" grid — rows = shifts of STAFF_SHIFT ("07:00 – 19:00"), columns = Monday – Sunday, today marked; each cell the nurses of that shift that weekday, the head nurse marked, or "No nurse on this shift". "Working now": each nurse on shift with "Present" / "Away since {time}" / "Not started" / "Not started, {n} min late" / "Ended the shift" and "{n}/{max} open cases"; "Doctor on duty: Dr. {name}" or "No doctor on duty". No mother's data; writes nothing | 403 / redirect as every staff page for a wrong `{staff_id}` | FR-043, US-6 |

## `action=start` answers

| Situation | Answer |
|---|---|
| Nurse on shift, not started, not ended | 303; one On row |
| Already started this time on shift | 409 "You have already started your shift" |
| Ended this time on shift (Off covers now) | 409 "You have already ended this shift" |
| Nurse whose shift has not begun | 403 "You are not on shift: you can only view cases" |
| Doctor | 403 "Only a nurse can do this" |

Every POST: success → 303; nothing is written when the answer is not 303.
