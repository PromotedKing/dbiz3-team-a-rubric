# HTTP routes: D-164

| Method | Path | Who | Change |
|---|---|---|---|
| GET | `/staff/{id}/cases` | nurse, doctor | nurse (not head nurse): her cases only, `scope` ignored; `status=To handle` default for nurses; `sort=Due soonest` default for both roles |
| GET | `/staff/{id}/cases/{case_id}` | doctor | a case given to another doctor: 403 with the page "This case is now with another doctor" |
| GET | `/staff/{id}/notifications` | nurse | no longer redirects: the cases given to her (FR-047) |
| GET | `/staff/{id}/assign` | head nurse | the canvas layout; unchanged form posts (`/cases/{case_id}/assign`, `/cases/{case_id}/take` for "Handle it myself") |

Every clinical-web page carries the reminders of the viewer (`[data-reminders]`, BR-029).
