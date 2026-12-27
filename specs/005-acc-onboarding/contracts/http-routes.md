# HTTP routes: ACC onboarding (US-1, US-2)

| Method | Path | Screen | Behaviour | Spec |
|---|---|---|---|---|
| GET | `/tci` | S-001 state 1 (simulated TCI app) | Home of the account signed in, with the "Mother & Baby 360" tile; not signed in → 303 `/tci/accounts` (D-208, proposed) | R1 |
| GET | `/tci/accounts` | Sign-in screen of the simulated TCI app | Three sample mothers; `new=1`: form for a test account (D-208, proposed) | R1 |
| POST | `/tci/login` | Same | `account`, or `full_name`, `date_of_birth`, `phone` → 303 `/tci`; wrong values → 422; an account not listed → 404. The first opening is shown next (D-208, proposed) | R1 |
| POST | `/tci/open` | S-001 | identity fields → notice (not female, 200), consent sheet (first opening, 200), or 303 to setup / home (returning) | FR-015, BR-004, BR-006, BR-007 |
| POST | `/tci/consent` | S-001 state 2 | `action` = agree / later, `agree` checkbox, identity fields. Later → 303 `/tci`; unticked → 422 sheet with the error at the checkbox; agree → 303 `/m/{user_id}/guide` | FR-011, FR-015, BR-004 |
| GET | `/m/{user_id}/guide?page=` | S-104 | pages 1 – 4 (3 until D-186), Next, Skip, Get started | FR-028 |
| GET | `/m/{user_id}/guide/done` | — | 303 to setup (no due date) or home | FR-003, BR-006 |
| GET | `/m/{user_id}/setup?date_type=&date=` | S-007 / S-046 | form; "Calculated by the system" card when a valid date is given; 303 home when a profile exists | FR-004, BR-006 |
| POST | `/m/{user_id}/setup` | S-007 / S-046 | fields `date_type` (EDD / LMP), `date`, `height_cm`, `weight_kg`, `first_visit_date`; with `preview` (week / EDD / LMP) → 200 form with the week worked out again, nothing saved (D-180); invalid → 422 with field errors; valid → save, 303 home | FR-004, FR-005, D-72 |
| GET | `/m/{user_id}/home` | S-008 (minimal) | greeting, week card, Doctor's instructions card, My reports card; 303 setup when there is no due date | FR-016, FR-017, BR-006 |

## Added after this slice (28/12/2026)

Routes of the current app that belong here and were in no contract.

| Method | Path | Screen | Behaviour | Spec |
|---|---|---|---|---|
| GET | `/m/{user_id}/tour` | S-104, S-008 | shows the guide, then the app tour again; opened from S-103 | FR-030, D-180, D-188 |
| GET | `/session-expired` | S-043 | no valid session: explanation and the way back to the TCI app | FR-015, D-50 |
