# Test report — Mother & Baby 360°

Date: 21/12/2026 · Tested: branch `haianh/submission-package` (on top of `main` at `1d854a0`) · Run by Claude Code for Hải Anh; **the results still need a member's own check** (§8).

## 1. Result

| Check | Command | Result on 21/12/2026 |
|---|---|---|
| Automated tests | `uv run python -m pytest` | **1234 passed, 1 expected failure, 0 failed** |
| Seed data | `uv run data/seed/generate_seed.py --check` | OK: 28 tables, 163 rows, all rules passed |
| Data model and ERD against the schema | `uv run tools/check_data_model.py` | OK: 42 relationships |
| Spec snapshots against the Spec Documents | `uv run tools/start_feature.py --check`, one slice at a time | 12 of 12 match |
| Repository check | `uv run tools/check_env.py --repo` | 26 PASS, 0 WARN, 0 FAIL |
| Walk through the running app | §4 | 5 small defects found and fixed (§5) |

The expected failure (`xfail`) is a known gap of the chatbot question set (`tests/unit/test_bot_eval_set.py`), kept visible on purpose.

## 2. How we test

- Every acceptance scenario of a built user story and every business rule gets an automated test (constitution, principle II). Tests build the database in memory from the schema and the seed, so they need no set-up.
- `tests/unit/` checks rules, `tests/integration/` checks pages and flows over HTTP, `tests/seed/` checks the sample data.
- The chatbot is tested with a fake model, so the tests never call an outside service.

## 3. Acceptance criteria and their tests

The scenario numbers are those of §3 in each Spec Document. All tests named here pass.

| Spec | User story | Scenarios | Tests | Result |
|---|---|---|---|---|
| ALR | US-1 Submit a metric or symptom report | 1 – 7 | `test_report_form.py` (1 – 3), `test_report_above_threshold.py` (4), `test_report_symptoms.py` (5), `test_report_no_case.py` (6), `test_report_invalid.py` (7) | Pass |
| ALR | US-2 View the status of my reports | 1 – 3 | `test_alr_my_reports_page.py`, `test_alr_status_page.py` | Pass |
| CLI | US-1 Nurse works through the case queue | 1 – 10 | `test_cli_queue_page.py` (1 – 4), `test_cli_nurse_actions.py` (5 – 9), `test_cli_must_escalate.py`, `test_cli_role_views.py` (must-escalate and role rules) | Pass; no test names scenario 10 by its number |
| CLI | US-2 Doctor handles an escalated case | 1 – 5 | `test_cli_queue_page.py` (1), `test_cli_doctor_actions.py` (2 – 5) | Pass |
| CLI | US-3 Doctor's instructions | 1 – 2 | `test_cli_instructions_page.py` | Pass |
| CLI | US-4 An escalated case reaches a doctor who is present | 1 – 5 | `test_cli_routing.py` | Pass |
| ACC | US-1 First opening and consent | 1 – 6 | `test_acc_onboarding_flow.py` | Pass |
| ACC | US-2 Set up the pregnancy | 1 – 6 | `test_acc_setup_page.py` | Pass |
| ACC | US-3 View and edit my profile | 1 – 2 | `test_acc_profile.py`, `test_acc_profile_pages.py` | Pass |
| HLT | US-1 Health metrics screen | 1 – 4 | `test_hlt_pages.py` | Pass |
| HLT | US-2 Self-tracked metrics | 1 – 3 | `test_hlt_pages.py` | Pass |
| HLT | US-3 Doctor's instructions | 1 – 3 | `test_hlt_history_page.py` | Pass |
| HLT | US-4 History of a metric | 1 – 4 | `test_hlt_history_page.py` | Pass |
| TML | US-1 Pregnancy content by week | 1 – 6 | `test_tml_pages.py` | Pass |
| TML | US-2 Add a diary entry | 1 – 6 | `test_tml_pages.py` | Pass |
| TML | US-3 Messages to Baby | 1 – 4 | — | **Not built**: waiting for the client (D-03); messages of the sample data are only shown |
| TML | US-4 Journey and keepsake album | 1 – 4 | `test_tml_journey_pages.py` | Pass; "PDF" is the browser's print sheet, the server makes no PDF file |
| BOT | US-1 Ask a common question | 1, 3 – 5 (2 removed) | `test_bot_pages.py`, `test_bot_knowledge_pages.py` (5) | Pass |
| BOT | US-2 Routed to a person | 1 – 4 | `test_bot_pages.py` | Pass |
| APT | US-1 Book a visit | 1 – 3 | `test_tci_booking.py`, `test_lecturer_review_1209.py` | Pass for 2; 1 was changed by D-108 (below); 3 is not part of this module |
| APT | US-2 Appointment reminder | 1 – 3 | `test_appointment_demo.py`, `test_tci_booking.py` | Pass for 1 – 2; 3 was changed by D-108 (below) |

