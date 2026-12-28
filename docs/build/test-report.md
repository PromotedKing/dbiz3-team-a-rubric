# Test report — Mother & Baby 360°

Date: 29/12/2026 (first version 21/12/2026) · Tested: `main` at `8bdf9b2` + branch `sang/chatbot-source-figures` (up to D-226, D-219 withdrawn) · Run by Claude Code for Sang. Sang signed the results of 22/12/2026 (§8); **nobody has signed those of 23/12, 28/12 and 29/12/2026, and no member has run the checks again yet**.

## 1. Result

| Check | Command | Result on 29/12/2026 (another date is named) |
|---|---|---|
| Automated tests | `uv run python -m pytest` | **2016 passed, 1 expected failure, 0 failed**, on Python 3.11; run in parts at the same time |
| The same tests on GitHub | workflow "tests", runs on every push | Success on `main` (`fb5b303`) |
| Packages | `uv lock --upgrade`, `uv audit` | 23/12/2026: 17 packages updated, no known vulnerability in 26 packages. Not run again |
| Seed data | `uv run data/seed/generate_seed.py --check` | OK: 30 tables, 186 rows, all rules passed |
| Data model and ERD against the schema | `uv run tools/check_data_model.py` | OK: 30 tables, 214 columns, 46 relationships = 46 foreign keys |
| Spec snapshots against the Spec Documents | `uv run tools/start_feature.py --check`, one slice at a time | 18 of 18 match |
| Repository check | `uv run tools/check_env.py --repo` | 26 PASS, 0 WARN, 0 FAIL |
| README on a fresh clone (Windows) | the commands of `README.md` | 22/12/2026: clone and install in 44 s; `/tci`, `/livez`, `/readyz`, `/staff`, `/tci/accounts` answer 200 |
| Production link | <https://mother-baby-360.onrender.com>, after the deploy of `fb5b303` | `/livez`, `/readyz`, `/staff`, `/tci/accounts` answer 200; `/tci` leads to the sign-in screen (303, D-208); `/metrics` asks for the password (401), as designed |
| Hosted chatbot with the live model | 119 questions on 28/12, 19 again after the fixes | §4: 17 of the 19 as intended |
| Screens of the running app | a browser at 390 px and at 1360 px, local server | §4, 28/12/2026. Not repeated for D-222 – D-225 |

The expected failure (`xfail`) is a known gap of the chatbot question set (`tests/unit/test_bot_eval_set.py`), kept visible on purpose.

## 2. How we test

- Every acceptance scenario of a built user story and every business rule gets an automated test (constitution, principle II). Tests build the database in memory from the schema and the seed, so they need no set-up. Scenarios without a test are named in §3.
- `tests/unit/` checks rules, `tests/integration/` checks pages and flows over HTTP, `tests/seed/` checks the sample data.
- The chatbot is tested with a fake model, so the tests never call an outside service.

## 3. Traceability: acceptance criteria → plan and tasks → tests

The scenario numbers are those of §3 in each Spec Document (`specs/spec-<module>.md`). "Slice" is the Spec Kit folder with the `spec.md` snapshot, `plan.md` and `tasks.md` the story was built from. All tests named here pass.

