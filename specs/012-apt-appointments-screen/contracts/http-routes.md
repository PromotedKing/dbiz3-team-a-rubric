# HTTP routes: APT, visits of the mother

Written on 28/12/2026 from the running app; slice 012 had no contract. "Demo TCI" routes stand in for the hospital's own app: Mẹ & Bé 360 itself books nothing (APT BR-002, BR-003).

| Method | Path | Screen | Behaviour | Spec |
|---|---|---|---|---|
| GET | `/m/{user_id}/appointments` | S-106 | current and past visits, and the visit a doctor asked for | D-88, D-189, D-190 |
| GET | `/m/{user_id}/appointments/{appointment_id}` | S-106 detail | one visit; 404 if not hers | D-189 |
| POST | `/m/{user_id}/requested-visits/{response_id}/skip` | S-008 | "Do not book": the request leaves Home and stays in S-106 until its day | D-190 |
| POST | `/m/{user_id}/requested-visits/{response_id}/coming` | S-008 | "I am coming": the doctor sees it on his case page | D-201 |
| GET | `/tci/appointments`, `/tci/appointments/{appointment_id}` | Demo TCI | her visits in the simulated TCI app | D-126 |
| GET | `/tci/booking` | Demo TCI | booking form with days, time frames and doctors | D-126, D-189 |
| POST | `/tci/booking` | Demo TCI | checks the form, shows the review; 422 with the message at its field | D-121 |
| POST | `/tci/booking/edit` | Demo TCI | gives her choices back | D-189 |
| POST | `/tci/booking/confirm` | Demo TCI | books the visit | D-126 |
| POST | `/tci/appointments/{appointment_id}/cancel` | Demo TCI | cancels only from the confirmation step (`confirm` = 1) | D-121 |

Technical routes of the app, in no slice: `/livez`, `/readyz`, `/metrics` (`docs/build/measurement-plan.md`), `/sw.js`, `/showcase/reset` (sample data again; D-208), `/docs`, `/redoc`, `/openapi.json`.