ALR US-3 and ACC US-4 are "Won't" and have no test. D-108 (proposed) shows a calendar card with a booking link when there is no appointment, while APT US-1 #1 and US-2 #3 still say there is none. The tests follow D-108.

## 4. Walk through the running app, 21/12/2026

Done over HTTP against a local server with fresh sample data: a script opened every link and sent the forms as a user would. Pages were not judged by eye except where said.

| Flow | What was tried | Result |
|---|---|---|
| All pages | 460 pages of the three demo mothers, 66 pages of a nurse | No error page, no broken image |
| First opening | Consent not ticked; then consent → guide → set-up → Home | Blocked without the tick; the rest works |
| Blood pressure report | Empty, letters, systolic below diastolic, a time in the future | Each refused with a message in Vietnamese |
| Blood pressure report | 152/96; 118/76 | Above-threshold page and a case "Chưa xem"; saved without a case |
| Symptom report | None chosen; bleeding | Refused; red block on Home and a case |
| Nurse and doctor | Nurse takes the case, answers, escalates; doctor answers and closes | "Đã xem" → "Đã chuyển bác sĩ" → "Đã xử lý"; the mother sees the doctor's answer |
| Access | A doctor who does not look after the mother; a mother opening another mother's page | 403; 401 |
| Doctor's instruction | New instruction for Protein niệu, then the mother reports 2+ | She sees the instruction, then the doctor's text on the alert page |
| Diary | Empty; weight 500 kg; a valid entry | Refused; refused; saved |
| Chatbot | Bleeding; fewer movements; last blood pressure; food; petrol price | Danger card with 115 (twice); value from the last visit; general answer; polite refusal |
| Booking | Past day, no reason, 09:17, 23:00; a valid slot | Refused; booked and shown on Home |

## 5. Defects found in this round

| # | Defect | Fix |
|---|---|---|
| 1 | Chatbot answered "Protein niệu Negative" | Translated like on the screens; `test_bot_lookup.py::test_urine_protein_is_answered_in_the_screen_language` |
| 2 | The visit day showed measurements of the baby without the ultrasound report date (TML BR-003) and mixed with the mother's | Two groups, with the report date (D-146); `test_tml_pages.py::test_visit_day_keeps_the_babys_values_apart_with_the_report_date` |
| 3 | The picture of a week-21 visit was printed "SA 20W", week 7 "SA 8W"; Mai's first visit had no picture | One picture per visit week |
| 4 | Doctor's notes, a mother's note, a question and family messages of Lan's sample data were in English on Vietnamese screens | Shown in the language of the page |
| 5 | The user guide described an old chatbot case of An Nhiên | Corrected |

Earlier rounds: `docs/build/qa-report-1217.md` (34 findings of the QA report of 17/12/2026) and `docs/build/lecturer-review-1209.md` (23 points).

## 6. User feedback

| Date | From | What they said, in short | What changed |
|---|---|---|---|
| 17/11/2026 | Tester feedback (build log of 17/11/2026) | "Sổ mũi" was refused as out of scope; medicine questions should reach the nurse | D-101; `test_bot_tester_feedback.py` |
| 09/12/2026 | Lecturer, 25-minute review | One nurse per case, urgent cases must stand out, simpler booking, larger text, feedback after entering a value | D-125 – D-129, D-136 – D-138; `docs/build/lecturer-review-1209.md` |
| 17/12/2026 | QA report on the hosted demo | 34 findings; not ready for real patients | D-121 – D-124; `docs/build/qa-report-1217.md` |
| 19 – 21/12/2026 | Team demo review (Hải Anh) | Danger in the chatbot not visible on Home, photos replaced each other, unreadable charts | D-139, D-140, D-145 |

**No pregnant woman, nurse or doctor has tested the app yet.** The interview plan (`docs/build/user-research-plan.md`) and the survey (`docs/build/pilot-survey.md`) are ready but have not been used. If the team collects answers before the deadline, add them here without names or health details:

| Date | Who (role only) | Task given | Finished alone? | What they said | What we do |
|---|---|---|---|---|---|
| *to fill in* | | | | | |

## 7. Not tested

- A real phone, a screen reader, loss of network, many users at once.
- Clicking through the hosted app; only its pages were opened (`/tci`, `/readyz` answer 200; the account list and `/staff` ask for the password).
- The chatbot with a live model in this round.
- Whether the medical thresholds and texts are right: every one is marked **Pending SME** until a doctor of the hospital confirms it.

## 8. Sign-off

| Member | Checked what | Date |
|---|---|---|
| *to fill in* | | |