| Spec | User story | Slice | Scenarios | Tests | Result |
|---|---|---|---|---|---|
| ALR | US-1 Submit a metric or symptom report | `001-alr-core` | 1 – 7 | `test_report_form.py` (1 – 3), `test_report_above_threshold.py` (4), `test_report_symptoms.py` (5), `test_report_no_case.py` (6), `test_report_invalid.py` (7) | Pass |
| ALR | US-2 View the status of my reports | `003-alr-status` | 1 – 3 | `test_alr_my_reports_page.py` (1), `test_alr_status_page.py` (2 – 3) | Pass |
| CLI | US-1 Nurse works through the case queue | `002-cli-core` | 1 – 10 | `test_cli_queue_page.py` (1 – 4), `test_cli_nurse_actions.py` (5 – 9), `test_cli_must_escalate.py` (8), `test_cli_role_views.py` (1, 8, 10) | Pass; for 10 the test checks that the hint is shown, not what a nurse writes |
| CLI | US-2 Doctor handles an escalated case | `002-cli-core` | 1 – 5 | `test_cli_queue_page.py` (1), `test_cli_doctor_actions.py` (3 – 5), `test_cli_case_page.py` (2) | Pass |
| CLI | US-3 Doctor's instructions | `004-cli-instructions`, `018-cli-instruction-review` | 1 – 5 | `test_cli_instructions_page.py` (1 – 2), `test_instructions_per_visit.py` (3 – 5) | Pass |
| CLI | US-4 An escalated case reaches a doctor who is present | `002-cli-core`, `016-cli-doctor-overdue` | 1 – 5 | `test_cli_routing.py` (1, 2, 4, 5), `test_cli_doctor_overdue.py` (no answer in time, D-170) | Pass; **3 has no test**: the schema does not let a doctor's availability be empty |
| CLI | US-5 A new case reaches one nurse at once | `013-cli-auto-assign`, `015-cli-assign-rules` | 1 – 5 | `test_cli_assign.py`, `test_cli_auto_assign.py`, `test_cli_assign_rules.py` | Pass |
| CLI | US-6 The ward sees who works which shift | `014-cli-roster-checkin` | 1 – 3 | `test_cli_roster.py`, `test_cli_roster_checkin.py` | Pass |
| CLI | US-7 Cases only once a nurse has started her shift | `014-cli-roster-checkin`, `015-cli-assign-rules` | 1 – 5, as changed by D-169 | `test_cli_checkin.py`, `test_cli_roster_checkin.py` | Pass for the D-169 reading: the shift starts at her first request, so scenario 3 no longer applies |
| ACC | US-1 First opening and consent | `005-acc-onboarding` | 1 – 6 | `test_acc_onboarding_flow.py`, `test_acc_entry.py` | Pass |
| ACC | US-2 Set up the pregnancy | `005-acc-onboarding` | 1 – 6 | `test_acc_setup.py`, `test_acc_setup_page.py`, `test_home_tour.py` (FR-030) | Pass |
| ACC | US-3 View and edit my profile | `009-acc-profile` | 1 – 2 | `test_acc_profile.py`, `test_acc_profile_pages.py` | Pass |
| HLT | US-1 Health metrics screen | `006-hlt-dashboard` | 1 – 4 | `test_hlt_pages.py` | Pass |
| HLT | US-2 Self-tracked metrics | `006-hlt-dashboard` | 1 – 3 | `test_hlt_pages.py`, `test_hlt_self_tracked.py` | Pass; the form is part of the diary since D-136 |
| HLT | US-3 Doctor's instructions | `010-hlt-history`, `018-cli-instruction-review` | 1 – 5 | `test_hlt_history_page.py` (1 – 3), `test_instructions_per_visit.py` (4 – 5) | Pass |
| HLT | US-4 History of a metric | `010-hlt-history` | 1 – 4 | `test_hlt_history_page.py` | Pass |
| TML | US-1 Pregnancy content by week | `007-tml-timeline` | 1 – 6 | `test_tml_pages.py` | Pass |
| TML | US-2 Add a diary entry | `007-tml-timeline` | 1 – 6 | `test_tml_pages.py`, `test_tml_diary.py` | Pass |
| TML | US-3 Messages to Baby | — | 1 – 4 | — | **Not built**: waiting for the client (D-03); messages of the sample data are only shown |
| TML | US-4 Journey and keepsake album | `011-tml-journey` | 1 – 4 | `test_tml_journey_pages.py` | Pass; "PDF" is the browser's print sheet, the server makes no PDF file |
| BOT | US-1 Ask a common question | `008-bot-chat` | 1, 3 – 5 (2 removed) | `test_bot_pages.py`, `test_bot_knowledge_pages.py` (5) | Pass; the typing indicator of 1 runs in the browser and has no automated test |
| BOT | US-2 Routed to a person | `008-bot-chat` | 1 – 4 | `test_bot_pages.py`, `test_bot_chat.py` | Pass |
| APT | US-1 Book a visit | `012-apt-appointments-screen` | 1 – 3 | `test_tci_booking.py`, `test_lecturer_review_1209.py` | Pass for 2; 1 was changed by D-177 (below); 3 is not part of this module |
| APT | US-2 Appointment reminder | `012-apt-appointments-screen` | 1 – 3 | `test_appointment_demo.py`, `test_tci_booking.py` | Pass for 1 – 2; 3 was changed by D-177 (below) |

