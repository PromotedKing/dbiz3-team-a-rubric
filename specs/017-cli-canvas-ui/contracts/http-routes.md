# HTTP routes: D-171

| Method | Path | Who | Change |
|---|---|---|---|
| GET | `/staff/{id}/cases` | nurse, doctor | nurse (not head nurse): her cases only, `scope` ignored; `status=To handle` default for nurses; `sort=Due soonest` default for both roles |
| GET | `/staff/{id}/cases/{case_id}` | doctor | a case given to another doctor: 403 with the page "This case is now with another doctor" |
| GET | `/staff/{id}/notifications` | nurse | no longer redirects: the cases given to her (FR-047) |
| GET | `/staff/{id}/assign` | head nurse | the canvas layout; unchanged form posts (`/cases/{case_id}/assign`, `/cases/{case_id}/take` for "Handle it myself") |

Every clinical-web page carries the reminders of the viewer (`[data-reminders]`, BR-029).

## Added after this slice (28/12/2026)

Routes of the current app that belong here and were in no contract.

| Method | Path | Screen | Behaviour | Spec |
|---|---|---|---|---|
| POST | `/staff/{staff_id}/acknowledge` | My work, Case list | accepts the urgent cases of one mother together, each with its own history row | FR-039, D-182 |