ALR US-3 and ACC US-4 are "Won't" and have no test. D-177 (proposed) shows a calendar card with a booking link when there is no appointment; `spec-APT.md` says that it supersedes APT US-1 #1 and US-2 #3, and the tests follow it.

Tests of rules that cut across the stories: fever sent to a nurse (D-176) `test_fever_to_nurse.py`; audit and review of 22/12 (D-172 – D-174, D-178 – D-179) `test_audit_2212.py`, `test_review_2212.py`; clinical web screens (D-171, slice `017-cli-canvas-ui`) `test_cli_canvas_ui.py`; the mother's "Understood" (D-181, ALR FR-018a) `test_mother_understood.py`; the screens of the nurse (D-182) `test_nurse_template_2212.py`, of the head nurse (D-183) `test_head_nurse_canvas_2212.py` and of the doctor (D-184) `test_doctor_canvas_2312.py`; the whole path mother → nurse → doctor `test_cli_loop.py`.

Added since 23/12/2026:

| Decisions | What is checked | Tests |
|---|---|---|
| D-186 – D-189 | Guide of four pages, setup tabs, app tour, visit card and booking | `test_acc_onboarding_flow.py`, `test_acc_setup_page.py`, `test_home_tour.py`, `test_appointment_demo.py`, `test_tci_booking.py` |
| D-190 – D-193, D-195, D-202 | Home, the metric alert, the baby's card, the size of the week | `test_mother_understood.py`, `test_mother_feedback_1209.py`, `test_alr_my_reports_page.py`, `test_tci_booking.py`, `test_lecturer_review_1209.py` |
| D-197 – D-200 | Guidance templates, order of the metrics, Measures | `test_guidance_templates.py`, `test_metric_alert.py`, `test_instructions_per_visit.py`, `test_head_nurse_canvas_2212.py` |
| D-201, D-214 | A doctor asks the mother to come earlier | `test_visit_invite.py`, `test_mother_flow_2712.py` |
| D-203, D-209 | An Urgent case reaches every nurse on duty; a nurse first on the served demo | `test_urgent_to_all.py`, `test_urgent_nurse_first_2712.py` |
| D-204 – D-208 | Hidden demo mothers, no password, live screens, early pages, sign-in screen | `test_server_restart.py`, `test_gate.py`, `test_live_and_open_2612.py`, `test_smooth_navigation.py`, `test_tci_sign_in_2712.py` |
| D-210, D-213 | An answer opens by itself; the mother hears that her case went to a doctor | `test_answer_popup_2712.py`, `test_mother_flow_2712.py` |
| D-211, D-215 – D-218 | Photo ring, hotline, notification list, simulated heartbeat | `test_photo_ring_2712.py`, `test_hotline_2712.py`, `test_acc_profile_pages.py`, `test_heartbeat_2712.py` |
| D-220, D-221 | Summary of past visits, "How to measure" | `test_visit_summary_2712.py`, `test_measuring_guide_2712.py` |
| D-222, D-223 | Saving the diary, booking headings; the hospital's due date cannot be changed in the setup | `test_tml_pages.py`, `test_app_v1.py`, `test_tci_sign_in_2712.py` |
| D-224 | Every knowledge entry has a named source, a link and a date, and is found by its own topic | `test_bot_knowledge.py` |
| D-225 | Faults found by asking the hosted chatbot | `test_bot_live_check.py`, `test_bot_eval_set.py` |
| D-226 | Figures outside the source, the entry shown instead of a held answer, the hospital on a day off | `test_bot_source_figures.py`, `test_bot_knowledge_pages.py` |

D-194, D-196 and D-212 (motion, dialog position, narrow menu) are look only and are named in no test.

## 4. Walk through the running app

### 28 – 29/12/2026, the hosted chatbot

A script asked the questions on the production link as a demo mother, with the live model. No case was created.

| When | Questions | Result |
|---|---|---|
| 28/12, before D-225 | 119: danger signs, her own health, her data, hospital, feelings, general, off topic | First 105: 14 of 15 danger signs, 15 of 15 for a nurse, 13 of 13 on her data, 3 of 4 on the hospital (the model made up opening hours), 25 of 28 general. Then 14 more around the weak spots, which found more missed danger words. Six faults, §5 |
| 29/12, after the deploy of D-225 | 19, mostly the ones that had failed | 5 of 5 danger signs, 3 of 3 for a nurse, 2 of 3 on opening hours (none made up), 7 of 8 general. One coffee question was held by the output check, one on weekend hours got the off-topic reply |

Two of the general answers added a figure that the source entry does not have (weeks for the Tdap vaccine, cups of coffee): see the [model card §5](chatbot-model-card.md).

### 28/12/2026

A script in a browser (Chrome) on a local server with fresh sample data and no AI key; the pictures were looked at and are in `screens/img/app/`.

| Flow | Result |
|---|---|
| Sign-in screen → TCI home → consent → setup → Home as Mai, then each tab and its pages | No error page, no script error |
| Blood pressure 150/95 with no symptom chosen | Not sent; she must choose a symptom or "No symptoms". The user guide did not say so and is corrected |
| The same with "No symptoms" | Alert screen with the threshold and the guidance; the case waits for the nurse |
| Chatbot: a general question, then "Em bị ra máu và đau bụng" | Written answer with its source; danger card with 115 and the hotline |
| Nurse Phạm Thị Lan accepts the case and escalates; the doctor opens it | The case is in the doctor's list with the time left; answering and closing were not repeated this time (`test_cli_loop.py` covers them) |
| Head nurse: Give cases, Ward overview, Case board, Measures; Roster | Open without error |

### 22/12/2026

| Flow | How | Result |
|---|---|---|
| First opening: consent → 3-page guide → due date → Home | Looked at in a browser at 390 × 844, local server | Works; the guide shows the mother's own last visit, or a labelled example for a new mother |
| Blood pressure 150/95 by Mai | Script over HTTP on a fresh clone | Alert page with the threshold and the guidance; the case goes at once to the nurse on shift |
| Nurse acknowledges, escalates; doctor sends guidance, closes | Same script, signed in as each role | Every step accepted; the case ends "Resolved" ("Đã xử lý") |
| Pages of the mother: Home, Timeline, Health, Chatbot, Notifications, Profile, Diary, Report, Appointments, Journey | Same script | All answer 200 |

### 21/12/2026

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

## 5. Defects found and fixed

### 23 – 29/12/2026

| Found by | Defect | Fix |
|---|---|---|
| Trying the live site (Hải Anh) | An answer after an unread status notice of the same case showed nothing to the mother | D-210, D-213; `test_answer_popup_2712.py`, `test_mother_flow_2712.py` |
| Trying the live site (Hải Anh) | Right after a restart an Urgent report skipped the nurses, because nobody was present yet | D-209; `test_urgent_nurse_first_2712.py` |
| Trying the app (Hải Anh) | Only one nurse was told of an Urgent case | D-203; `test_urgent_to_all.py` |
| Trying the app (Hải Anh) | The nurse could press "Send guidance" with nothing written and lost the page | D-200 |
| Trying the app (Hải Anh) | "Come in now" left older requests on Home | D-214; `test_mother_flow_2712.py` |
| Trials with recordings (Sang) | The AI note of a phone call misheard readings and turned one piece of advice around | Withdrawn, D-219 |
| Review of the documents, 28/12 | The user guide described the old guide, setup and tour and left out the choice of a symptom; 33 routes were in no contract; the screen specs showed only drawings of 30/09 | Guide, contracts and specs corrected; screenshots of the current app added |
| Trying the app on an iPhone (Hải Anh) | "Lý do khám" stood one letter per line; saving the diary was slow and the screen broke | D-222; `test_tml_pages.py`. Not tried again on a real iPhone |
| Trying the app (Hải Anh) | A new due date moved Mai's week but not her hospital visits, for every visitor | D-223; the date is read-only for linked mothers |
| Trying the app on a phone (Sang) | Weight and temperature were not level in the diary form | PR 140 |
| Asking the hosted chatbot 119 questions | Missed danger words, scan findings and the baby's weight treated as general, made-up opening hours, three general questions without an answer | D-225; `test_bot_live_check.py` |
| Asking 19 questions again after the deploy | Figures the source does not give, one coffee question still held, weekend hours declined | D-226; `test_bot_source_figures.py`. Not yet tried with the live model |

### 22 – 23/12/2026, after D-180

| Found by | Defect | Fix |
|---|---|---|
| Work on the nurse's screens (D-182) | `?days=²` broke the case list | The value is ignored; `test_nurse_template_2212.py` |
| Work on the head nurse's screens (D-183) | A case the system moved to the head nurse was missing from her page | `queue.needs_head` reads the reason "Late"; `test_head_nurse_canvas_2212.py` |
| Update of the documents | The `spec.md` of slices 001 and 003 did not follow `spec-ALR.md` v1.11.0; the user guide named cases that Mai and Lan no longer have since D-181 | Snapshots refreshed, guide corrected |

### 22/12/2026

| Found by | Defect | Fix |
|---|---|---|
| Audit of `main` | The danger list missed word orders such as "bé ít máy" and "nước ối rỉ ra" | D-172; `test_audit_2212.py` |
| Audit of `main` | Diary photos and ultrasound images could be opened without the session of the mother they belong to | D-173; now 404 for anyone else |
| Question from Sang | A mother who logged 39 °C in the diary got only a hint; nobody was told if she ignored it | D-176, "Gửi cho y tá"; `test_fever_to_nurse.py` |
| Review of `main` | A measured value typed in the chat ("huyết áp em 170/110") was treated as a general question and sent to the model | D-178; now offered to a nurse; `test_review_2212.py` |
| Review of `main` | A nurse could not close any case that came from the chatbot | D-179; only those marked as danger must go to a doctor |
| Work on onboarding | Changing the date on the set-up page lost the height and weight and put them in the address | D-180; `test_acc_setup_page.py` |

### 21/12/2026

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
| 09/12/2026 | Lecturer, 25-minute review | One nurse per case, urgent cases must stand out, simpler booking, larger text, feedback after entering a value | D-125 – D-129, D-136 – D-138; later one nurse is chosen automatically (D-167); `docs/build/lecturer-review-1209.md` |
| 17/12/2026 | QA report on the hosted demo | 34 findings; not ready for real patients | D-121 – D-124; `docs/build/qa-report-1217.md` |
| 19 – 21/12/2026 | Team demo review (Hải Anh) | Danger in the chatbot not visible on Home, photos replaced each other, unreadable charts | D-139, D-140, D-145 |
| 20 – 21/12/2026 | Team review of the clinical flow (Trung and members) | Where is the roster, what if a nurse does not come, what if a doctor does not answer | D-168 – D-170 |
| 22/12/2026 | Team walk as a mother (Hải Anh) | "Week 12 check-up in 9 weeks" read as "wait 9 weeks" | D-160; first visit "as early as possible" |

**No pregnant woman, nurse or doctor has tested the app yet.** The interview plan (`docs/build/user-research-plan.md`) and the survey (`docs/build/pilot-survey.md`) are ready but have not been used. If the team collects answers, add them here without names or health details:

| Date | Who (role only) | Task given | Finished alone? | What they said | What we do |
|---|---|---|---|---|---|
| *to fill in* | | | | | |

## 7. Not tested

- The hosted app beyond its open pages and the chatbot; the rest of §4 was on a local server.
- The browsers Safari and Firefox.
- The fixes of 28/12 on a real phone; a screen reader, loss of network, many users at once.
- The whole set of 119 chatbot questions after D-225: only 19 were asked again.
- README on macOS (`specs/001-alr-core/tasks.md` T027 stays open).
- Whether the medical thresholds and texts are right: every one is marked **Pending SME** until a doctor of the hospital confirms it.

## 8. Sign-off

| Member | Checked what | Date |
|---|---|---|
| Sang | Accepts the results of §1 – §5 of the version of 22/12/2026 as reported by Claude Code; was shown the new onboarding before approving it. Did not run the tests again | 22/12/2026 |
| *other members: to fill in* | | |
